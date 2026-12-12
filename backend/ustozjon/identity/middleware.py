"""Locale from the user profile, session revocation and staff idle timeout."""

from collections.abc import Callable

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse
from django.utils import timezone, translation

from . import crypto
from .models import UserKind, UserSession
from .services import SESSION_LAST_ACTIVITY_KEY


class UserLocaleMiddleware:
    """Profile locale wins over Accept-Language for authenticated users (API_SPEC §1)."""

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated:
            translation.activate(user.preferred_locale)
            request.LANGUAGE_CODE = user.preferred_locale
        response = self.get_response(request)
        response.setdefault("Content-Language", translation.get_language() or settings.LANGUAGE_CODE)
        return response


class SessionTrackingMiddleware:
    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        user = getattr(request, "user", None)
        if user is not None and user.is_authenticated and request.session.session_key:
            key_hash = crypto.keyed_hash(request.session.session_key, "session")
            row = UserSession.objects.filter(session_key_hash=key_hash).only("revoked_at", "last_seen_at").first()
            now = timezone.now()
            last = request.session.get(SESSION_LAST_ACTIVITY_KEY)
            idle_expired = (
                user.kind == UserKind.STAFF
                and last is not None
                and now.timestamp() - float(last) > settings.STAFF_SESSION_IDLE_SECONDS
            )
            if row is None or row.revoked_at is not None or idle_expired:
                if row is not None and row.revoked_at is None:
                    UserSession.objects.filter(pk=row.pk).update(revoked_at=now)
                logout(request)
            else:
                request.session[SESSION_LAST_ACTIVITY_KEY] = now.timestamp()
                if (now - row.last_seen_at).total_seconds() > 60:
                    UserSession.objects.filter(pk=row.pk).update(last_seen_at=now)
        return self.get_response(request)
