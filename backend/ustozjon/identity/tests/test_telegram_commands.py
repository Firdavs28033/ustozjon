"""Operator commands for the Telegram bot (ADR-0012). No real Telegram call is made here."""

from typing import Any, ClassVar

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from rest_framework.test import APIClient

from ustozjon.identity.models import AuthChallenge
from ustozjon.identity.telegram.providers import MockTelegramProvider

pytestmark = pytest.mark.django_db


class FakePollingProvider(MockTelegramProvider):
    """Test double: replays canned updates through the polling path; still a mock (sends nothing)."""

    updates: ClassVar[list[dict[str, Any]]] = []
    calls: ClassVar[list[str]] = []

    def delete_webhook(self) -> None:
        FakePollingProvider.calls.append("delete_webhook")

    def set_webhook(self, url: str, secret: str) -> None:
        FakePollingProvider.calls.append(f"set_webhook:{url}")

    def get_updates(self, offset: int | None, timeout: int = 25) -> list[dict[str, Any]]:
        return list(FakePollingProvider.updates)


class PollingProvider(FakePollingProvider):
    is_mock = False


def test_commands_refuse_the_mock_provider(settings) -> None:  # type: ignore[no-untyped-def]
    settings.TELEGRAM_PROVIDER = "ustozjon.identity.telegram.providers.MockTelegramProvider"
    with pytest.raises(CommandError):
        call_command("run_telegram_bot", "--once")
    with pytest.raises(CommandError):
        call_command("set_telegram_webhook", "--url", "https://example.test/hook")


def test_polling_feeds_updates_to_the_bot(settings) -> None:  # type: ignore[no-untyped-def]
    settings.TELEGRAM_PROVIDER = "ustozjon.identity.tests.test_telegram_commands.PollingProvider"
    client = APIClient()
    body = client.post("/api/v1/auth/telegram/start/", {}, format="json").json()
    nonce = body["deep_link"].split("start=")[1]
    FakePollingProvider.calls.clear()
    FakePollingProvider.updates = [
        {
            "update_id": 7,
            "message": {
                "message_id": 1,
                "chat": {"id": 777000111, "type": "private"},
                "from": {"id": 777000111, "is_bot": False, "first_name": "Synthetic"},
                "text": f"/start {nonce}",
            },
        }
    ]
    call_command("run_telegram_bot", "--once")
    assert FakePollingProvider.calls == ["delete_webhook"]
    assert AuthChallenge.objects.get(public_id=body["challenge_id"]).status == AuthChallenge.Status.CLAIMED


def test_set_webhook_requires_https_and_secret(settings) -> None:  # type: ignore[no-untyped-def]
    import secrets

    settings.TELEGRAM_PROVIDER = "ustozjon.identity.tests.test_telegram_commands.PollingProvider"
    settings.TELEGRAM_WEBHOOK_SECRET = ""
    with pytest.raises(CommandError):
        call_command("set_telegram_webhook", "--url", "https://example.test/hook")
    settings.TELEGRAM_WEBHOOK_SECRET = secrets.token_urlsafe(32)
    with pytest.raises(CommandError):
        call_command("set_telegram_webhook", "--url", "http://example.test/hook")
    FakePollingProvider.calls.clear()
    call_command("set_telegram_webhook", "--url", "https://example.test/hook")
    assert FakePollingProvider.calls == ["set_webhook:https://example.test/hook"]
