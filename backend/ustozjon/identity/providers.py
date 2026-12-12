"""SMS provider adapters (ADR-0007). Only the mock exists in Phase 1 (OD-04: real SMS needs budget approval)."""

import logging
from typing import Protocol

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


class SmsProvider(Protocol):
    def send_otp(self, phone_e164: str, code: str, locale: str) -> None: ...

    def send_guardian_invite(self, phone_e164: str, link: str, locale: str) -> None: ...


class MockSmsProvider:
    """MOCK: no SMS is sent. In development the code is delivered to the local Mailpit inbox.

    Refused in production by ustozjon.core.providers / system check ustozjon.E001.
    """

    is_mock = True
    SUBJECT = "[MOCK SMS] Ustozjon OTP"

    def send_otp(self, phone_e164: str, code: str, locale: str) -> None:
        masked = phone_e164[:4] + "*" * max(len(phone_e164) - 8, 0) + phone_e164[-4:]
        send_mail(
            subject=self.SUBJECT,
            message=f"[MOCK SMS - development only]\nTo: {phone_e164}\nCode: {code}\nLocale: {locale}\n",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=["mock-sms@ustozjon.local"],
        )
        logger.info("MOCK SMS OTP delivered to local sink for %s", masked)

    def send_guardian_invite(self, phone_e164: str, link: str, locale: str) -> None:
        send_mail(
            subject="[MOCK SMS] Ustozjon guardian invitation",
            message=f"[MOCK SMS - development only]\nTo: {phone_e164}\nLink: {link}\nLocale: {locale}\n",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=["mock-sms@ustozjon.local"],
        )
        logger.info("MOCK SMS guardian invitation delivered to local sink")
