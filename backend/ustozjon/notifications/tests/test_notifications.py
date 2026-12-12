import pytest
from rest_framework.test import APIClient

from conftest import login_child, login_parent
from ustozjon.core.services import dispatch_pending
from ustozjon.notifications.models import Notification

pytestmark = pytest.mark.django_db


def test_child_lockout_notifies_every_active_parent_once(api, make_parent, make_child) -> None:
    parent = make_parent()
    child = make_child(parent)
    for _ in range(5):
        api.post("/api/v1/auth/student/login/", {"username": child.username, "pin": "135790"}, format="json")
    dispatch_pending()
    dispatch_pending()  # re-dispatch must not duplicate
    notes = Notification.objects.filter(recipient=parent, kind="CHILD_ACCOUNT_LOCKED")
    assert notes.count() == 1
    assert notes.get().params["child_display_name"] == child.student_profile.display_name
    assert "phone" not in str(notes.get().params)


def test_consumer_is_idempotent_on_redelivery(make_parent, make_child) -> None:
    from ustozjon.notifications import events

    parent = make_parent()
    child = make_child(parent)
    payload = {"user_id": child.pk, "kind": "STUDENT", "event_id": 42}
    events.on_account_locked(payload)
    events.on_account_locked(payload)
    assert Notification.objects.filter(recipient=parent).count() == 1


def test_list_and_mark_read_are_scoped_to_recipient(api, make_parent, make_child) -> None:
    parent = make_parent()
    other = make_parent()
    note = Notification.objects.create(recipient=parent, kind="DATA_EXPORT_READY", params={}, dedupe_key="a")
    login_parent(api, parent)
    body = api.get("/api/v1/me/notifications/").json()
    assert body["unread"] == 1
    assert body["results"][0]["kind"] == "DATA_EXPORT_READY"
    other_client = APIClient()
    login_parent(other_client, other)
    assert other_client.post(f"/api/v1/me/notifications/{note.public_id}/read/").status_code == 404
    assert api.post(f"/api/v1/me/notifications/{note.public_id}/read/").status_code == 204
    assert api.get("/api/v1/me/notifications/").json()["unread"] == 0


def test_children_get_no_parent_notifications(api, make_parent, make_child) -> None:
    child = make_child(make_parent())
    login_child(api, child)
    assert api.get("/api/v1/me/notifications/").json()["results"] == []
