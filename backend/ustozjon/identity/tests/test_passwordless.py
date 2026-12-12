"""Passwordless parent authentication (ADR-0012): functional and security tests.

Telegram traffic uses MockTelegramProvider and simulated Bot API updates posted to the webhook; no real Telegram
account or bot token is involved.
"""

import logging
import re
import secrets
import threading
from datetime import timedelta
from typing import Any

import pytest
import time_machine
from django.core import mail
from django.db import connection
from django.utils import timezone
from rest_framework.test import APIClient

from conftest import login_parent
from ustozjon.identity import crypto, passwordless
from ustozjon.identity.models import AuthChallenge, AuthIdentity, AuthProvider, User
from ustozjon.identity.telegram.providers import MockTelegramProvider
from ustozjon.identity.telegram.texts import t
from ustozjon.platform.services import set_flag

pytestmark = pytest.mark.django_db

WEBHOOK_SECRET = secrets.token_urlsafe(24)
TG_PARENT = 700_000_001
TG_STRANGER = 700_000_002


@pytest.fixture(autouse=True)
def _telegram(settings) -> None:  # type: ignore[no-untyped-def]
    settings.TELEGRAM_WEBHOOK_SECRET = WEBHOOK_SECRET
    settings.TELEGRAM_BOT_USERNAME = "UstozjonTestBot"
    MockTelegramProvider.sent.clear()


# ---------------------------------------------------------------- helpers


def _email_code(address: str) -> str:
    for message in reversed(mail.outbox):
        if address in message.to:
            match = re.search(r"\b(\d{6})\b", message.body)
            assert match
            return match.group(1)
    raise AssertionError("no e-mail code")


def _webhook(update: dict[str, Any], secret: str | None = WEBHOOK_SECRET) -> Any:
    headers = {"HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN": secret} if secret is not None else {}
    return APIClient().post("/api/v1/auth/telegram/webhook/", update, format="json", **headers)


def _tg_start(nonce: str, user_id: int = TG_PARENT) -> Any:
    return _webhook(
        {
            "update_id": 1,
            "message": {
                "message_id": 10,
                "chat": {"id": user_id, "type": "private"},
                "from": {"id": user_id, "is_bot": False, "first_name": "Synthetic", "language_code": "uz"},
                "text": f"/start {nonce}",
            },
        }
    )


def _tg_press(action: str, challenge_id: str, user_id: int = TG_PARENT) -> Any:
    return _webhook(
        {
            "update_id": 2,
            "callback_query": {
                "id": "cb1",
                "from": {"id": user_id, "is_bot": False, "first_name": "Synthetic", "language_code": "uz"},
                "message": {"message_id": 11, "chat": {"id": user_id, "type": "private"}},
                "data": f"{action}:{challenge_id}",
            },
        }
    )


def _start_telegram(client: APIClient, purpose: str = "LOGIN") -> tuple[str, str]:
    r = client.post("/api/v1/auth/telegram/start/", {"purpose": purpose}, format="json")
    assert r.status_code == 201, r.content
    body = r.json()
    nonce = body["deep_link"].split("?start=", 1)[1]
    assert body["deep_link"].startswith("https://t.me/UstozjonTestBot?start=")
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}", nonce)
    return body["challenge_id"], nonce


def _complete(client: APIClient, challenge_id: str, code: str | None = None) -> Any:
    data = {"code": code} if code else {}
    return client.post(f"/api/v1/auth/challenges/{challenge_id}/complete/", data, format="json")


def _register(client: APIClient, name: str = "Synthetic Parent") -> Any:
    return client.post(
        "/api/v1/auth/parent/register/passwordless/", {"full_name": name, "preferred_locale": "uz"}, format="json"
    )


def _email_sign_up(client: APIClient, address: str) -> User:
    challenge_id = client.post("/api/v1/auth/email/start/", {"email": address}, format="json").json()["challenge_id"]
    assert _complete(client, challenge_id, _email_code(address)).json()["result"] == "registration_required"
    r = _register(client)
    assert r.status_code == 201, r.content
    return User.objects.get(public_id=r.json()["id"])


def _telegram_sign_up(client: APIClient, user_id: int = TG_PARENT) -> User:
    challenge_id, nonce = _start_telegram(client)
    _tg_start(nonce, user_id)
    _tg_press("a", challenge_id, user_id)
    assert _complete(client, challenge_id).json()["result"] == "registration_required"
    r = _register(client)
    assert r.status_code == 201
    return User.objects.get(public_id=r.json()["id"])


# ---------------------------------------------------------------- e-mail


def test_email_sign_up_then_sign_in() -> None:
    client = APIClient()
    user = _email_sign_up(client, "parent.one@example.test")
    assert user.kind == "PARENT"
    assert not user.has_usable_password()
    identity = AuthIdentity.objects.get(user=user)
    assert identity.provider == AuthProvider.EMAIL
    assert "parent.one" not in identity.subject_hash
    assert client.get("/api/v1/me/").json()["kind"] == "PARENT"

    other = APIClient()
    cid = other.post("/api/v1/auth/email/start/", {"email": "Parent.One@Example.test"}, format="json").json()[
        "challenge_id"
    ]
    with time_machine.travel(timezone.now() + timedelta(seconds=61)):
        pass
    r = _complete(other, cid, _email_code("parent.one@example.test"))
    assert r.json()["result"] == "signed_in"
    assert r.json()["me"]["id"] == str(user.public_id)
    assert User.objects.filter(kind="PARENT").count() == 1  # no duplicate account


def test_email_start_does_not_reveal_whether_an_account_exists(make_parent) -> None:  # type: ignore[no-untyped-def]
    _email_sign_up(APIClient(), "known@example.test")
    known = APIClient().post("/api/v1/auth/email/start/", {"email": "known2@example.test"}, format="json")
    unknown = APIClient().post("/api/v1/auth/email/start/", {"email": "nobody@example.test"}, format="json")
    assert known.status_code == unknown.status_code == 201
    assert set(known.json()) == set(unknown.json()) == {"challenge_id", "expires_at"}


def test_email_code_attempt_limit_expiry_and_single_use() -> None:
    client = APIClient()
    cid = client.post("/api/v1/auth/email/start/", {"email": "limit@example.test"}, format="json").json()[
        "challenge_id"
    ]
    code = _email_code("limit@example.test")
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        assert _complete(client, cid, wrong).json()["code"] == "auth_invalid"
    assert _complete(client, cid, code).json()["code"] == "auth_invalid"  # locked after five attempts

    client2 = APIClient()
    with time_machine.travel(timezone.now() + timedelta(minutes=2)):
        cid2 = client2.post("/api/v1/auth/email/start/", {"email": "limit@example.test"}, format="json").json()[
            "challenge_id"
        ]
    code2 = _email_code("limit@example.test")
    with time_machine.travel(timezone.now() + timedelta(minutes=8)):
        assert _complete(client2, cid2, code2).json()["code"] == "auth_invalid"  # older than five minutes

    client3 = APIClient()
    with time_machine.travel(timezone.now() + timedelta(minutes=10)):
        cid3 = client3.post("/api/v1/auth/email/start/", {"email": "limit@example.test"}, format="json").json()[
            "challenge_id"
        ]
        code3 = _email_code("limit@example.test")
        assert _complete(client3, cid3, code3).json()["result"] == "registration_required"
        assert _complete(client3, cid3, code3).json()["code"] == "auth_invalid"  # replay


def test_codes_are_hashed_and_never_logged(caplog) -> None:  # type: ignore[no-untyped-def]
    caplog.set_level(logging.DEBUG)
    client = APIClient()
    client.post("/api/v1/auth/email/start/", {"email": "logs@example.test"}, format="json")
    code = _email_code("logs@example.test")
    challenge = AuthChallenge.objects.get()
    assert code not in challenge.code_hash
    assert "logs@example.test" not in challenge.subject_encrypted
    assert code not in caplog.text
    assert "logs@example.test" not in caplog.text


def test_email_resend_cooldown() -> None:
    client = APIClient()
    assert client.post("/api/v1/auth/email/start/", {"email": "cool@example.test"}, format="json").status_code == 201
    assert client.post("/api/v1/auth/email/start/", {"email": "cool@example.test"}, format="json").status_code == 429
    with time_machine.travel(timezone.now() + timedelta(seconds=61)):
        assert (
            client.post("/api/v1/auth/email/start/", {"email": "cool@example.test"}, format="json").status_code == 201
        )


# ---------------------------------------------------------------- browser binding, CSRF, fixation


def test_challenge_cannot_be_used_from_another_browser() -> None:
    """Challenge theft / login CSRF: the id (and even the code) is useless outside the initiating browser session."""
    victim = APIClient()
    cid = victim.post("/api/v1/auth/email/start/", {"email": "bound@example.test"}, format="json").json()[
        "challenge_id"
    ]
    attacker = APIClient()
    assert attacker.get(f"/api/v1/auth/challenges/{cid}/").json()["code"] == "auth_invalid"
    assert _complete(attacker, cid, _email_code("bound@example.test")).json()["code"] == "auth_invalid"
    assert _complete(victim, cid, _email_code("bound@example.test")).json()["result"] == "registration_required"


def test_session_key_rotates_on_passwordless_sign_in() -> None:
    client = APIClient()
    _email_sign_up(client, "rotate@example.test")
    client.post("/api/v1/auth/logout/")
    cid = client.post("/api/v1/auth/email/start/", {"email": "rotate@example.test"}, format="json")
    before = client.cookies["uz_session"].value
    with time_machine.travel(timezone.now() + timedelta(seconds=61)):
        pass
    _complete(client, cid.json()["challenge_id"], _email_code("rotate@example.test"))
    assert client.cookies["uz_session"].value != before


# ---------------------------------------------------------------- Telegram one-click


def test_telegram_one_click_sign_up_and_sign_in() -> None:
    client = APIClient()
    user = _telegram_sign_up(client)
    identity = AuthIdentity.objects.get(user=user)
    assert identity.provider == AuthProvider.TELEGRAM
    assert crypto.decrypt(identity.subject_encrypted) == str(TG_PARENT)
    # The bot asked for explicit confirmation with confirm / code / cancel buttons.
    first = MockTelegramProvider.sent[0]
    assert [b[1][:2] for row in first["buttons"] for b in row] == ["a:", "c:", "x:"]

    browser = APIClient()
    cid, nonce = _start_telegram(browser)
    _tg_start(nonce)
    assert browser.get(f"/api/v1/auth/challenges/{cid}/").json()["status"] == "CLAIMED"
    _tg_press("a", cid)
    assert browser.get(f"/api/v1/auth/challenges/{cid}/").json()["status"] == "APPROVED"
    r = _complete(browser, cid)
    assert r.json()["result"] == "signed_in"
    assert r.json()["me"]["id"] == str(user.public_id)
    assert _complete(browser, cid).json()["code"] == "auth_invalid"  # consumed permanently


def test_opening_the_bot_alone_does_not_authenticate() -> None:
    client = APIClient()
    cid, nonce = _start_telegram(client)
    _tg_start(nonce)
    assert _complete(client, cid).json()["code"] == "auth_invalid"


def test_another_telegram_account_cannot_claim_or_approve() -> None:
    client = APIClient()
    cid, nonce = _start_telegram(client)
    _tg_start(nonce, TG_PARENT)
    _tg_start(nonce, TG_STRANGER)  # second claim refused
    assert MockTelegramProvider.sent[-1]["text"] == t("link_invalid", "uz")
    _tg_press("a", cid, TG_STRANGER)  # approval by a different account refused
    assert client.get(f"/api/v1/auth/challenges/{cid}/").json()["status"] == "CLAIMED"


def test_telegram_cancel_from_bot_and_from_browser() -> None:
    client = APIClient()
    cid, nonce = _start_telegram(client)
    _tg_start(nonce)
    _tg_press("x", cid)
    assert client.get(f"/api/v1/auth/challenges/{cid}/").json()["status"] == "CANCELLED"
    _tg_press("a", cid)
    assert _complete(client, cid).json()["code"] == "auth_invalid"

    cid2, nonce2 = _start_telegram(client)
    assert client.post(f"/api/v1/auth/challenges/{cid2}/cancel/").status_code == 204
    _tg_start(nonce2)
    assert MockTelegramProvider.sent[-1]["text"] == t("link_invalid", "uz")


def test_telegram_challenge_expires_after_five_minutes() -> None:
    client = APIClient()
    cid, nonce = _start_telegram(client)
    with time_machine.travel(timezone.now() + timedelta(minutes=6)):
        _tg_start(nonce)
        assert MockTelegramProvider.sent[-1]["text"] == t("link_invalid", "uz")
        assert client.get(f"/api/v1/auth/challenges/{cid}/").json()["status"] == "EXPIRED"


def test_bot_ignores_group_chats_and_bots() -> None:
    client = APIClient()
    _, nonce = _start_telegram(client)
    _webhook(
        {
            "update_id": 3,
            "message": {
                "message_id": 1,
                "chat": {"id": -100, "type": "group"},
                "from": {"id": TG_PARENT, "is_bot": False},
                "text": f"/start {nonce}",
            },
        }
    )
    assert AuthChallenge.objects.get().status == AuthChallenge.Status.PENDING
    assert MockTelegramProvider.sent == []


# ---------------------------------------------------------------- Telegram code


def test_telegram_code_alternative_with_attempt_limit_and_cooldown() -> None:
    user = _telegram_sign_up(APIClient())
    client = APIClient()
    cid, nonce = _start_telegram(client)
    _tg_start(nonce)
    _tg_press("c", cid)
    code = re.search(r"\b(\d{6})\b", MockTelegramProvider.sent[-1]["text"]).group(1)  # type: ignore[union-attr]
    _tg_press("c", cid)  # resend within the cooldown: no new code
    assert MockTelegramProvider.sent[-1].get("edit")
    assert MockTelegramProvider.sent[-1]["text"] == t("code_wait", "uz")
    other = APIClient()
    assert _complete(other, cid, code).json()["code"] == "auth_invalid"  # bound to the browser
    r = _complete(client, cid, code)
    assert r.json()["result"] == "signed_in"
    assert r.json()["me"]["id"] == str(user.public_id)


def test_telegram_code_attempt_limit() -> None:
    client = APIClient()
    cid, nonce = _start_telegram(client)
    _tg_start(nonce)
    _tg_press("c", cid)
    code = re.search(r"\b(\d{6})\b", MockTelegramProvider.sent[-1]["text"]).group(1)  # type: ignore[union-attr]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        _complete(client, cid, wrong)
    assert _complete(client, cid, code).json()["code"] == "auth_invalid"


# ---------------------------------------------------------------- webhook


def test_webhook_rejects_spoofed_requests(settings) -> None:  # type: ignore[no-untyped-def]
    client = APIClient()
    cid, nonce = _start_telegram(client)
    assert _tg_start(nonce).status_code == 200
    assert _webhook({"update_id": 9}, secret="wrong-secret").status_code == 403
    assert _webhook({"update_id": 9}, secret=None).status_code == 403
    r = _webhook(
        {
            "update_id": 9,
            "callback_query": {
                "id": "x",
                "from": {"id": TG_PARENT},
                "message": {"message_id": 1, "chat": {"id": TG_PARENT}},
                "data": f"a:{cid}",
            },
        },
        secret="wrong-secret",
    )
    assert r.status_code == 403
    assert client.get(f"/api/v1/auth/challenges/{cid}/").json()["status"] == "CLAIMED"
    settings.TELEGRAM_WEBHOOK_SECRET = ""
    assert _webhook({"update_id": 9}).status_code == 404  # disabled without a configured secret


# ---------------------------------------------------------------- privilege boundaries


@pytest.mark.parametrize("kind", ["staff", "student"])
def test_passwordless_methods_never_sign_in_staff_or_children(kind, make_staff, make_parent, make_child) -> None:  # type: ignore[no-untyped-def]
    from ustozjon.identity.models import RoleCode

    target = make_staff(RoleCode.SUPER_ADMIN) if kind == "staff" else make_child(make_parent())
    AuthIdentity.objects.create(
        user=target,
        provider=AuthProvider.TELEGRAM,
        subject_hash=passwordless.subject_hash(AuthProvider.TELEGRAM, str(TG_STRANGER)),
        subject_encrypted=crypto.encrypt(str(TG_STRANGER)),
        verified_at=timezone.now(),
    )
    client = APIClient()
    cid, nonce = _start_telegram(client)
    _tg_start(nonce, TG_STRANGER)
    _tg_press("a", cid, TG_STRANGER)
    assert _complete(client, cid).json()["code"] == "auth_invalid"
    assert client.get("/api/v1/me/").status_code in (401, 403)


def test_suspended_parent_cannot_sign_in() -> None:
    user = _email_sign_up(APIClient(), "paused@example.test")
    User.objects.filter(pk=user.pk).update(suspended_at=timezone.now())
    client = APIClient()
    with time_machine.travel(timezone.now() + timedelta(seconds=61)):
        cid = client.post("/api/v1/auth/email/start/", {"email": "paused@example.test"}, format="json").json()[
            "challenge_id"
        ]
        assert _complete(client, cid, _email_code("paused@example.test")).json()["code"] == "account_suspended"


# ---------------------------------------------------------------- linking and removing methods


def test_parent_links_and_removes_methods(make_parent, django_capture_on_commit_callbacks) -> None:  # type: ignore[no-untyped-def]
    parent = make_parent()  # legacy phone + password account
    client = APIClient()
    login_parent(client, parent)
    cid = client.post(
        "/api/v1/auth/email/start/", {"email": "link@example.test", "purpose": "LINK"}, format="json"
    ).json()["challenge_id"]
    assert _complete(client, cid, _email_code("link@example.test")).json()["result"] == "linked"
    cid, nonce = _start_telegram(client, "LINK")
    _tg_start(nonce)
    assert "Telegram" in MockTelegramProvider.sent[-1]["text"]
    _tg_press("a", cid)
    assert _complete(client, cid).json()["result"] == "linked"
    methods = client.get("/api/v1/me/login-methods/").json()["results"]
    assert {m["provider"] for m in methods} == {"EMAIL", "TELEGRAM"}
    assert "link@example.test" not in str(methods)  # masked

    # The linked e-mail now signs in to the same account (no duplicate).
    other = APIClient()
    with time_machine.travel(timezone.now() + timedelta(seconds=61)):
        cid2 = other.post("/api/v1/auth/email/start/", {"email": "link@example.test"}, format="json").json()[
            "challenge_id"
        ]
        assert _complete(other, cid2, _email_code("link@example.test")).json()["me"]["id"] == str(parent.public_id)

    email_id = next(m["id"] for m in methods if m["provider"] == "EMAIL")
    tg_id = next(m["id"] for m in methods if m["provider"] == "TELEGRAM")
    with django_capture_on_commit_callbacks(execute=True):
        assert client.delete(f"/api/v1/me/login-methods/{email_id}/").status_code == 204
    r = client.delete(f"/api/v1/me/login-methods/{tg_id}/")
    assert r.status_code == 409
    assert r.json()["code"] == "last_login_method"
    # Security notices went to the linked Telegram account.
    assert any(t("notice_method_removed", "uz", method="EMAIL") == m["text"] for m in MockTelegramProvider.sent)


def test_linking_requires_recent_sign_in_and_cannot_steal_identities(make_parent) -> None:  # type: ignore[no-untyped-def]
    _email_sign_up(APIClient(), "taken@example.test")
    parent = make_parent()
    client = APIClient()
    login_parent(client, parent)
    with time_machine.travel(timezone.now() + timedelta(minutes=11)):
        r = client.post("/api/v1/auth/email/start/", {"email": "new@example.test", "purpose": "LINK"}, format="json")
        assert r.json()["code"] == "reauth_required"
    with time_machine.travel(timezone.now() + timedelta(seconds=61)):
        cid = client.post(
            "/api/v1/auth/email/start/", {"email": "taken@example.test", "purpose": "LINK"}, format="json"
        ).json()["challenge_id"]
        r = _complete(client, cid, _email_code("taken@example.test"))
    assert r.status_code == 409
    assert r.json()["code"] == "link_failed"
    assert not AuthIdentity.objects.filter(user=parent).exists()
    anon = APIClient()
    assert anon.post("/api/v1/auth/telegram/start/", {"purpose": "LINK"}, format="json").status_code == 403


def test_pending_registration_expires() -> None:
    client = APIClient()
    cid = client.post("/api/v1/auth/email/start/", {"email": "late@example.test"}, format="json").json()["challenge_id"]
    _complete(client, cid, _email_code("late@example.test"))
    with time_machine.travel(timezone.now() + timedelta(minutes=16)):
        assert _register(client).json()["code"] == "auth_invalid"
    assert not User.objects.filter(kind="PARENT").exists()


# ---------------------------------------------------------------- flags


def test_flags_are_enforced_server_side() -> None:
    set_flag("auth_email_otp", enabled=False)
    assert APIClient().post("/api/v1/auth/email/start/", {"email": "f@example.test"}, format="json").status_code == 404
    set_flag("auth_telegram", enabled=False)
    client = APIClient()
    cid, nonce = _start_telegram(client)  # still allowed: the Telegram code method is on
    _tg_start(nonce)
    _tg_press("a", cid)
    assert _complete(client, cid).status_code == 404  # one-click exchange is off
    set_flag("auth_telegram_otp", enabled=False)
    assert client.post("/api/v1/auth/telegram/start/", {}, format="json").status_code == 404
    methods = APIClient().get("/api/v1/auth/methods/").json()["methods"]
    assert methods == []
    assert APIClient().post("/api/v1/auth/otp/request/", {"phone": "+998901234567"}, format="json").status_code == 404


def test_bot_texts_are_translated() -> None:
    for key in ("welcome", "confirm", "btn_yes", "code", "notice_login"):
        params = {"device": "d", "time": "t", "code": "123456", "method": "m"}
        english = t(key, "en", **params)
        assert t(key, "uz", **params) != english
        assert t(key, "ru", **params) != english


# ---------------------------------------------------------------- concurrency


@pytest.mark.django_db(transaction=True)
def test_concurrent_redemption_consumes_once() -> None:
    client = APIClient()
    cid = client.post("/api/v1/auth/email/start/", {"email": "race@example.test"}, format="json").json()["challenge_id"]
    code = _email_code("race@example.test")
    session_cookie = client.cookies["uz_session"].value
    results: list[str] = []

    def redeem() -> None:
        c = APIClient()
        c.cookies["uz_session"] = session_cookie
        body = _complete(c, cid, code).json()
        results.append(body.get("result") or body.get("code"))
        connection.close()

    threads = [threading.Thread(target=redeem) for _ in range(4)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert sorted(results).count("registration_required") == 1
    assert results.count("auth_invalid") == 3
