from typing import Any

from django.db.models import QuerySet

from .models import Notification


def for_recipient(recipient: Any) -> QuerySet[Notification]:
    return Notification.objects.filter(recipient=recipient).order_by("-id")


def unread_count(recipient: Any) -> int:
    return Notification.objects.filter(recipient=recipient, read_at=None).count()
