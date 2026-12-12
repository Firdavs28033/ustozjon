"""Outbox consumers that turn domain events into parent notifications. All consumers are idempotent."""

from typing import Any

from ustozjon.core import services as core
from ustozjon.identity import selectors as identity_selectors

from . import services
from .models import Notification


def _child_params(student_user_id: int) -> dict[str, Any]:
    child = identity_selectors.student_summary(student_user_id)
    return {"child_id": child["public_id"], "child_display_name": child["display_name"]} if child else {}


def on_account_locked(payload: dict[str, Any]) -> None:
    if payload.get("kind") != "STUDENT":
        return
    params = _child_params(payload["user_id"])
    for parent_user_id in identity_selectors.active_parent_user_ids(payload["user_id"]):
        services.notify(parent_user_id, Notification.Kind.CHILD_ACCOUNT_LOCKED, params, f"event:{payload['event_id']}")


def on_guardian_invite_accepted(payload: dict[str, Any]) -> None:
    services.notify(
        payload["primary_parent_user_id"],
        Notification.Kind.GUARDIAN_INVITE_ACCEPTED,
        {**_child_params(payload["student_user_id"]), "link_id": payload["link_public_id"]},
        f"event:{payload['event_id']}",
    )


def on_guardian_link_approved(payload: dict[str, Any]) -> None:
    services.notify(
        payload["guardian_user_id"],
        Notification.Kind.GUARDIAN_LINK_APPROVED,
        _child_params(payload["student_user_id"]),
        f"event:{payload['event_id']}",
    )


def on_data_export_ready(payload: dict[str, Any]) -> None:
    services.notify(
        payload["parent_user_id"],
        Notification.Kind.DATA_EXPORT_READY,
        {"request_id": payload["request_public_id"]},
        f"event:{payload['event_id']}",
    )


def on_deletion_scheduled(payload: dict[str, Any]) -> None:
    params: dict[str, Any] = {"request_id": payload["request_public_id"], "scheduled_for": payload["scheduled_for"]}
    if payload.get("student_user_id"):
        params.update(_child_params(payload["student_user_id"]))
    services.notify(
        payload["parent_user_id"], Notification.Kind.DELETION_SCHEDULED, params, f"event:{payload['event_id']}"
    )


def on_deletion_cancelled(payload: dict[str, Any]) -> None:
    services.notify(
        payload["parent_user_id"],
        Notification.Kind.DELETION_CANCELLED,
        {"request_id": payload["request_public_id"]},
        f"event:{payload['event_id']}",
    )


def on_children_suspended(payload: dict[str, Any]) -> None:
    services.notify(
        payload["parent_user_id"],
        Notification.Kind.CHILDREN_SUSPENDED_CONSENT_WITHDRAWN,
        {"count": payload["count"]},
        f"event:{payload['event_id']}",
    )


def register() -> None:
    core.subscribe("identity.account_locked", on_account_locked)
    core.subscribe("identity.guardian_invite_accepted", on_guardian_invite_accepted)
    core.subscribe("identity.guardian_link_approved", on_guardian_link_approved)
    core.subscribe("identity.data_export_ready", on_data_export_ready)
    core.subscribe("identity.deletion_scheduled", on_deletion_scheduled)
    core.subscribe("identity.deletion_cancelled", on_deletion_cancelled)
    core.subscribe("identity.children_suspended", on_children_suspended)
