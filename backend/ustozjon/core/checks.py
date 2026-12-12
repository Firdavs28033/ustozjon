from typing import Any

from django.conf import settings
from django.core.checks import Error, register
from django.utils.module_loading import import_string

from .providers import is_mock

PROVIDER_SETTINGS = ["SMS_PROVIDER", "EMAIL_OTP_PROVIDER", "TELEGRAM_PROVIDER"]


@register(deploy=False)
def mock_providers_refused_in_production(app_configs: Any, **kwargs: Any) -> list[Error]:
    if settings.ENVIRONMENT != "production":
        return []
    errors = []
    for name in PROVIDER_SETTINGS:
        if is_mock(import_string(getattr(settings, name))):
            errors.append(Error(f"{name} uses a mock provider in production", id="ustozjon.E001"))
    return errors
