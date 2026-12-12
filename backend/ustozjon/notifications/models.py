from django.db import models

from ustozjon.core.models import PublicIdModel


class Notification(PublicIdModel):
    """In-app notification. Text is rendered by the client from `kind` + `params` in the reader's language.

    `params` holds identifiers and pseudonyms only, never contact details or free text.
    """

    class Kind(models.TextChoices):
        CHILD_ACCOUNT_LOCKED = "CHILD_ACCOUNT_LOCKED"
        GUARDIAN_INVITE_ACCEPTED = "GUARDIAN_INVITE_ACCEPTED"
        GUARDIAN_LINK_APPROVED = "GUARDIAN_LINK_APPROVED"
        DATA_EXPORT_READY = "DATA_EXPORT_READY"
        DELETION_SCHEDULED = "DELETION_SCHEDULED"
        DELETION_CANCELLED = "DELETION_CANCELLED"
        CHILDREN_SUSPENDED_CONSENT_WITHDRAWN = "CHILDREN_SUSPENDED_CONSENT_WITHDRAWN"

    recipient = models.ForeignKey("identity.User", on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=48, choices=Kind.choices)
    params = models.JSONField(default=dict, blank=True)
    dedupe_key = models.CharField(max_length=100)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notification"
        indexes = [models.Index(fields=["recipient", "read_at"])]
        constraints = [
            models.UniqueConstraint(fields=["recipient", "kind", "dedupe_key"], name="notification_dedupe"),
        ]
