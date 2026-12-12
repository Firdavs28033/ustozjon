"""Public services of the shared kernel: audit logging, domain events (outbox) and idempotency."""

import hashlib
import json
import logging
from collections.abc import Callable
from datetime import timedelta
from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from .hashing import client_ip, salted_hash
from .middleware import request_id_var
from .models import AuditEvent, IdempotencyKey, OutboxEvent

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------- audit


def audit(
    action: str,
    *,
    actor: Any = None,
    actor_role: str = "",
    obj: Any = None,
    object_type: str = "",
    object_id: str = "",
    request: Any = None,
    diff: dict[str, Any] | None = None,
) -> AuditEvent:
    if obj is not None:
        object_type = object_type or obj._meta.label_lower
        object_id = object_id or str(getattr(obj, "public_id", obj.pk))
    return AuditEvent.objects.create(
        actor_id=getattr(actor, "pk", None),
        actor_role=actor_role or getattr(actor, "kind", ""),
        action=action,
        object_type=object_type,
        object_id=object_id,
        ip_hash=salted_hash(client_ip(request)) if request is not None else "",
        request_id=request_id_var.get(),
        diff_json=diff or {},
    )


# ---------------------------------------------------------------- domain events (ADR-0002)

EventHandler = Callable[[dict[str, Any]], None]
_handlers: dict[str, list[EventHandler]] = {}


def subscribe(topic: str, handler: EventHandler) -> None:
    """Register an idempotent consumer for a topic. Called from AppConfig.ready()."""
    if handler not in _handlers.setdefault(topic, []):
        _handlers[topic].append(handler)


def publish(topic: str, payload: dict[str, Any]) -> OutboxEvent:
    """Write an event to the outbox inside the caller's transaction. Payload: IDs only, no PII."""
    return OutboxEvent.objects.create(topic=topic, payload_json=payload, available_at=timezone.now())


MAX_DISPATCH_ATTEMPTS = 10


def dispatch_pending(batch_size: int = 100) -> int:
    """Deliver pending outbox events at least once. Returns the number dispatched."""
    dispatched = 0
    now = timezone.now()
    with transaction.atomic():
        events = list(
            OutboxEvent.objects.select_for_update(skip_locked=True)
            .filter(status=OutboxEvent.Status.PENDING, available_at__lte=now)
            .order_by("id")[:batch_size]
        )
        for event in events:
            try:
                for handler in _handlers.get(event.topic, []):
                    # event_id lets consumers deduplicate (at-least-once delivery).
                    handler({**event.payload_json, "event_id": event.pk})
            except Exception as exc:  # noqa: BLE001 - a failing consumer must not block the queue
                event.attempts += 1
                event.last_error = type(exc).__name__
                if event.attempts >= MAX_DISPATCH_ATTEMPTS:
                    event.status = OutboxEvent.Status.FAILED
                else:
                    event.available_at = now + timedelta(seconds=min(2**event.attempts, 600))
                logger.warning("outbox consumer failed topic=%s id=%s", event.topic, event.pk)
            else:
                event.status = OutboxEvent.Status.DISPATCHED
                event.dispatched_at = now
                dispatched += 1
            event.save(update_fields=["status", "attempts", "available_at", "dispatched_at", "last_error"])
    return dispatched


# ---------------------------------------------------------------- idempotency


def request_fingerprint(data: Any) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def run_idempotent(
    *, key: str, actor_id: int, endpoint: str, request_data: Any, operation: Callable[[], tuple[int, Any]]
) -> tuple[int, Any]:
    """Execute operation once per (actor, endpoint, key). Same key + different body -> ProblemError 409."""
    from .errors import ProblemError

    fingerprint = request_fingerprint(request_data)
    existing = IdempotencyKey.objects.filter(actor_id=actor_id, endpoint=endpoint, key=key).first()
    if existing is not None:
        if existing.request_hash != fingerprint:
            raise ProblemError("idempotency_conflict", status_code=409)
        return existing.response_status, existing.response_json
    try:
        with transaction.atomic():
            status_code, body = operation()
            IdempotencyKey.objects.create(
                key=key,
                actor_id=actor_id,
                endpoint=endpoint,
                request_hash=fingerprint,
                response_status=status_code,
                response_json=body,
            )
    except IntegrityError:
        # A concurrent request with the same key won; replay its stored response.
        existing = IdempotencyKey.objects.get(actor_id=actor_id, endpoint=endpoint, key=key)
        if existing.request_hash != fingerprint:
            raise ProblemError("idempotency_conflict", status_code=409) from None
        return existing.response_status, existing.response_json
    return status_code, body
