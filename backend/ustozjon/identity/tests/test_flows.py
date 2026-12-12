"""End-to-end API flows for Phase 1 identity (AC1-2, AC1-3, SECURITY T2/T3)."""

import re
from datetime import timedelta

import pytest
import time_machine
from django.core import mail
from django.utils import timezone

from conftest import CHILD_PIN, PARENT_PASSWORD, login_child, login_parent, login_staff, totp_now
from ustozjon.core.models import AuditEvent, OutboxEvent
from ustozjon.identity.models import ConsentRecord, OtpChallenge, User, UserKind, UserSession

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _sms_sign_up_enabled(db) -> None:  # type: ignore[no-untyped-def]
    """These tests cover the legacy phone + SMS OTP path, which ships disabled (flag `auth_sms`, ADR-0012)."""
    from ustozjon.platform.services import set_flag

    set_flag("auth_sms", enabled=True)


PHONE = "+998901112233"


def _otp_from_mailbox() -> str:
    assert mail.outbox, "mock SMS sink received nothing"
    match = re.search(r"Code: (\d{6})", mail.outbox[-1].body)
    assert match
    return match.group(1)


def _register(api, *, locale="uz", phone=PHONE):  # type: ignore[no-untyped-def]
    r = api.post("/api/v1/auth/otp/request/", {"phone": phone, "purpose": "REGISTER"}, format="json")
    assert r.status_code == 202
    code = _otp_from_mailbox()
    return api.post(
        "/api/v1/auth/parent/register/",
        {
            "phone": phone,
            "otp_code": code,
            "password": PARENT_PASSWORD,
            "full_name": "Test Parent",
            "preferred_locale": locale,
        },
        format="json",
    )


@pytest.mark.parametrize("locale", ["uz", "ru"])
def test_parent_registers_consents_creates_child_and_child_logs_in(api, consent_docs, locale) -> None:
    api.credentials(HTTP_ACCEPT_LANGUAGE=locale)
    r = _register(api, locale=locale)
    assert r.status_code == 201, r.content
    assert r.json()["kind"] == "PARENT"
    assert "[MOCK SMS]" in mail.outbox[-1].subject  # the mock is visibly labelled

    # Creating a child without consent is refused.
    child = {"display_name": "Yulduz", "username": "yulduz01", "pin": CHILD_PIN, "birth_year": 2015, "grade": 4}
    r = api.post("/api/v1/parent/children/", child, format="json")
    assert r.status_code == 403
    assert r.json()["code"] == "consent_required"

    docs = api.get("/api/v1/parent/consent-documents/").json()["results"]
    assert {d["locale"] for d in docs} == {locale}
    for d in docs:
        assert (
            api.post(
                "/api/v1/parent/consents/", {"code": d["code"], "version": d["version"]}, format="json"
            ).status_code
            == 201
        )

    r = api.post("/api/v1/parent/children/", child, format="json")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["username"] == "yulduz01"
    assert "pin" not in body
    assert body["ranking_visibility"] == "HIDDEN"  # private by default

    api.post("/api/v1/auth/logout/")
    r = api.post("/api/v1/auth/student/login/", {"username": "yulduz01", "pin": CHILD_PIN}, format="json")
    assert r.status_code == 200
    assert r.json()["kind"] == "STUDENT"
    student = User.objects.get(username="yulduz01")
    assert student.phone_e164 is None
    assert student.email is None


def test_problem_details_title_is_localized(api) -> None:
    api.credentials(HTTP_ACCEPT_LANGUAGE="ru")
    r = api.post("/api/v1/auth/student/login/", {"username": "nobody", "pin": "135790"}, format="json")
    assert r.status_code == 401
    assert r["Content-Type"].startswith("application/problem+json")
    ru_title = r.json()["title"]
    api.credentials(HTTP_ACCEPT_LANGUAGE="uz")
    uz_title = api.post("/api/v1/auth/student/login/", {"username": "nobody", "pin": "135790"}, format="json").json()[
        "title"
    ]
    assert ru_title != uz_title
    assert r.json()["code"] == "invalid_credentials"


def test_otp_wrong_code_and_attempt_limit(api) -> None:
    api.post("/api/v1/auth/otp/request/", {"phone": PHONE, "purpose": "REGISTER"}, format="json")
    good = _otp_from_mailbox()
    bad = "000000" if good != "000000" else "111111"
    payload = {"phone": PHONE, "otp_code": bad, "password": PARENT_PASSWORD, "full_name": "Test Parent"}
    for _ in range(5):
        assert api.post("/api/v1/auth/parent/register/", payload, format="json").json()["code"] == "otp_invalid"
    payload["otp_code"] = good
    assert api.post("/api/v1/auth/parent/register/", payload, format="json").json()["code"] == "otp_invalid"
    assert not User.objects.filter(phone_e164=PHONE).exists()


def test_otp_expires(api) -> None:
    api.post("/api/v1/auth/otp/request/", {"phone": PHONE, "purpose": "REGISTER"}, format="json")
    code = _otp_from_mailbox()
    with time_machine.travel(timezone.now() + timedelta(minutes=6)):
        r = api.post(
            "/api/v1/auth/parent/register/",
            {"phone": PHONE, "otp_code": code, "password": PARENT_PASSWORD, "full_name": "Test Parent"},
            format="json",
        )
    assert r.json()["code"] == "otp_invalid"


def test_otp_stored_only_as_hashes(api) -> None:
    api.post("/api/v1/auth/otp/request/", {"phone": PHONE, "purpose": "REGISTER"}, format="json")
    code = _otp_from_mailbox()
    ch = OtpChallenge.objects.get()
    assert PHONE not in ch.phone_hash
    assert code not in ch.code_hash


def test_otp_request_is_throttled_per_phone(api) -> None:
    statuses = [
        api.post("/api/v1/auth/otp/request/", {"phone": PHONE, "purpose": "REGISTER"}, format="json").status_code
        for _ in range(7)
    ]
    assert statuses[:5] == [202] * 5
    assert statuses[-1] == 429


def test_login_errors_do_not_reveal_whether_account_exists(api, make_parent) -> None:
    parent = make_parent()
    unknown = api.post("/api/v1/auth/login/", {"identifier": "+998909999999", "password": "x" * 12}, format="json")
    wrong = api.post("/api/v1/auth/login/", {"identifier": parent.phone_e164, "password": "x" * 12}, format="json")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json()["code"] == wrong.json()["code"] == "invalid_credentials"


def test_child_pin_lockout_publishes_parent_notification_event(api, make_parent, make_child) -> None:
    child = make_child(make_parent())
    for _ in range(5):
        r = api.post("/api/v1/auth/student/login/", {"username": child.username, "pin": "135790"}, format="json")
        assert r.status_code == 401
    r = api.post("/api/v1/auth/student/login/", {"username": child.username, "pin": CHILD_PIN}, format="json")
    assert r.status_code == 429
    assert r.json()["code"] == "account_locked"
    assert OutboxEvent.objects.filter(topic="identity.account_locked", payload_json__user_id=child.pk).exists()
    with time_machine.travel(timezone.now() + timedelta(minutes=16)):
        login_child(api, child)


def test_session_rotates_on_login(api, make_parent) -> None:
    parent = make_parent()
    api.get("/api/v1/auth/csrf/")
    before = api.cookies.get("uz_session")
    login_parent(api, parent)
    after = api.cookies.get("uz_session")
    assert after is not None
    assert before is None or before.value != after.value


def test_sessions_list_and_revoke(api, make_parent) -> None:
    from rest_framework.test import APIClient

    parent = make_parent()
    other_device = APIClient()
    login_parent(other_device, parent)
    login_parent(api, parent)
    sessions = api.get("/api/v1/me/sessions/").json()["results"]
    assert len(sessions) == 2
    other = next(s for s in sessions if not s["current"])
    assert api.delete(f"/api/v1/me/sessions/{other['id']}/").status_code == 204
    assert other_device.get("/api/v1/me/").status_code in (401, 403)
    assert api.get("/api/v1/me/").status_code == 200


def test_staff_cannot_reach_studio_without_mfa(api, make_staff) -> None:
    staff = make_staff()
    login_staff(api, staff, with_mfa=False)
    r = api.get("/api/v1/studio/whoami/")
    assert r.status_code == 403
    assert r.json()["code"] == "mfa_required"
    api.post("/api/v1/staff/mfa/totp/setup/")
    assert api.post("/api/v1/staff/mfa/totp/verify/", {"code": "000000"}, format="json").status_code == 400
    assert api.post("/api/v1/staff/mfa/totp/verify/", {"code": totp_now(staff)}, format="json").status_code == 200
    assert api.get("/api/v1/studio/whoami/").status_code == 200
    # A second setup is refused once a device is confirmed.
    assert api.post("/api/v1/staff/mfa/totp/setup/").status_code == 403


def test_totp_secret_encrypted_at_rest(api, make_staff) -> None:
    staff = make_staff()
    login_staff(api, staff, with_mfa=False)
    uri = api.post("/api/v1/staff/mfa/totp/setup/").json()["provisioning_uri"]
    secret = re.search(r"secret=([A-Z2-7]+)", uri).group(1)  # type: ignore[union-attr]
    assert secret not in staff.mfa_devices.get().secret_encrypted


def test_staff_idle_timeout(api, make_staff) -> None:
    staff = make_staff()
    login_staff(api, staff)
    with time_machine.travel(timezone.now() + timedelta(minutes=31)):
        assert api.get("/api/v1/me/").status_code in (401, 403)


def test_parent_cannot_read_or_edit_unlinked_child(api, make_parent, make_child) -> None:
    child = make_child(make_parent())
    login_parent(api, make_parent())
    assert api.get(f"/api/v1/parent/children/{child.public_id}/").status_code == 404
    r = api.patch(f"/api/v1/parent/children/{child.public_id}/", {"grade": 5}, format="json")
    assert r.status_code == 404


def test_parent_resets_child_pin_and_child_sessions_are_revoked(api, make_parent, make_child) -> None:
    from rest_framework.test import APIClient

    parent = make_parent()
    child = make_child(parent)
    child_client = APIClient()
    login_child(child_client, child)
    login_parent(api, parent)
    r = api.patch(f"/api/v1/parent/children/{child.public_id}/", {"pin": "731946"}, format="json")
    assert r.status_code == 200
    assert child_client.get("/api/v1/me/").status_code in (401, 403)
    assert UserSession.objects.filter(user=child, revoked_at=None).count() == 0


def test_weak_pin_rejected(api, make_parent, consent_docs) -> None:
    login_parent(api, make_parent())
    for d in consent_docs:
        if d.locale == "uz":
            api.post("/api/v1/parent/consents/", {"code": d.code, "version": 1}, format="json")
    r = api.post(
        "/api/v1/parent/children/",
        {"display_name": "Lola", "username": "lola01", "pin": "123456", "birth_year": 2015, "grade": 4},
        format="json",
    )
    assert r.status_code == 400
    assert r.json()["errors"]["pin"] == ["weak_pin"]


def test_handoff_login_is_single_use(api, make_parent, make_child) -> None:
    parent = make_parent()
    child = make_child(parent)
    login_parent(api, parent)
    token = api.post(f"/api/v1/parent/children/{child.public_id}/handoff/").json()["token"]
    r = api.post("/api/v1/auth/student/handoff/", {"token": token}, format="json")
    assert r.status_code == 200
    assert r.json()["kind"] == UserKind.STUDENT
    assert api.post("/api/v1/auth/student/handoff/", {"token": token}, format="json").status_code == 401


def test_consent_withdrawal_is_recorded_not_deleted(api, make_parent, consent_docs) -> None:
    login_parent(api, make_parent())
    rec = api.post("/api/v1/parent/consents/", {"code": "terms_of_service", "version": 1}, format="json").json()
    r = api.post(f"/api/v1/parent/consents/{rec['id']}/withdraw/")
    assert r.status_code == 200
    assert r.json()["withdrawn_at"] is not None
    assert ConsentRecord.objects.count() == 1
    assert AuditEvent.objects.filter(action="identity.consent.withdrawn").exists()


def test_profile_locale_wins_over_accept_language(api, make_parent) -> None:
    parent = make_parent()
    parent.preferred_locale = "ru"
    parent.save()
    login_parent(api, parent)
    r = api.get("/api/v1/me/", HTTP_ACCEPT_LANGUAGE="uz")
    assert r["Content-Language"] == "ru"
