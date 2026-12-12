"""Provider adapter loading (ADR-0007). Mock providers are refused in production."""

from typing import Any

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils.module_loading import import_string


class MockProviderInProductionError(ImproperlyConfigured):
    pass


def is_mock(provider_class: type) -> bool:
    return provider_class.__name__.startswith("Mock") or bool(getattr(provider_class, "is_mock", False))


def load_provider(dotted_path: str, environment: str | None = None) -> Any:
    provider_class = import_string(dotted_path)
    env = environment or settings.ENVIRONMENT
    if env == "production" and is_mock(provider_class):
        raise MockProviderInProductionError(f"Mock provider {provider_class.__name__} cannot be used in production")
    return provider_class()
