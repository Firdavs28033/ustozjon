"""Telegram Bot API adapters (ADR-0007, ADR-0012).

`AiogramTelegramProvider` talks to the real Bot API with the maintained `aiogram` client; it needs
TELEGRAM_BOT_TOKEN. `MockTelegramProvider` sends nothing to Telegram: in development it drops each message into the
local Mailpit inbox so the flow can be exercised; it is refused in production.
"""

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable, Sequence
from typing import Any, ClassVar, Protocol, TypeVar

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)

Buttons = Sequence[Sequence[tuple[str, str]]]  # rows of (label, callback_data)
T = TypeVar("T")


class TelegramProvider(Protocol):
    def send_message(self, chat_id: int, text: str, buttons: Buttons | None = None) -> int | None: ...

    def edit_message(self, chat_id: int, message_id: int, text: str) -> None: ...

    def answer_callback(self, callback_id: str, text: str | None = None) -> None: ...


class MockTelegramProvider:
    """MOCK: nothing reaches Telegram. Messages go to Mailpit as `[MOCK TELEGRAM]` mails (and `sent` in tests)."""

    is_mock = True
    sent: ClassVar[list[dict[str, Any]]] = []

    def send_message(self, chat_id: int, text: str, buttons: Buttons | None = None) -> int | None:
        record = {"chat_id": chat_id, "text": text, "buttons": [list(row) for row in buttons or []]}
        MockTelegramProvider.sent.append(record)
        send_mail(
            subject=f"[MOCK TELEGRAM] to {chat_id}",
            message="[MOCK TELEGRAM - development only]\n" + json.dumps(record, ensure_ascii=False, indent=1),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=["mock-telegram@ustozjon.local"],
        )
        return len(MockTelegramProvider.sent)

    def edit_message(self, chat_id: int, message_id: int, text: str) -> None:
        MockTelegramProvider.sent.append({"chat_id": chat_id, "edit": message_id, "text": text, "buttons": []})

    def answer_callback(self, callback_id: str, text: str | None = None) -> None:
        return None


def _run[T](factory: Callable[[Any], Awaitable[T]]) -> T:
    from aiogram import Bot

    async def main() -> T:
        async with Bot(token=settings.TELEGRAM_BOT_TOKEN) as bot:
            return await factory(bot)

    return asyncio.run(main())


class AiogramTelegramProvider:
    """Real Bot API client. Never logs the token, codes or message texts."""

    def __init__(self) -> None:
        if not settings.TELEGRAM_BOT_TOKEN:
            raise RuntimeError("TELEGRAM_BOT_TOKEN is not configured")

    @staticmethod
    def _markup(buttons: Buttons | None) -> Any:
        if not buttons:
            return None
        from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=label, callback_data=data) for label, data in row] for row in buttons
            ]
        )

    def send_message(self, chat_id: int, text: str, buttons: Buttons | None = None) -> int | None:
        markup = self._markup(buttons)
        message = _run(lambda bot: bot.send_message(chat_id=chat_id, text=text, reply_markup=markup))
        return int(message.message_id)

    def edit_message(self, chat_id: int, message_id: int, text: str) -> None:
        _run(lambda bot: bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=text))

    def answer_callback(self, callback_id: str, text: str | None = None) -> None:
        _run(lambda bot: bot.answer_callback_query(callback_query_id=callback_id, text=text))

    # Operator helpers (management commands only).
    def set_webhook(self, url: str, secret: str) -> None:
        _run(
            lambda bot: bot.set_webhook(
                url=url, secret_token=secret, allowed_updates=["message", "callback_query"], drop_pending_updates=True
            )
        )

    def delete_webhook(self) -> None:
        _run(lambda bot: bot.delete_webhook(drop_pending_updates=False))

    def get_updates(self, offset: int | None, timeout: int = 25) -> list[dict[str, Any]]:
        updates = _run(
            lambda bot: bot.get_updates(offset=offset, timeout=timeout, allowed_updates=["message", "callback_query"])
        )
        return [u.model_dump(mode="json", exclude_none=True, by_alias=True) for u in updates]
