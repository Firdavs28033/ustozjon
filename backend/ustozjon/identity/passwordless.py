"""Passwordless parent authentication (ADR-0012): Telegram one-click, Telegram code, e-mail code.

Every attempt is an `AuthChallenge`: random, single use, at most five minutes, bound to the browser session that
started it (a secret kept server-side in that session; only its keyed hash is stored on the challenge). A challenge
is exchanged for a session only by that same browser, atomically. Telegram identities are keyed by the numeric
Telegram user id. Nothing here proves a phone number, age or parental status; parental consent stays separate.
"""

from __future__ import annotations

import logging
import secrets
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from ustozjon.core import services as core
from ustozjon.core.errors import ProblemError
from ustozjon.core.providers import load_provider

from . import crypto
from .models import AuthChallenge, AuthIdentity, AuthProvider, ParentProfile, RoleCode, User, UserKind
from .services import SESSION_AUTH_AT_KEY, _assign_role, _check_lock, _start_session, has_recent_authentication

logger = logging.getLogger(__name__)

SESSION_BINDING_KEY = "uz_auth_binding"
SESSION_PENDING_REGISTRATION_KEY = "uz_auth_pending_registration"
PENDING_REGISTRATION_SECONDS = 15 * 60


# ---------------------------------------------------------------- helpers


def _invalid() -> ProblemError:
    """One generic error for every challenge failure (no hints about which check failed)."""
    return ProblemError("auth_invalid")


def subject_hash(provider: str, subject: str) -> str:
    return crypto.keyed_hash(subject, f"auth:{provider}")


def normalize_email(email: str) -> str:
    value = email.strip().lower()
    validate_email(value)
    return value


def _binding_hash(request: Any, *, create: bool) -> str | None:
    secret = request.session.get(SESSION_BINDING_KEY)
    if secret is None:
        if not create:
            return None
        secret = secrets.token_urlsafe(32)
        request.session[SESSION_BINDING_KEY] = secret
        request.session.save()
    return crypto.keyed_hash(secret, "auth_binding")


def _require_binding(request: Any, challenge: AuthChallenge) -> None:
    current = _binding_hash(request, create=False)
    if current is None or not secrets.compare_digest(current, challenge.binding_hash):
        raise _invalid()


def _require_link_context(request: Any) -> User:
    user = request.user
    if not user.is_authenticated or user.kind != UserKind.PARENT:
        raise ProblemError("permission_denied", status_code=403)
    if not has_recent_authentication(request):
        raise ProblemError("reauth_required", status_code=403)
    return user  # type: ignore[no-any-return]


def _expiry() -> Any:
    return timezone.now() + timedelta(seconds=settings.AUTH_CHALLENGE_TTL_SECONDS)


def _is_expired(challenge: AuthChallenge) -> bool:
    return challenge.expires_at < timezone.now()


def _device_label(request: Any) -> str:
    return (request.headers.get("User-Agent", "") or "")[:100]


def _telegram() -> Any:
    return load_provider(settings.TELEGRAM_PROVIDER)


def _email() -> Any:
    return load_provider(settings.EMAIL_OTP_PROVIDER)


def _get_for_browser(request: Any, challenge_id: str, *, lock: bool = False) -> AuthChallenge:
    qs = AuthChallenge.objects.select_for_update() if lock else AuthChallenge.objects
    challenge = qs.filter(public_id=challenge_id).first()
    if challenge is None:
        raise _invalid()
    _require_binding(request, challenge)
    return challenge


# ---------------------------------------------------------------- Telegram: browser side


def start_telegram(request: Any, *, purpose: str, locale: str) -> tuple[AuthChallenge, str]:
    initiator = _require_link_context(request) if purpose == AuthChallenge.Purpose.LINK else None
    nonce = secrets.token_urlsafe(32)  # 43 chars of [A-Za-z0-9_-]: fits Telegram's 64-char deep-link payload
    challenge = AuthChallenge.objects.create(
        kind=AuthChallenge.Kind.TELEGRAM,
        purpose=purpose,
        token_hash=crypto.keyed_hash(nonce, "auth_telegram_nonce"),
        binding_hash=_binding_hash(request, create=True) or "",
        expires_at=_expiry(),
        initiated_by=initiator,
        locale=locale,
        device_label=_device_label(request),
    )
    core.audit(
        "identity.auth.challenge_created", actor=initiator, obj=challenge, request=request, diff={"kind": "TELEGRAM"}
    )
    return challenge, f"https://t.me/{settings.TELEGRAM_BOT_USERNAME}?start={nonce}"


def challenge_status(request: Any, challenge_id: str) -> str:
    challenge = _get_for_browser(request, challenge_id)
    if challenge.status in (AuthChallenge.Status.PENDING, AuthChallenge.Status.CLAIMED) and _is_expired(challenge):
        return "EXPIRED"
    return challenge.status


def cancel_from_browser(request: Any, challenge_id: str) -> None:
    with transaction.atomic():
        challenge = _get_for_browser(request, challenge_id, lock=True)
        if challenge.status in (
            AuthChallenge.Status.PENDING,
            AuthChallenge.Status.CLAIMED,
            AuthChallenge.Status.APPROVED,
        ):
            challenge.status = AuthChallenge.Status.CANCELLED
            challenge.save(update_fields=["status", "updated_at"])
            core.audit("identity.auth.challenge_cancelled", obj=challenge, request=request)


# ---------------------------------------------------------------- Telegram: bot side (called from the bot module)


def telegram_claim(nonce: str, telegram_user_id: int, chat_id: int) -> AuthChallenge | None:
    """The bot was opened with this challenge's deep link.

    Binds the challenge to that one Telegram account; nothing is approved yet.
    """
    with transaction.atomic():
        challenge = (
            AuthChallenge.objects.select_for_update()
            .filter(token_hash=crypto.keyed_hash(nonce, "auth_telegram_nonce"), kind=AuthChallenge.Kind.TELEGRAM)
            .first()
        )
        if challenge is None or _is_expired(challenge):
            return None
        tg_hash = subject_hash(AuthProvider.TELEGRAM, str(telegram_user_id))
        if challenge.status == AuthChallenge.Status.CLAIMED and challenge.subject_hash == tg_hash:
            return challenge  # same person opened the link again
        if challenge.status != AuthChallenge.Status.PENDING:
            return None
        challenge.status = AuthChallenge.Status.CLAIMED
        challenge.subject_hash = tg_hash
        challenge.subject_encrypted = crypto.encrypt(str(chat_id))
        challenge.save(update_fields=["status", "subject_hash", "subject_encrypted", "updated_at"])
    return challenge


def _bot_owned(challenge_id: str, telegram_user_id: int) -> AuthChallenge | None:
    challenge = AuthChallenge.objects.select_for_update().filter(public_id=challenge_id).first()
    if (
        challenge is None
        or challenge.kind != AuthChallenge.Kind.TELEGRAM
        or challenge.status != AuthChallenge.Status.CLAIMED
        or _is_expired(challenge)
        or not secrets.compare_digest(
            challenge.subject_hash, subject_hash(AuthProvider.TELEGRAM, str(telegram_user_id))
        )
    ):
        return None
    return challenge


def telegram_approve(challenge_id: str, telegram_user_id: int) -> bool:
    """Explicit confirmation pressed in the bot by the same Telegram account that claimed the challenge."""
    with transaction.atomic():
        challenge = _bot_owned(challenge_id, telegram_user_id)
        if challenge is None:
            return False
        challenge.status = AuthChallenge.Status.APPROVED
        challenge.save(update_fields=["status", "updated_at"])
        core.audit("identity.auth.telegram_approved", obj=challenge)
    return True


def telegram_cancel(challenge_id: str, telegram_user_id: int) -> bool:
    with transaction.atomic():
        challenge = _bot_owned(challenge_id, telegram_user_id)
        if challenge is None:
            return False
        challenge.status = AuthChallenge.Status.CANCELLED
        challenge.save(update_fields=["status", "updated_at"])
        core.audit("identity.auth.challenge_cancelled", obj=challenge)
    return True


def telegram_issue_code(challenge_id: str, telegram_user_id: int) -> str | None:
    """Telegram OTP alternative: a six-digit code shown in the bot, typed in the original browser."""
    with transaction.atomic():
        challenge = _bot_owned(challenge_id, telegram_user_id)
        if challenge is None:
            return None
        now = timezone.now()
        if (
            challenge.code_sent_at
            and (now - challenge.code_sent_at).total_seconds() < settings.AUTH_CODE_RESEND_SECONDS
        ):
            return ""  # resend cooldown
        code = crypto.numeric_code(6)
        challenge.code_hash = crypto.keyed_hash(code, "auth_code")
        challenge.code_sent_at = now
        challenge.attempts = 0
        challenge.save(update_fields=["code_hash", "code_sent_at", "attempts", "updated_at"])
    return code


# ---------------------------------------------------------------- e-mail


def start_email(request: Any, *, email: str, purpose: str, locale: str) -> AuthChallenge:
    """Always answers the same way whether or not an account exists (no enumeration)."""
    initiator = _require_link_context(request) if purpose == AuthChallenge.Purpose.LINK else None
    address = normalize_email(email)
    s_hash = subject_hash(AuthProvider.EMAIL, address)
    recent = (
        AuthChallenge.objects.filter(
            kind=AuthChallenge.Kind.EMAIL,
            subject_hash=s_hash,
            code_sent_at__gte=timezone.now() - timedelta(seconds=settings.AUTH_CODE_RESEND_SECONDS),
        )
        .exclude(status=AuthChallenge.Status.CONSUMED)
        .exists()
    )
    if recent:
        raise ProblemError("rate_limited", status_code=429)
    code = crypto.numeric_code(6)
    with transaction.atomic():
        # Older pending codes for this address stop working.
        AuthChallenge.objects.filter(
            kind=AuthChallenge.Kind.EMAIL, subject_hash=s_hash, status=AuthChallenge.Status.PENDING
        ).update(status=AuthChallenge.Status.EXPIRED)
        challenge = AuthChallenge.objects.create(
            kind=AuthChallenge.Kind.EMAIL,
            purpose=purpose,
            status=AuthChallenge.Status.PENDING,
            binding_hash=_binding_hash(request, create=True) or "",
            subject_hash=s_hash,
            subject_encrypted=crypto.encrypt(address),
            code_hash=crypto.keyed_hash(code, "auth_code"),
            code_sent_at=timezone.now(),
            expires_at=_expiry(),
            initiated_by=initiator,
            locale=locale,
            device_label=_device_label(request),
        )
        core.audit(
            "identity.auth.challenge_created", actor=initiator, obj=challenge, request=request, diff={"kind": "EMAIL"}
        )
    _email().send_login_code(address, code, locale)
    return challenge


# ---------------------------------------------------------------- exchange (both kinds)


def complete(request: Any, challenge_id: str, code: str | None) -> dict[str, Any]:
    """Atomically consumes the challenge in the browser that created it, then signs in, links or asks to register."""
    ok = False
    with transaction.atomic():
        challenge = _get_for_browser(request, challenge_id, lock=True)
        if _is_expired(challenge) or challenge.status in (
            AuthChallenge.Status.CONSUMED,
            AuthChallenge.Status.CANCELLED,
            AuthChallenge.Status.EXPIRED,
        ):
            raise _invalid()
        if challenge.kind == AuthChallenge.Kind.TELEGRAM and challenge.status == AuthChallenge.Status.APPROVED:
            ok = True
        elif (
            code
            and challenge.code_hash
            and challenge.status in (AuthChallenge.Status.PENDING, AuthChallenge.Status.CLAIMED)
            and challenge.attempts < settings.OTP_MAX_ATTEMPTS
        ):
            if secrets.compare_digest(challenge.code_hash, crypto.keyed_hash(code, "auth_code")):
                ok = True
            else:
                challenge.attempts += 1
                challenge.save(update_fields=["attempts", "updated_at"])
        if ok:
            challenge.status = AuthChallenge.Status.CONSUMED
            challenge.consumed_at = timezone.now()
            challenge.save(update_fields=["status", "consumed_at", "updated_at"])
    if not ok:
        # The failed attempt above is already committed, so the attempt limit cannot be bypassed.
        raise _invalid()
    provider = AuthProvider.TELEGRAM if challenge.kind == AuthChallenge.Kind.TELEGRAM else AuthProvider.EMAIL
    if challenge.purpose == AuthChallenge.Purpose.LINK:
        return _link(request, challenge, provider)
    return _login_or_register(request, challenge, provider)


def _login_or_register(request: Any, challenge: AuthChallenge, provider: str) -> dict[str, Any]:
    identity = (
        AuthIdentity.objects.select_related("user")
        .filter(provider=provider, subject_hash=challenge.subject_hash)
        .first()
    )
    if identity is None:
        request.session[SESSION_PENDING_REGISTRATION_KEY] = {
            "provider": provider,
            "subject_hash": challenge.subject_hash,
            "subject_encrypted": challenge.subject_encrypted,
            "locale": challenge.locale,
            "expires": int((timezone.now() + timedelta(seconds=PENDING_REGISTRATION_SECONDS)).timestamp()),
        }
        request.session.save()
        return {"result": "registration_required"}
    user = identity.user
    # Passwordless methods belong to parent accounts only; they never grant staff (or child) access.
    if user.kind != UserKind.PARENT or not user.is_active or user.deleted_at is not None:
        raise _invalid()
    _check_lock(user)
    if user.suspended_at is not None:
        raise ProblemError("account_suspended", status_code=403)
    _start_session(request, user)
    AuthIdentity.objects.filter(pk=identity.pk).update(last_used_at=timezone.now())
    core.audit("identity.login", actor=user, obj=user, request=request, diff={"method": provider})
    _notify(user, "login", provider=provider, device=challenge.device_label)
    return {"result": "signed_in"}


def _link(request: Any, challenge: AuthChallenge, provider: str) -> dict[str, Any]:
    user = _require_link_context(request)
    if challenge.initiated_by_id != user.pk:
        raise _invalid()
    try:
        with transaction.atomic():
            AuthIdentity.objects.create(
                user=user,
                provider=provider,
                subject_hash=challenge.subject_hash,
                subject_encrypted=challenge.subject_encrypted,
                verified_at=timezone.now(),
            )
    except IntegrityError:
        # Already linked to this or another account: one generic answer, no detail about the other account.
        raise ProblemError("link_failed", status_code=409) from None
    request.session[SESSION_AUTH_AT_KEY] = int(timezone.now().timestamp())
    core.audit("identity.auth.method_added", actor=user, obj=user, request=request, diff={"method": provider})
    _notify(user, "method_added", provider=provider)
    return {"result": "linked"}


def register_passwordless(request: Any, *, full_name: str, locale: str) -> User:
    pending = request.session.get(SESSION_PENDING_REGISTRATION_KEY)
    if not pending or not isinstance(pending.get("expires"), int) or pending["expires"] < timezone.now().timestamp():
        request.session.pop(SESSION_PENDING_REGISTRATION_KEY, None)
        raise _invalid()
    try:
        with transaction.atomic():
            user = User(kind=UserKind.PARENT, preferred_locale=locale)
            user.set_unusable_password()
            user.save()
            ParentProfile.objects.create(user=user, full_name=full_name)
            _assign_role(user, RoleCode.PARENT)
            AuthIdentity.objects.create(
                user=user,
                provider=pending["provider"],
                subject_hash=pending["subject_hash"],
                subject_encrypted=pending["subject_encrypted"],
                verified_at=timezone.now(),
            )
            core.audit(
                "identity.parent.registered",
                actor=user,
                obj=user,
                request=request,
                diff={"method": pending["provider"]},
            )
            core.publish("user.registered", {"user_id": user.pk, "kind": user.kind})
    except IntegrityError:
        raise _invalid() from None  # the same login method was registered meanwhile
    request.session.pop(SESSION_PENDING_REGISTRATION_KEY, None)
    _start_session(request, user)
    _notify(user, "login", provider=pending["provider"], device=_device_label(request))
    return user


# ---------------------------------------------------------------- login methods of the signed-in parent


def login_methods(user: User) -> list[dict[str, Any]]:
    result = []
    for identity in AuthIdentity.objects.filter(user=user).order_by("provider"):
        result.append(
            {
                "id": str(identity.public_id),
                "provider": identity.provider,
                "label": _mask(identity.provider, crypto.decrypt(identity.subject_encrypted)),
                "verified_at": identity.verified_at,
                "last_used_at": identity.last_used_at,
            }
        )
    return result


def _mask(provider: str, value: str) -> str:
    if provider == AuthProvider.EMAIL and "@" in value:
        name, domain = value.split("@", 1)
        return f"{name[:2]}***@{domain}"
    if provider == AuthProvider.PHONE:
        return value[:4] + "***" + value[-2:]
    return "Telegram"


def remove_method(request: Any, identity_id: str) -> None:
    user = _require_link_context(request)
    with transaction.atomic():
        identities = list(AuthIdentity.objects.select_for_update().filter(user=user))
        target = next((i for i in identities if str(i.public_id) == str(identity_id)), None)
        if target is None:
            raise ProblemError("not_found", status_code=404)
        if len(identities) <= 1:
            raise ProblemError("last_login_method", status_code=409)
        target.delete()
        core.audit(
            "identity.auth.method_removed", actor=user, obj=user, request=request, diff={"method": target.provider}
        )
    _notify(user, "method_removed", provider=target.provider)


# ---------------------------------------------------------------- security notices through the bot


def _notify(user: User, kind: str, **params: Any) -> None:
    from .tasks import send_security_notice

    transaction.on_commit(lambda: send_security_notice.delay(user.pk, kind, params))
