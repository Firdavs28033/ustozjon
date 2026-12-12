"""Shared kernel models: base classes, audit log, transactional outbox and idempotency keys."""

from typing import Any, ClassVar

import uuid6
from django.db import models


def new_public_id() -> Any:
    """UUIDv7: time-ordered, non-enumerable public identifier (DATABASE §1)."""
    return uuid6.uuid7()


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class PublicIdModel(TimeStampedModel):
    public_id = models.UUIDField(default=new_public_id, unique=True, editable=False)

    class Meta:
        abstract = True


class AppendOnlyError(Exception):
    """Raised when code tries to modify or delete a row of an append-only table."""


class AppendOnlyModel(models.Model):
    """Rows may be inserted, never updated or deleted (ledgers, audit, consent records)."""

    mutable_fields: ClassVar[frozenset[str]] = frozenset()

    class Meta:
        abstract = True

    def save(self, *args: Any, **kwargs: Any) -> None:
        if self.pk is not None and not self._state.adding:
            update_fields = kwargs.get("update_fields")
            if not update_fields or not set(update_fields) <= self.mutable_fields:
                raise AppendOnlyError(f"{type(self).__name__} is append-only")
        super().save(*args, **kwargs)

    def delete(self, *args: Any, **kwargs: Any) -> Any:
        raise AppendOnlyError(f"{type(self).__name__} is append-only")


class AuditEvent(AppendOnlyModel):
    """Security-relevant action log. Diff must be PII-redacted; IP is stored only as a salted hash."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    actor_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    actor_role = models.CharField(max_length=32, blank=True)
    action = models.CharField(max_length=100, db_index=True)
    object_type = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    ip_hash = models.CharField(max_length=64, blank=True)
    request_id = models.CharField(max_length=64, blank=True)
    diff_json = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = "audit_event"
        indexes = [models.Index(fields=["object_type", "object_id"])]


class OutboxEvent(models.Model):
    """Transactional outbox (ADR-0002). Payload contains IDs only, never PII."""

    class Status(models.TextChoices):
        PENDING = "PENDING"
        DISPATCHED = "DISPATCHED"
        FAILED = "FAILED"

    created_at = models.DateTimeField(auto_now_add=True)
    topic = models.CharField(max_length=100, db_index=True)
    payload_json = models.JSONField(default=dict)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    attempts = models.PositiveIntegerField(default=0)
    available_at = models.DateTimeField(db_index=True)
    dispatched_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)

    class Meta:
        db_table = "outbox_event"
        indexes = [models.Index(fields=["status", "available_at"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["PENDING", "DISPATCHED", "FAILED"]), name="outbox_status_valid"
            )
        ]


class IdempotencyKey(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    key = models.CharField(max_length=128)
    actor_id = models.BigIntegerField()
    endpoint = models.CharField(max_length=200)
    request_hash = models.CharField(max_length=64)
    response_status = models.PositiveSmallIntegerField()
    response_json = models.JSONField(default=dict)

    class Meta:
        db_table = "idempotency_key"
        constraints = [models.UniqueConstraint(fields=["actor_id", "endpoint", "key"], name="idempotency_unique")]
