"""System checks for identity settings. Run on every manage.py command, server start and deploy."""

from typing import Any

from django.conf import settings
from django.core.checks import Error, register

from . import export_crypto


@register()
def data_export_keys_configured(app_configs: Any, **kwargs: Any) -> list[Error]:
    try:
        entries = export_crypto.parse_key_ring(settings.DATA_EXPORT_KEYS)
    except export_crypto.ExportKeyConfigError as exc:
        return [Error(str(exc), id="ustozjon.E010")]
    if settings.ENVIRONMENT == "production" and any(
        export_crypto.is_placeholder_secret(secret) for _, secret in entries
    ):
        return [
            Error(
                "DATA_EXPORT_KEYS contains a development placeholder or a secret shorter than 32 characters",
                id="ustozjon.E011",
            )
        ]
    return []
