"""Register (or remove) the Telegram webhook (ADR-0012).

Telegram then calls /api/v1/auth/telegram/webhook/ with the `X-Telegram-Bot-Api-Secret-Token` header, which the
endpoint verifies against TELEGRAM_WEBHOOK_SECRET. The URL must be public HTTPS.
"""

from typing import Any
from urllib.parse import urlparse

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from ustozjon.core.providers import load_provider


class Command(BaseCommand):
    help = "Register the Telegram webhook (https URL) or remove it with --delete."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--url", help="Public HTTPS URL of /api/v1/auth/telegram/webhook/")
        parser.add_argument("--delete", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        provider = load_provider(settings.TELEGRAM_PROVIDER)
        if getattr(provider, "is_mock", False) or not hasattr(provider, "set_webhook"):
            raise CommandError("The mock Telegram provider has no webhook; configure the aiogram provider.")
        if options["delete"]:
            provider.delete_webhook()
            self.stdout.write(self.style.SUCCESS("Webhook removed"))
            return
        url = options["url"] or ""
        if urlparse(url).scheme != "https":
            raise CommandError("--url must be an https URL")
        if len(settings.TELEGRAM_WEBHOOK_SECRET) < 32:
            raise CommandError("TELEGRAM_WEBHOOK_SECRET must be set (at least 32 random characters)")
        provider.set_webhook(url, settings.TELEGRAM_WEBHOOK_SECRET)
        self.stdout.write(self.style.SUCCESS("Webhook registered"))
