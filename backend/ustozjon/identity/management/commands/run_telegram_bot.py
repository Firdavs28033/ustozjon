"""Local / small-scale Telegram bot runner using long polling (ADR-0012).

Production may use the verified webhook instead (`set_telegram_webhook`). Polling removes any webhook first, since
Telegram delivers updates to only one of the two. Refuses to run with the mock provider or without a token.
"""

import logging
import time
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError, CommandParser

from ustozjon.core.providers import load_provider
from ustozjon.identity.telegram import bot

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Run the Telegram bot with long polling (needs TELEGRAM_BOT_TOKEN and the aiogram provider)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--once", action="store_true", help="Process one batch of updates and exit.")
        parser.add_argument("--timeout", type=int, default=25)

    def handle(self, *args: Any, **options: Any) -> None:
        provider = load_provider(settings.TELEGRAM_PROVIDER)
        if getattr(provider, "is_mock", False) or not hasattr(provider, "get_updates"):
            raise CommandError("The mock Telegram provider cannot poll Telegram; configure the aiogram provider.")
        provider.delete_webhook()
        self.stdout.write("Polling Telegram for updates (Ctrl+C to stop)")
        offset: int | None = None
        while True:
            try:
                updates = provider.get_updates(offset, timeout=options["timeout"])
            except Exception:  # noqa: BLE001 - network hiccups must not stop the bot
                logger.warning("Telegram polling failed; retrying", exc_info=False)
                if options["once"]:
                    raise
                time.sleep(5)
                continue
            for update in updates:
                offset = int(update["update_id"]) + 1
                bot.handle_update(update)
            if options["once"]:
                return
