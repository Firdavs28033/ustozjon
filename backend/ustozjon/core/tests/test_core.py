import logging

import pytest
from django.test import override_settings

from ustozjon.core import services
from ustozjon.core.errors import ProblemError
from ustozjon.core.logging import scrub
from ustozjon.core.models import AppendOnlyError, AuditEvent, OutboxEvent
from ustozjon.core.providers import MockProviderInProductionError, load_provider

pytestmark = pytest.mark.django_db


def test_audit_events_are_append_only() -> None:
    event = services.audit("test.action", object_type="x", object_id="1")
    event.action = "changed"
    with pytest.raises(AppendOnlyError):
        event.save()
    with pytest.raises(AppendOnlyError):
        event.delete()
    assert AuditEvent.objects.get().action == "test.action"


def test_outbox_dispatch_is_at_least_once_and_retries_failures() -> None:
    received: list[dict] = []
    calls = {"n": 0}

    def flaky(payload: dict) -> None:
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom")
        received.append(payload)

    services.subscribe("test.flaky", flaky)
    services.publish("test.flaky", {"id": 1})
    assert services.dispatch_pending() == 0
    event = OutboxEvent.objects.get()
    assert event.status == "PENDING"
    assert event.attempts == 1
    OutboxEvent.objects.update(available_at=event.created_at)
    assert services.dispatch_pending() == 1
    assert received == [{"id": 1, "event_id": event.pk}]
    assert OutboxEvent.objects.get().status == "DISPATCHED"


def test_idempotency_replays_same_response_and_rejects_different_body() -> None:
    calls = {"n": 0}

    def op() -> tuple[int, dict]:
        calls["n"] += 1
        return 201, {"n": calls["n"]}

    first = services.run_idempotent(key="k1", actor_id=1, endpoint="e", request_data={"a": 1}, operation=op)
    second = services.run_idempotent(key="k1", actor_id=1, endpoint="e", request_data={"a": 1}, operation=op)
    assert first == second == (201, {"n": 1})
    with pytest.raises(ProblemError) as exc:
        services.run_idempotent(key="k1", actor_id=1, endpoint="e", request_data={"a": 2}, operation=op)
    assert exc.value.status_code == 409


def test_mock_providers_are_refused_in_production() -> None:
    with pytest.raises(MockProviderInProductionError):
        load_provider("ustozjon.identity.providers.MockSmsProvider", environment="production")
    assert load_provider("ustozjon.identity.providers.MockSmsProvider", environment="development") is not None


def test_system_check_fails_with_mock_provider_in_production() -> None:
    from ustozjon.core.checks import mock_providers_refused_in_production

    with override_settings(ENVIRONMENT="production"):
        errors = mock_providers_refused_in_production(None)
    # Defaults: mock SMS and mock Telegram are refused; the Django e-mail adapter is not a mock.
    assert sorted(e.msg.split()[0] for e in errors) == ["SMS_PROVIDER", "TELEGRAM_PROVIDER"]
    assert {e.id for e in errors} == {"ustozjon.E001"}
    with override_settings(
        ENVIRONMENT="production",
        SMS_PROVIDER="ustozjon.identity.providers.DisabledSmsProvider",
        TELEGRAM_PROVIDER="ustozjon.identity.telegram.providers.AiogramTelegramProvider",
    ):
        assert mock_providers_refused_in_production(None) == []


@pytest.mark.parametrize(
    ("raw", "leaked"),
    [
        ("sms to +998901234567 sent", "+998901234567"),
        ("user parent@example.com logged in", "parent@example.com"),
        ("otp=482915 verified", "482915"),
        ("pin: 135790", "135790"),
    ],
)
def test_log_scrubber_removes_pii(raw: str, leaked: str) -> None:
    assert leaked not in scrub(raw)


def test_scrubbing_filter_applies_to_records() -> None:
    from ustozjon.core.logging import PiiScrubbingFilter

    record = logging.LogRecord("x", logging.INFO, __file__, 1, "phone %s", ("+998901234567",), None)
    PiiScrubbingFilter().filter(record)
    assert "+998901234567" not in record.getMessage()


def test_health_and_security_headers(client) -> None:
    r = client.get("/api/v1/health/")
    assert r.status_code == 200
    assert r["Content-Security-Policy"].startswith("default-src 'none'")
    assert r["X-Content-Type-Options"] == "nosniff"
    assert r["X-Frame-Options"] == "DENY"
    assert r["Cache-Control"] == "no-store"
    assert r["X-Request-ID"]


def test_unknown_api_path_returns_404(client) -> None:
    assert client.get("/api/v1/does-not-exist/").status_code == 404


def test_csrf_enforced_for_unsafe_methods(make_parent) -> None:
    from rest_framework.test import APIClient

    from conftest import PARENT_PASSWORD

    parent = make_parent()
    strict = APIClient(enforce_csrf_checks=True)
    strict.get("/api/v1/auth/csrf/")
    token = strict.cookies["uz_csrftoken"].value
    r = strict.post(
        "/api/v1/auth/login/",
        {"identifier": parent.phone_e164, "password": PARENT_PASSWORD},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )
    assert r.status_code == 200
    # Authenticated unsafe request without the CSRF header is rejected (SECURITY T5).
    assert strict.post("/api/v1/auth/logout/").status_code == 403
