"""Notification commands. Delivery channel in Phase 1: in-app only (SMS/e-mail channels need budget approval)."""

from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Notification


def notify(recipient_id: int, kind: str, params: dict[str, Any], dedupe_key: str) -> Notification | None:
    """Idempotent: the same (recipient, kind, dedupe_key) is stored once."""
    try:
        with transaction.atomic():
            return Notification.objects.create(
                recipient_id=recipient_id, kind=kind, params=params, dedupe_key=dedupe_key
            )
    except IntegrityError:
        return None


def mark_read(recipient: Any, public_id: str) -> bool:
    return bool(
        Notification.objects.filter(recipient=recipient, public_id=public_id, read_at=None).update(
            read_at=timezone.now()
        )
    )


def mark_all_read(recipient: Any) -> int:
    return Notification.objects.filter(recipient=recipient, read_at=None).update(read_at=timezone.now())
