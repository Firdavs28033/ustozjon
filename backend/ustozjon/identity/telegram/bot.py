"""Handles Telegram updates for the authentication bot (webhook or local polling).

Only private chats, only `/start <nonce>` and our own inline buttons. No profile data is stored: the numeric user id
(as a keyed hash plus the encrypted chat id needed to reply) is the only Telegram data kept.
"""

import logging
from typing import Any

from django.conf import settings
from django.utils import timezone

from ustozjon.core.providers import load_provider
from ustozjon.identity import passwordless
from ustozjon.identity.models import AuthChallenge

from .texts import bot_locale, t

logger = logging.getLogger(__name__)


def _provider() -> Any:
    return load_provider(settings.TELEGRAM_PROVIDER)


def handle_update(update: dict[str, Any]) -> None:
    try:
        if "message" in update:
            _on_message(update["message"])
        elif "callback_query" in update:
            _on_callback(update["callback_query"])
    except Exception:  # noqa: BLE001 - never echo internals to Telegram; details stay in server logs
        logger.exception("Telegram update handling failed")


def _on_message(message: dict[str, Any]) -> None:
    chat = message.get("chat") or {}
    sender = message.get("from") or {}
    if chat.get("type") != "private" or sender.get("is_bot") or not isinstance(sender.get("id"), int):
        return
    locale = bot_locale(sender.get("language_code"))
    text = (message.get("text") or "").strip()
    if not text.startswith("/start"):
        return
    parts = text.split(maxsplit=1)
    if len(parts) == 1:
        _provider().send_message(chat["id"], t("welcome", locale))
        return
    challenge = passwordless.telegram_claim(parts[1][:64], sender["id"], chat["id"])
    if challenge is None:
        _provider().send_message(chat["id"], t("link_invalid", locale))
        return
    key = "confirm_link" if challenge.purpose == AuthChallenge.Purpose.LINK else "confirm"
    body = t(key, locale, device=challenge.device_label or "?", time=timezone.now().strftime("%Y-%m-%d %H:%M"))
    cid = str(challenge.public_id)
    rows = [[(t("btn_yes", locale), f"a:{cid}")], [(t("btn_cancel", locale), f"x:{cid}")]]
    if challenge.purpose == AuthChallenge.Purpose.LOGIN:
        rows.insert(1, [(t("btn_code", locale), f"c:{cid}")])
    _provider().send_message(chat["id"], body, rows)


def _on_callback(callback: dict[str, Any]) -> None:
    sender = callback.get("from") or {}
    message = callback.get("message") or {}
    chat_id = (message.get("chat") or {}).get("id")
    data = callback.get("data") or ""
    provider = _provider()
    if not isinstance(sender.get("id"), int) or ":" not in data:
        provider.answer_callback(callback.get("id", ""))
        return
    locale = bot_locale(sender.get("language_code"))
    action, challenge_id = data.split(":", 1)
    reply: str
    if action == "a":
        reply = (
            t("approved", locale) if passwordless.telegram_approve(challenge_id, sender["id"]) else t("expired", locale)
        )
    elif action == "x":
        reply = (
            t("cancelled", locale) if passwordless.telegram_cancel(challenge_id, sender["id"]) else t("expired", locale)
        )
    elif action == "c":
        code = passwordless.telegram_issue_code(challenge_id, sender["id"])
        if code is None:
            reply = t("expired", locale)
        elif code == "":
            reply = t("code_wait", locale)
        else:
            provider.answer_callback(callback.get("id", ""))
            if chat_id is not None:
                provider.send_message(chat_id, t("code", locale, code=code))
            return
    else:
        reply = t("expired", locale)
    provider.answer_callback(callback.get("id", ""))
    if chat_id is not None and message.get("message_id"):
        provider.edit_message(chat_id, message["message_id"], reply)
