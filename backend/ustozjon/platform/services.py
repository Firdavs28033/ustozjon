"""Feature flag evaluation. Single entry point: is_enabled(key, actor)."""

import hashlib
from collections.abc import Callable, Iterable
from functools import wraps
from typing import Any, TypeVar

from django.core.cache import cache
from django.db import transaction
from django.http import Http404

from ustozjon.core import services as core_services

from .models import FeatureFlag

CACHE_KEY = "platform:flags:v1"
CACHE_TTL = 30

F = TypeVar("F", bound=Callable[..., Any])


def _load_flags() -> dict[str, dict[str, Any]]:
    flags = cache.get(CACHE_KEY)
    if flags is None:
        flags = {
            f.key: {
                "enabled": f.enabled,
                "rollout_percent": f.rollout_percent,
                "roles": list(f.roles),
                "allow": set(f.allow_user_ids),
                "deny": set(f.deny_user_ids),
            }
            for f in FeatureFlag.objects.all()
        }
        cache.set(CACHE_KEY, flags, CACHE_TTL)
    return flags


def invalidate_cache() -> None:
    cache.delete(CACHE_KEY)


def _bucket(key: str, user_id: int) -> int:
    digest = hashlib.sha256(f"{key}:{user_id}".encode()).hexdigest()
    return int(digest[:8], 16) % 100


def _actor_roles(actor: Any) -> set[str]:
    getter = getattr(actor, "role_codes", None)
    return set(getter()) if callable(getter) else set()


def is_enabled(key: str, actor: Any = None) -> bool:
    """Unknown flags are disabled (default deny)."""
    flag = _load_flags().get(key)
    if flag is None:
        return False
    user_id = getattr(actor, "pk", None) if getattr(actor, "is_authenticated", False) else None
    if user_id is not None and user_id in flag["deny"]:
        return False
    if user_id is not None and user_id in flag["allow"]:
        return True
    if not flag["enabled"]:
        return False
    if flag["roles"] and not (_actor_roles(actor) & set(flag["roles"])):
        return False
    if flag["rollout_percent"] >= 100:
        return True
    if user_id is None:
        return False
    return _bucket(key, user_id) < flag["rollout_percent"]


def evaluate_all(actor: Any) -> dict[str, bool]:
    return {key: is_enabled(key, actor) for key in sorted(_load_flags())}


def require_flag(key: str) -> Callable[[F], F]:
    """Decorator for API view methods: disabled feature -> 404 so it is not discoverable."""

    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(view: Any, request: Any, *args: Any, **kwargs: Any) -> Any:
            if not is_enabled(key, request.user):
                raise Http404
            return func(view, request, *args, **kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator


def set_flag(key: str, *, enabled: bool, actor: Any = None, **fields: Any) -> FeatureFlag:
    with transaction.atomic():
        flag, _ = FeatureFlag.objects.update_or_create(key=key, defaults={"enabled": enabled, **fields})
        core_services.audit("platform.flag.changed", actor=actor, obj=flag, diff={"enabled": enabled})
        core_services.publish("flag.changed", {"key": key})
        invalidate_cache()
        transaction.on_commit(invalidate_cache)  # again after commit, in case a reader re-cached old values
    return flag


def ensure_flags(definitions: Iterable[tuple[str, bool, str]]) -> None:
    """Create known flags if missing without overriding existing values."""
    for key, enabled, description in definitions:
        FeatureFlag.objects.get_or_create(key=key, defaults={"enabled": enabled, "description": description})
    invalidate_cache()
