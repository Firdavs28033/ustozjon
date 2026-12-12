from celery import shared_task

from . import privacy


@shared_task(name="ustozjon.identity.tasks.build_export", ignore_result=True, acks_late=True)
def build_export(data_request_id: int) -> None:
    privacy.complete_export(data_request_id)


@shared_task(name="ustozjon.identity.tasks.process_due_data_requests", ignore_result=True)
def process_due_data_requests() -> dict[str, int]:
    return privacy.process_due()


@shared_task(name="ustozjon.identity.tasks.send_security_notice", ignore_result=True)
def send_security_notice(user_id: int, kind: str, params: dict[str, str]) -> None:
    """Login and account-security notices to the parent's linked Telegram account (if any)."""
    from django.conf import settings

    from ustozjon.core.providers import load_provider

    from . import crypto
    from .models import AuthIdentity, AuthProvider, User
    from .telegram.texts import t

    identity = AuthIdentity.objects.filter(user_id=user_id, provider=AuthProvider.TELEGRAM).first()
    user = User.objects.filter(pk=user_id).first()
    if identity is None or user is None:
        return
    text = t(
        f"notice_{kind}", user.preferred_locale, method=params.get("provider", ""), device=params.get("device") or "?"
    )
    load_provider(settings.TELEGRAM_PROVIDER).send_message(int(crypto.decrypt(identity.subject_encrypted)), text)
