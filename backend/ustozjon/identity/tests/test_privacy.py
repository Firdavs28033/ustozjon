"""Data export, deletion and consent-withdrawal workflows (FR-009, FR-222, CHILD_SAFETY §3, §6)."""

import secrets
from datetime import timedelta

import pytest
import time_machine
from django.utils import timezone
from rest_framework.test import APIClient

from conftest import CHILD_PIN, PARENT_PASSWORD, login_child, login_parent
from ustozjon.core.models import AuditEvent
from ustozjon.core.services import dispatch_pending
from ustozjon.identity import crypto, privacy
from ustozjon.identity.models import AuthIdentity, AuthProvider, ConsentRecord, DataRequest, ParentChildLink, User
from ustozjon.identity.passwordless import subject_hash
from ustozjon.notifications.models import Notification


def _email_identity(user: User, email: str) -> None:
    AuthIdentity.objects.create(
        user=user,
        provider=AuthProvider.EMAIL,
        subject_hash=subject_hash(AuthProvider.EMAIL, email),
        subject_encrypted=crypto.encrypt(email),
        verified_at=timezone.now(),
    )


pytestmark = pytest.mark.django_db


def _consent(client: APIClient, docs) -> None:  # type: ignore[no-untyped-def]
    for d in docs:
        if d.locale == "uz":
            client.post("/api/v1/parent/consents/", {"code": d.code, "version": 1}, format="json")


def _post(client: APIClient, body: dict, key: str = "test-key-0001"):  # type: ignore[no-untyped-def]
    body = {"password": PARENT_PASSWORD, **body}
    return client.post("/api/v1/parent/data-requests/", body, format="json", HTTP_IDEMPOTENCY_KEY=key)


def test_export_contains_parent_and_children_and_is_private(api, make_parent, make_child, consent_docs) -> None:
    parent = make_parent()
    make_child(parent)
    _email_identity(parent, "export.parent@example.test")
    login_parent(api, parent)
    _consent(api, consent_docs)
    r = _post(api, {"kind": "EXPORT", "subject": "ACCOUNT"})
    assert r.status_code == 201, r.content
    request_id = r.json()["id"]
    # Celery runs eagerly in tests; on_commit fires because the test client commits per request.
    data_request = DataRequest.objects.get(public_id=request_id)
    privacy.complete_export(data_request.pk)  # idempotent if already built
    data_request.refresh_from_db()
    assert data_request.status == "READY"
    body = api.get(f"/api/v1/parent/data-requests/{request_id}/download/").json()
    assert body["parent"]["phone"] == parent.phone_e164
    assert len(body["children"]) == 1
    assert "password" not in str(body).lower()
    assert len(body["parent"]["consents"]) == 2
    assert [m["provider"] for m in body["parent"]["login_methods"]] == ["EMAIL"]
    assert "export.parent@example.test" not in str(body)  # masked while exports are unencrypted (F-05)
    dispatch_pending()
    assert Notification.objects.filter(recipient=parent, kind="DATA_EXPORT_READY").exists()
    assert AuditEvent.objects.filter(action="identity.data_export.downloaded").exists()

    other = APIClient()
    login_parent(other, make_parent())
    assert other.get(f"/api/v1/parent/data-requests/{request_id}/download/").status_code == 404


def test_idempotency_key_required_and_replayed(api, make_parent) -> None:
    login_parent(api, make_parent())
    r = api.post("/api/v1/parent/data-requests/", {"kind": "EXPORT", "subject": "ACCOUNT"}, format="json")
    assert r.status_code == 400
    assert r.json()["code"] == "idempotency_key_required"
    first = _post(api, {"kind": "EXPORT", "subject": "ACCOUNT"}, key="same-key-123")
    second = _post(api, {"kind": "EXPORT", "subject": "ACCOUNT"}, key="same-key-123")
    assert first.json()["id"] == second.json()["id"]
    assert DataRequest.objects.count() == 1
    conflict = _post(api, {"kind": "DELETE", "subject": "ACCOUNT"}, key="same-key-123")
    assert conflict.status_code == 409


def test_child_deletion_suspends_then_erases_after_grace(api, make_parent, make_child, consent_docs) -> None:
    parent = make_parent()
    child = make_child(parent)
    child_client = APIClient()
    login_child(child_client, child)
    login_parent(api, parent)
    _consent(api, consent_docs)
    r = _post(api, {"kind": "DELETE", "subject": "CHILD", "child_id": str(child.public_id)})
    assert r.status_code == 201
    assert r.json()["status"] == "SCHEDULED"
    # Suspended immediately: existing session ends and login is refused.
    assert child_client.get("/api/v1/me/").status_code in (401, 403)
    r = APIClient().post("/api/v1/auth/student/login/", {"username": child.username, "pin": CHILD_PIN}, format="json")
    assert r.json()["code"] == "account_suspended"

    assert privacy.process_due()["erased"] == 0  # grace period not over
    with time_machine.travel(timezone.now() + timedelta(days=15)):
        assert privacy.process_due()["erased"] == 1
    child.refresh_from_db()
    profile = child.student_profile
    profile.refresh_from_db()
    assert child.deleted_at is not None
    assert not child.is_active
    assert child.username.startswith("deleted-")
    assert profile.first_name == ""
    assert profile.display_name.startswith("deleted-")
    assert not child.has_usable_password()
    assert api.get(f"/api/v1/parent/children/{child.public_id}/").status_code == 404


def test_cancel_deletion_restores_access(api, make_parent, make_child, consent_docs) -> None:
    parent = make_parent()
    child = make_child(parent)
    login_parent(api, parent)
    _consent(api, consent_docs)
    request_id = _post(api, {"kind": "DELETE", "subject": "CHILD", "child_id": str(child.public_id)}).json()["id"]
    assert api.post(f"/api/v1/parent/data-requests/{request_id}/cancel/").json()["status"] == "CANCELLED"
    login_child(APIClient(), child)
    with time_machine.travel(timezone.now() + timedelta(days=15)):
        assert privacy.process_due()["erased"] == 0


def test_account_deletion_erases_parent_and_only_their_children(api, make_parent, make_child, consent_docs) -> None:
    parent = make_parent()
    solo_child = make_child(parent)
    shared_child = make_child(parent)
    co_parent = make_parent()
    ParentChildLink.objects.create(
        parent=co_parent.parent_profile,
        student=shared_child.student_profile,
        status=ParentChildLink.Status.ACTIVE,
        created_via=ParentChildLink.CreatedVia.GUARDIAN_INVITE,
    )
    _email_identity(parent, "erase.parent@example.test")
    login_parent(api, parent)
    _consent(api, consent_docs)
    assert _post(api, {"kind": "DELETE", "subject": "ACCOUNT"}).status_code == 201
    with time_machine.travel(timezone.now() + timedelta(days=15)):
        privacy.process_due()
    parent.refresh_from_db()
    solo_child.refresh_from_db()
    shared_child.refresh_from_db()
    assert parent.deleted_at is not None
    assert parent.phone_e164 is None
    assert parent.email is None
    assert parent.parent_profile.full_name == ""
    assert not AuthIdentity.objects.filter(user=parent).exists()  # sign-in methods are removed with the account
    assert solo_child.deleted_at is not None
    assert shared_child.deleted_at is None  # still guarded by the co-parent
    # Consent records remain as evidence, without the parent's personal data.
    assert ConsentRecord.objects.filter(parent=parent.parent_profile).count() == 2
    assert User.objects.filter(pk=parent.pk).exists()


def test_withdrawing_required_consent_suspends_children(api, make_parent, make_child, consent_docs) -> None:
    parent = make_parent()
    child = make_child(parent)
    login_parent(api, parent)
    _consent(api, consent_docs)
    record = api.get("/api/v1/parent/consents/").json()["results"][0]
    assert api.post(f"/api/v1/parent/consents/{record['id']}/withdraw/").status_code == 200
    child.refresh_from_db()
    assert child.suspended_at is not None
    assert DataRequest.objects.filter(kind="DELETE", student=child.student_profile, status="SCHEDULED").exists()
    dispatch_pending()
    assert Notification.objects.filter(recipient=parent, kind="CHILDREN_SUSPENDED_CONSENT_WITHDRAWN").exists()
    # Cancelling requires consent to be given again.
    deletion = DataRequest.objects.get(kind="DELETE")
    assert api.post(f"/api/v1/parent/data-requests/{deletion.public_id}/cancel/").json()["code"] == "consent_required"


def test_erasure_covers_every_declared_pii_field() -> None:
    """Guard: if a model declares new pii_fields, _erase_user must be reviewed (CHILD_SAFETY §6)."""
    from ustozjon.identity.models import ParentProfile, StaffInvite, StudentProfile

    assert User.pii_fields == {"phone_e164", "email"}
    assert ParentProfile.pii_fields == {"full_name"}
    assert StudentProfile.pii_fields == {"first_name"}
    assert StaffInvite.pii_fields == {"email"}


def test_data_requests_require_reauthentication(api, make_parent, consent_docs) -> None:  # type: ignore[no-untyped-def]
    parent = make_parent()
    login_parent(api, parent)
    _consent(api, consent_docs)
    r = _post(api, {"kind": "DELETE", "subject": "ACCOUNT", "password": secrets.token_urlsafe(12)})
    assert r.status_code == 403
    assert r.json()["code"] == "reauth_failed"
    assert not DataRequest.objects.exists()
    body = {"kind": "EXPORT", "subject": "ACCOUNT"}
    # Without a password, only a recent sign-in counts (passwordless accounts have no password).
    with time_machine.travel(timezone.now() + timedelta(minutes=11)):
        r = api.post("/api/v1/parent/data-requests/", body, format="json", HTTP_IDEMPOTENCY_KEY="test-key-0002")
    assert r.status_code == 403
    assert r.json()["code"] == "reauth_required"
    r = api.post("/api/v1/parent/data-requests/", body, format="json", HTTP_IDEMPOTENCY_KEY="test-key-0003")
    assert r.status_code == 201
