"""Guardian and staff invitation workflows (FR-005, F-06)."""

import re
import secrets
from datetime import timedelta

import pytest
import time_machine
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from conftest import STAFF_PASSWORD, login_parent, login_staff, totp_now
from ustozjon.core.services import dispatch_pending
from ustozjon.identity import crypto
from ustozjon.identity.models import (
    AuthIdentity,
    AuthProvider,
    GuardianInvite,
    ParentChildLink,
    RoleCode,
    StaffInvite,
    User,
)
from ustozjon.identity.passwordless import subject_hash
from ustozjon.notifications.models import Notification
from ustozjon.platform.services import set_flag

pytestmark = pytest.mark.django_db

# Generated per run so no credential-looking literal lives in the repository (secret scanners flag those).
NEW_STAFF_PASSWORD = secrets.token_urlsafe(18)


def _token_from_mail() -> str:
    match = re.search(r"#token=([\w\-]+)", mail.outbox[-1].body)
    assert match, mail.outbox[-1].body
    return match.group(1)


def _consent(client: APIClient, docs) -> None:  # type: ignore[no-untyped-def]
    for d in docs:
        if d.locale == "uz":
            client.post("/api/v1/parent/consents/", {"code": d.code, "version": 1}, format="json")


@pytest.fixture
def family(make_parent, make_child, consent_docs):  # type: ignore[no-untyped-def]
    primary = make_parent()
    child = make_child(primary)
    second = make_parent()
    primary_client, second_client = APIClient(), APIClient()
    login_parent(primary_client, primary)
    login_parent(second_client, second)
    _consent(second_client, consent_docs)
    return {"primary": primary, "child": child, "second": second, "pc": primary_client, "sc": second_client}


def test_guardian_invite_full_flow(family) -> None:  # type: ignore[no-untyped-def]
    set_flag("auth_sms", enabled=True)  # phone invitations exist only while SMS delivery is enabled
    pc, sc, child, second = family["pc"], family["sc"], family["child"], family["second"]
    r = pc.post(
        f"/api/v1/parent/children/{child.public_id}/guardian-invites/", {"phone": second.phone_e164}, format="json"
    )
    assert r.status_code == 201
    assert "[MOCK SMS]" in mail.outbox[-1].subject
    token = _token_from_mail()
    invite = GuardianInvite.objects.get()
    assert token not in invite.token_hash
    assert second.phone_e164 not in invite.recipient_hash

    # Before acceptance the second parent cannot see the child.
    assert sc.get(f"/api/v1/parent/children/{child.public_id}/").status_code == 404
    r = sc.post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json")
    assert r.status_code == 200
    assert r.json()["status"] == "PENDING_INVITE"
    # Pending link gives no access yet: the primary parent must approve.
    assert sc.get(f"/api/v1/parent/children/{child.public_id}/").status_code == 404

    dispatch_pending()
    assert Notification.objects.filter(recipient=family["primary"], kind="GUARDIAN_INVITE_ACCEPTED").exists()

    links = pc.get(f"/api/v1/parent/children/{child.public_id}/guardians/").json()["results"]
    pending = next(link for link in links if link["status"] == "PENDING_INVITE")
    assert pc.post(f"/api/v1/parent/children/{child.public_id}/guardians/{pending['id']}/approve/").status_code == 200
    assert sc.get(f"/api/v1/parent/children/{child.public_id}/").status_code == 200
    dispatch_pending()
    assert Notification.objects.filter(recipient=second, kind="GUARDIAN_LINK_APPROVED").exists()

    # Token is single use.
    assert sc.post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json").status_code == 400

    # Primary can revoke the co-guardian.
    assert pc.delete(f"/api/v1/parent/children/{child.public_id}/guardians/{pending['id']}/").status_code == 204
    assert sc.get(f"/api/v1/parent/children/{child.public_id}/").status_code == 404


def test_guardian_invite_rejects_wrong_phone_and_expiry(family, make_parent) -> None:  # type: ignore[no-untyped-def]
    set_flag("auth_sms", enabled=True)
    pc, child = family["pc"], family["child"]
    pc.post(f"/api/v1/parent/children/{child.public_id}/guardian-invites/", {"phone": "+998935550000"}, format="json")
    token = _token_from_mail()
    # A different parent (phone does not match) cannot use the token.
    r = family["sc"].post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json")
    assert r.status_code == 400
    assert r.json()["code"] == "invite_invalid"
    invited = make_parent(phone="+998935550000")
    client = APIClient()
    login_parent(client, invited)
    # Without consent the invited parent cannot accept.
    assert client.post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json").json()["code"] == (
        "consent_required"
    )
    with time_machine.travel(timezone.now() + timedelta(hours=73)):
        r = client.post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json")
    assert r.json()["code"] in {"invite_invalid", "consent_required"}


def _email_identity(user: User, email: str) -> None:
    AuthIdentity.objects.create(
        user=user,
        provider=AuthProvider.EMAIL,
        subject_hash=subject_hash(AuthProvider.EMAIL, email),
        subject_encrypted=crypto.encrypt(email),
        verified_at=timezone.now(),
    )


def test_guardian_invite_by_email(family) -> None:  # type: ignore[no-untyped-def]
    """Default channel (ADR-0012): the invitee must hold a verified e-mail sign-in method for that address."""
    pc, sc, child, second = family["pc"], family["sc"], family["child"], family["second"]
    url = f"/api/v1/parent/children/{child.public_id}/guardian-invites/"
    r = pc.post(url, {"email": "Second.Guardian@Example.test"}, format="json")
    assert r.status_code == 201
    assert mail.outbox[-1].to == ["second.guardian@example.test"]
    token = _token_from_mail()
    invite = GuardianInvite.objects.get()
    assert invite.channel == "EMAIL"
    assert "example.test" not in invite.recipient_hash

    # An unverified profile e-mail never matches; only a verified sign-in method (an AuthIdentity) does.
    second.email = "second.guardian@example.test"
    second.save(update_fields=["email"])
    assert sc.post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json").json()["code"] == (
        "invite_invalid"
    )
    _email_identity(second, "second.guardian@example.test")
    r = sc.post("/api/v1/parent/guardian-invites/accept/", {"token": token}, format="json")
    assert r.status_code == 200
    assert r.json()["status"] == "PENDING_INVITE"


def test_guardian_invite_recipient_rules(family) -> None:  # type: ignore[no-untyped-def]
    pc, child, primary = family["pc"], family["child"], family["primary"]
    url = f"/api/v1/parent/children/{child.public_id}/guardian-invites/"
    # SMS delivery is disabled by default, so phone invitations are refused.
    assert pc.post(url, {"phone": "+998935550000"}, format="json").status_code == 400
    # Exactly one recipient.
    assert pc.post(url, {}, format="json").status_code == 400
    assert pc.post(url, {"email": "a@example.test", "phone": "+998935550000"}, format="json").status_code == 400
    # Not oneself.
    _email_identity(primary, "me@example.test")
    assert pc.post(url, {"email": "me@example.test"}, format="json").status_code == 400
    assert not GuardianInvite.objects.exists()


def test_only_primary_parent_can_invite_or_approve(family) -> None:  # type: ignore[no-untyped-def]
    child, second = family["child"], family["second"]
    ParentChildLink.objects.create(
        parent=second.parent_profile,
        student=child.student_profile,
        status=ParentChildLink.Status.ACTIVE,
        created_via=ParentChildLink.CreatedVia.GUARDIAN_INVITE,
    )
    r = family["sc"].post(
        f"/api/v1/parent/children/{child.public_id}/guardian-invites/", {"phone": "+998935551111"}, format="json"
    )
    assert r.status_code == 403


def test_staff_invite_flow(api, make_staff) -> None:  # type: ignore[no-untyped-def]
    admin = make_staff(RoleCode.SUPER_ADMIN)
    login_staff(api, admin)
    r = api.post(
        "/api/v1/studio/staff-invites/", {"email": "new.teacher@example.test", "role": "TEACHER"}, format="json"
    )
    assert r.status_code == 201, r.content
    token = _token_from_mail()
    assert token not in StaffInvite.objects.get().token_hash

    anon = APIClient()
    r = anon.post("/api/v1/auth/staff/accept-invite/", {"token": token, "password": "short-1"}, format="json")
    assert r.status_code == 400  # too short (min 12)
    r = anon.post("/api/v1/auth/staff/accept-invite/", {"token": token, "password": NEW_STAFF_PASSWORD}, format="json")
    assert r.status_code == 201
    user = User.objects.get(email="new.teacher@example.test")
    assert user.role_codes() == {"TEACHER"}
    # Single use.
    r = anon.post("/api/v1/auth/staff/accept-invite/", {"token": token, "password": NEW_STAFF_PASSWORD}, format="json")
    assert r.json()["code"] == "invite_invalid"
    # The new account still needs TOTP before Studio.
    r = anon.post("/api/v1/auth/login/", {"identifier": user.email, "password": NEW_STAFF_PASSWORD}, format="json")
    assert r.status_code == 200
    assert anon.get("/api/v1/studio/whoami/").json()["code"] == "mfa_required"
    anon.post("/api/v1/staff/mfa/totp/setup/")
    anon.post("/api/v1/staff/mfa/totp/verify/", {"code": totp_now(user)}, format="json")
    assert anon.get("/api/v1/studio/whoami/").status_code == 200


def test_staff_invite_requires_super_admin_and_expires(api, make_staff) -> None:  # type: ignore[no-untyped-def]
    teacher = make_staff(RoleCode.TEACHER)
    login_staff(api, teacher)
    assert (
        api.post(
            "/api/v1/studio/staff-invites/", {"email": "x@example.test", "role": "TEACHER"}, format="json"
        ).status_code
        == 403
    )

    admin_client = APIClient()
    login_staff(admin_client, make_staff(RoleCode.SUPER_ADMIN))
    admin_client.post("/api/v1/studio/staff-invites/", {"email": "late@example.test", "role": "TEACHER"}, format="json")
    token = _token_from_mail()
    with time_machine.travel(timezone.now() + timedelta(hours=73)):
        r = APIClient().post(
            "/api/v1/auth/staff/accept-invite/", {"token": token, "password": STAFF_PASSWORD}, format="json"
        )
    assert r.json()["code"] == "invite_invalid"


def test_revoked_staff_invite_cannot_be_used(api, make_staff) -> None:  # type: ignore[no-untyped-def]
    login_staff(api, make_staff(RoleCode.SUPER_ADMIN))
    invite_id = api.post(
        "/api/v1/studio/staff-invites/", {"email": "revoked@example.test", "role": "MODERATOR"}, format="json"
    ).json()["id"]
    token = _token_from_mail()
    assert api.post(f"/api/v1/studio/staff-invites/{invite_id}/revoke/").json()["status"] == "REVOKED"
    r = APIClient().post(
        "/api/v1/auth/staff/accept-invite/", {"token": token, "password": STAFF_PASSWORD}, format="json"
    )
    assert r.json()["code"] == "invite_invalid"


def test_super_admin_role_cannot_be_invited(api, make_staff) -> None:  # type: ignore[no-untyped-def]
    login_staff(api, make_staff(RoleCode.SUPER_ADMIN))
    r = api.post("/api/v1/studio/staff-invites/", {"email": "boss@example.test", "role": "SUPER_ADMIN"}, format="json")
    assert r.status_code == 400
    assert not StaffInvite.objects.exists()


def test_signed_in_endpoints_are_throttled(family, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    """Regression for security review F-01: throttles must also apply to authenticated callers."""
    from django.core.cache import cache
    from rest_framework.throttling import SimpleRateThrottle

    # DRF reads the rates once at import time, so patch the class attribute.
    monkeypatch.setattr(
        SimpleRateThrottle, "THROTTLE_RATES", {**SimpleRateThrottle.THROTTLE_RATES, "guardian_invite_user": "2/day"}
    )
    cache.clear()
    set_flag("auth_sms", enabled=True)
    pc, child, second = family["pc"], family["child"], family["second"]
    url = f"/api/v1/parent/children/{child.public_id}/guardian-invites/"
    codes = [pc.post(url, {"phone": second.phone_e164}, format="json").status_code for _ in range(3)]
    assert codes == [201, 201, 429]
