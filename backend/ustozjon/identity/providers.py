"""Delivery adapters (ADR-0007): SMS (mock only; disabled by flag `auth_sms`) and e-mail (ADR-0012)."""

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


class DisabledSmsProvider:
    """Production default while no SMS provider is approved (flag `auth_sms` off). Every send is refused."""

    def send_otp(self, phone_e164: str, code: str, locale: str) -> None:
        raise RuntimeError("SMS delivery is disabled: no SMS provider has been approved")

    def send_guardian_invite(self, phone_e164: str, link: str, locale: str) -> None:
        raise RuntimeError("SMS delivery is disabled: no SMS provider has been approved")


class EmailProvider(Protocol):
    def send_login_code(self, email: str, code: str, locale: str) -> None: ...

    def send_guardian_invite(self, email: str, link: str, locale: str) -> None: ...


class DjangoEmailProvider:
    """Sends through Django's configured e-mail backend: Mailpit in development, an approved SMTP or
    transactional provider in production (none is approved yet; see BUDGET.md). Codes are never logged."""

    def send_login_code(self, email: str, code: str, locale: str) -> None:
        from django.utils import translation
        from django.utils.translation import gettext as _

        with translation.override(locale):
            subject = _("Your Ustozjon sign-in code")
            body = _(
                "Your sign-in code: %(code)s\n\nIt is valid for 5 minutes. If you did not try to sign in to "
                "Ustozjon, ignore this message. Never share this code with anyone."
            ) % {"code": code}
        send_mail(subject=subject, message=body, from_email=settings.DEFAULT_FROM_EMAIL, recipient_list=[email])
        logger.info("E-mail sign-in code sent")

    def send_guardian_invite(self, email: str, link: str, locale: str) -> None:
        from django.utils import translation
        from django.utils.translation import gettext as _

        with translation.override(locale):
            subject = _("Invitation to Ustozjon")
            body = _(
                "You have been invited to become a guardian of a child on Ustozjon.\n"
                "Open this link within 72 hours and sign in with this e-mail address:\n%(link)s\n"
            ) % {"link": link}
        send_mail(subject=subject, message=body, from_email=settings.DEFAULT_FROM_EMAIL, recipient_list=[email])
        logger.info("E-mail guardian invitation sent")
