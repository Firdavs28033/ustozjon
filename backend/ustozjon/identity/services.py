"""Identity commands. All business rules are validated here (server-side), not in the frontend."""

import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import pyotp
from django.conf import settings
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.contrib.auth.hashers import make_password
from django.db import IntegrityError, transaction
from django.utils import timezone

from ustozjon.core import services as core
from ustozjon.core.errors import ProblemError
from ustozjon.core.hashing import salted_hash
from ustozjon.core.providers import load_provider
from ustozjon.geo import selectors as geo_selectors

from . import crypto
from .models import (
    AuthIdentity,
    AuthProvider,
    ConsentDocument,
    ConsentRecord,
    MfaDevice,
    OtpChallenge,
    ParentChildLink,
    ParentProfile,
    Role,
    RoleCode,
    StudentLoginHandoff,
    StudentProfile,
    User,
    UserKind,
    UserRole,
    UserSession,
)

logger = logging.getLogger(__name__)

SESSION_MFA_KEY = "uz_mfa_verified_at"
SESSION_AUTH_AT_KEY = "uz_authenticated_at"  # when this session last proved a login method (recent-auth checks)
SESSION_LAST_ACTIVITY_KEY = "uz_last_activity"
HANDOFF_TTL = timedelta(minutes=2)
MIN_CHILD_AGE, MAX_CHILD_AGE = 6, 18


# ---------------------------------------------------------------- helpers


def _assign_role(user: User, code: str) -> None:
    role = Role.objects.get(code=code)
    UserRole.objects.get_or_create(user=user, role=role, scope_type=UserRole.ScopeType.GLOBAL, scope_id=None)


def _start_session(request: Any, user: User) -> None:
    """Log in (Django rotates the session key, preventing fixation) and record a revocable session row."""
    django_login(request, user, backend="ustozjon.identity.backends.UstozjonBackend")
    request.session.pop(SESSION_MFA_KEY, None)
    request.session[SESSION_LAST_ACTIVITY_KEY] = timezone.now().timestamp()
    request.session[SESSION_AUTH_AT_KEY] = int(timezone.now().timestamp())
    request.session.save()
    UserSession.objects.create(
        user=user,
        session_key_hash=crypto.keyed_hash(request.session.session_key, "session"),
        device_label=request.headers.get("User-Agent", "")[:100],
        last_seen_at=timezone.now(),
    )
    User.objects.filter(pk=user.pk).update(last_login=timezone.now(), failed_login_count=0, locked_until=None)


def logout(request: Any) -> None:
    key = request.session.session_key
    if key:
        UserSession.objects.filter(session_key_hash=crypto.keyed_hash(key, "session"), revoked_at=None).update(
            revoked_at=timezone.now()
        )
    django_logout(request)


# ---------------------------------------------------------------- OTP (OD-04: phone + OTP, mock sink in dev)


def request_otp(phone: str, purpose: str, locale: str) -> None:
    """Always succeeds from the caller's view (no enumeration). Throttling happens in the API layer."""
    code = crypto.numeric_code(6)
    OtpChallenge.objects.filter(phone_hash=crypto.keyed_hash(phone, "phone"), purpose=purpose, consumed_at=None).update(
        consumed_at=timezone.now()
    )
    OtpChallenge.objects.create(
        phone_hash=crypto.keyed_hash(phone, "phone"),
        purpose=purpose,
        code_hash=crypto.keyed_hash(code, "otp"),
        expires_at=timezone.now() + timedelta(seconds=settings.OTP_TTL_SECONDS),
    )
    load_provider(settings.SMS_PROVIDER).send_otp(phone, code, locale)


def _consume_otp(phone: str, purpose: str, code: str) -> None:
    """Failed attempts are committed before the error is raised, so the attempt limit cannot be bypassed."""
    valid = False
    with transaction.atomic():
        challenge = (
            OtpChallenge.objects.select_for_update()
            .filter(phone_hash=crypto.keyed_hash(phone, "phone"), purpose=purpose, consumed_at=None)
            .order_by("-id")
            .first()
        )
        if (
            challenge is not None
            and challenge.expires_at >= timezone.now()
            and challenge.attempts < settings.OTP_MAX_ATTEMPTS
        ):
            if challenge.code_hash == crypto.keyed_hash(code, "otp"):
                challenge.consumed_at = timezone.now()
                challenge.save(update_fields=["consumed_at", "updated_at"])
                valid = True
            else:
                challenge.attempts += 1
                challenge.save(update_fields=["attempts", "updated_at"])
    if not valid:
        raise ProblemError("otp_invalid")


# ---------------------------------------------------------------- parents


def register_parent(
    request: Any, *, phone: str, otp_code: str, password: str, full_name: str, locale: str, email: str | None
) -> User:
    _consume_otp(phone, OtpChallenge.Purpose.REGISTER, otp_code)
    try:
        with transaction.atomic():
            user = User(kind=UserKind.PARENT, phone_e164=phone, email=email or None, preferred_locale=locale)
            user.set_password(password)
            user.save()
            ParentProfile.objects.create(user=user, full_name=full_name, verified_phone_at=timezone.now())
            # The phone was just proven by OTP: record it as a sign-in method (ADR-0012 identity model).
            AuthIdentity.objects.create(
                user=user,
                provider=AuthProvider.PHONE,
                subject_hash=crypto.keyed_hash(phone, "auth:PHONE"),
                subject_encrypted=crypto.encrypt(phone),
                verified_at=timezone.now(),
            )
            _assign_role(user, RoleCode.PARENT)
            core.audit("identity.parent.registered", actor=user, obj=user, request=request)
            core.publish("user.registered", {"user_id": user.pk, "kind": user.kind})
    except IntegrityError:
        # Phone ownership was just proven by OTP, so revealing "already registered" leaks nothing new.
        raise ProblemError("account_exists", status_code=409) from None
    _start_session(request, user)
    return user


def login_with_password(request: Any, *, identifier: str, password: str) -> User:
    """Parents log in by phone, staff by e-mail. Generic error for every failure."""
    if identifier.startswith("+"):
        user = User.objects.filter(phone_e164=identifier, kind=UserKind.PARENT).first()
    else:
        user = User.objects.filter(email__iexact=identifier, kind=UserKind.STAFF).first()
    if user is None:
        make_password(password)  # equalize timing for unknown accounts
        raise ProblemError("invalid_credentials", status_code=401)
    _check_lock(user)
    if not user.is_active or not user.check_password(password):
        _register_failure(user, request)
        raise ProblemError("invalid_credentials", status_code=401)
    _start_session(request, user)
    core.audit("identity.login", actor=user, obj=user, request=request)
    return user


# ---------------------------------------------------------------- students (OD-05: username + 6-digit PIN)


def _check_lock(user: User) -> None:
    if user.locked_until and user.locked_until > timezone.now():
        raise ProblemError("account_locked", status_code=429)


def _register_failure(user: User, request: Any) -> None:
    user.failed_login_count += 1
    fields = ["failed_login_count"]
    if user.failed_login_count >= settings.STUDENT_PIN_MAX_FAILURES:
        user.locked_until = timezone.now() + timedelta(seconds=settings.STUDENT_PIN_LOCKOUT_SECONDS)
        user.failed_login_count = 0
        fields.append("locked_until")
        core.audit("identity.account.locked", actor=None, obj=user, request=request)
        # Parent notification is delivered by the notifications module (later phase) from this event.
        core.publish("identity.account_locked", {"user_id": user.pk, "kind": user.kind})
    user.save(update_fields=fields)


def login_student(request: Any, *, username: str, pin: str) -> User:
    user = User.objects.filter(username=username.lower(), kind=UserKind.STUDENT).first()
    if user is None:
        make_password(pin)
        raise ProblemError("invalid_credentials", status_code=401)
    _check_lock(user)
    if not user.is_active or not user.check_password(pin):
        _register_failure(user, request)
        raise ProblemError("invalid_credentials", status_code=401)
    if user.suspended_at is not None:
        raise ProblemError("account_suspended", status_code=403)  # only revealed after a correct PIN
    _start_session(request, user)
    core.audit("identity.student.login", actor=user, obj=user, request=request)
    return user


def create_handoff(parent: ParentProfile, student: StudentProfile) -> str:
    token = crypto.url_token()
    StudentLoginHandoff.objects.create(
        student=student,
        created_by=parent,
        token_hash=crypto.keyed_hash(token, "handoff"),
        expires_at=timezone.now() + HANDOFF_TTL,
    )
    return token


def login_with_handoff(request: Any, *, token: str) -> User:
    with transaction.atomic():
        handoff = (
            StudentLoginHandoff.objects.select_for_update()
            .select_related("student__user")
            .filter(token_hash=crypto.keyed_hash(token, "handoff"), used_at=None)
            .first()
        )
        user_ = handoff.student.user if handoff else None
        if (
            handoff is None
            or handoff.expires_at < timezone.now()
            or not user_
            or not user_.is_active
            or user_.suspended_at
        ):
            raise ProblemError("invalid_credentials", status_code=401)
        handoff.used_at = timezone.now()
        handoff.save(update_fields=["used_at", "updated_at"])
    user = handoff.student.user
    _start_session(request, user)
    core.audit("identity.student.handoff_login", actor=user, obj=user, request=request)
    return user


# ---------------------------------------------------------------- consent


def current_consent_documents(locale: str) -> list[ConsentDocument]:
    latest: dict[str, ConsentDocument] = {}
    for doc in ConsentDocument.objects.filter(locale=locale, effective_at__lte=timezone.now()).order_by(
        "code", "version"
    ):
        latest[doc.code] = doc
    return list(latest.values())


def grant_consent(request: Any, parent: ParentProfile, document: ConsentDocument) -> ConsentRecord:
    record = ConsentRecord.objects.create(
        parent=parent,
        document=document,
        granted_at=timezone.now(),
        ip_hash=salted_hash(request.META.get("REMOTE_ADDR", "")),
        user_agent_hash=salted_hash(request.headers.get("User-Agent", "")),
    )
    core.audit("identity.consent.granted", actor=parent.user, obj=record, request=request)
    return record


def withdraw_consent(request: Any, record: ConsentRecord) -> ConsentRecord:
    """Withdraws every active grant of the same document code (a parent may have accepted it in both locales)."""
    if record.withdrawn_at is not None:
        return record
    now = timezone.now()
    with transaction.atomic():
        same = ConsentRecord.objects.filter(
            parent=record.parent, document__code=record.document.code, withdrawn_at=None
        ).select_related("document")
        for rec in same:
            rec.withdrawn_at = now
            rec.save(update_fields=["withdrawn_at", "updated_at"])
            core.audit("identity.consent.withdrawn", actor=record.parent.user, obj=rec, request=request)
        core.publish("consent.withdrawn", {"consent_id": record.pk, "parent_id": record.parent_id})
        if record.document.required_for_child_profile:
            from .privacy import on_required_consent_withdrawn  # local import: privacy builds on this module

            on_required_consent_withdrawn(request, record.parent)
    record.refresh_from_db()
    return record


def has_required_child_consent(parent: ParentProfile) -> bool:
    required_codes = set(ConsentDocument.objects.filter(required_for_child_profile=True).values_list("code", flat=True))
    if not required_codes:
        return False
    granted = set(
        ConsentRecord.objects.filter(
            parent=parent, withdrawn_at=None, document__required_for_child_profile=True
        ).values_list("document__code", flat=True)
    )
    return required_codes <= granted


# ---------------------------------------------------------------- children


@dataclass
class ChildInput:
    display_name: str
    username: str
    pin: str
    birth_year: int
    grade: int
    district_code: str | None = None
    first_name: str = ""
    preferred_locale: str = "uz"


def validate_birth_year(birth_year: int) -> bool:
    age = timezone.now().year - birth_year
    return MIN_CHILD_AGE <= age <= MAX_CHILD_AGE


def create_child(request: Any, parent: ParentProfile, data: ChildInput) -> StudentProfile:
    if not has_required_child_consent(parent):
        raise ProblemError("consent_required", status_code=403)
    district = geo_selectors.district_by_code(data.district_code) if data.district_code else None
    try:
        with transaction.atomic():
            user = User(kind=UserKind.STUDENT, username=data.username.lower(), preferred_locale=data.preferred_locale)
            user.set_password(data.pin)
            user.save()
            profile = StudentProfile.objects.create(
                user=user,
                display_name=data.display_name,
                first_name=data.first_name,
                birth_year=data.birth_year,
                grade=data.grade,
                district=district,
            )
            ParentChildLink.objects.create(
                parent=parent,
                student=profile,
                is_primary=True,
                created_via=ParentChildLink.CreatedVia.CREATED_CHILD,
            )
            _assign_role(user, RoleCode.STUDENT)
            core.audit("identity.child.created", actor=parent.user, obj=user, request=request)
            core.publish("user.registered", {"user_id": user.pk, "kind": user.kind})
    except IntegrityError:
        raise ProblemError("username_or_display_name_taken", status_code=409) from None
    return profile


def update_child(
    request: Any, parent: ParentProfile, profile: StudentProfile, changes: dict[str, Any]
) -> StudentProfile:
    changed = []
    for field in ("display_name", "first_name", "grade", "ranking_visibility"):
        if field in changes:
            setattr(profile, field, changes[field])
            changed.append(field)
            if field == "display_name":
                profile.display_name_status = StudentProfile.ModerationStatus.PENDING
                changed.append("display_name_status")
    try:
        with transaction.atomic():
            if changed:
                profile.save(update_fields=[*changed, "updated_at"])
            if changes.get("pin"):
                profile.user.set_password(changes["pin"])
                profile.user.locked_until = None
                profile.user.failed_login_count = 0
                profile.user.save(update_fields=["password", "locked_until", "failed_login_count"])
                # Revoke the child's existing sessions after a PIN change.
                revoke_all_sessions(profile.user)
            core.audit(
                "identity.child.updated",
                actor=parent.user,
                obj=profile.user,
                request=request,
                diff={"fields": sorted(set(changed) | ({"pin"} if changes.get("pin") else set()))},
            )
    except IntegrityError:
        raise ProblemError("username_or_display_name_taken", status_code=409) from None
    return profile


# ---------------------------------------------------------------- sessions


def revoke_session(user: User, session: UserSession) -> None:
    """Revocation is enforced by SessionTrackingMiddleware on the session's next request."""
    if session.revoked_at is None:
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at", "updated_at"])
        core.audit("identity.session.revoked", actor=user, obj=session)


def revoke_all_sessions(user: User) -> None:
    for session in UserSession.objects.filter(user=user, revoked_at=None):
        revoke_session(user, session)


# ---------------------------------------------------------------- staff MFA (TOTP)


def create_staff_user(*, email: str, password: str, role: str) -> User:
    if role not in {r.value for r in RoleCode} or role in {RoleCode.PARENT, RoleCode.STUDENT}:
        raise ValueError("Not a staff role")
    with transaction.atomic():
        user = User(kind=UserKind.STAFF, email=email)
        user.set_password(password)
        user.save()
        _assign_role(user, role)
        core.audit("identity.staff.created", obj=user, diff={"role": role})
    return user


def begin_totp_setup(user: User) -> str:
    """Returns the provisioning URI once. Refused if a confirmed device already exists."""
    if user.mfa_devices.filter(confirmed_at__isnull=False).exists():
        raise ProblemError("permission_denied", status_code=403)
    user.mfa_devices.filter(confirmed_at=None).delete()
    secret = pyotp.random_base32()
    MfaDevice.objects.create(user=user, secret_encrypted=crypto.encrypt(secret))
    return pyotp.TOTP(secret).provisioning_uri(name=str(user.public_id), issuer_name="Ustozjon Studio")


def verify_totp(request: Any, user: User, code: str) -> None:
    device = user.mfa_devices.order_by("-confirmed_at", "-id").first()
    if device is None:
        raise ProblemError("otp_invalid")
    totp = pyotp.TOTP(crypto.decrypt(device.secret_encrypted))
    now = timezone.now()
    step = int(now.timestamp()) // totp.interval
    if not code.isdigit() or not totp.verify(code, for_time=now, valid_window=1):
        _register_failure(user, request)
        raise ProblemError("otp_invalid")
    if device.last_used_step is not None and step <= device.last_used_step:
        raise ProblemError("otp_invalid")  # replay protection
    device.last_used_step = step
    fields = ["last_used_step", "updated_at"]
    if device.confirmed_at is None:
        device.confirmed_at = now
        fields.append("confirmed_at")
    device.save(update_fields=fields)
    old_key = request.session.session_key
    request.session.cycle_key()  # new session key after privilege elevation
    request.session[SESSION_MFA_KEY] = now.timestamp()
    request.session.save()
    UserSession.objects.filter(session_key_hash=crypto.keyed_hash(old_key or "", "session")).update(
        session_key_hash=crypto.keyed_hash(request.session.session_key, "session"), last_seen_at=now
    )
    core.audit("identity.mfa.verified", actor=user, obj=user, request=request)


def has_recent_authentication(request: Any) -> bool:
    at = request.session.get(SESSION_AUTH_AT_KEY)  # server-side session value, stored as int seconds
    return isinstance(at, int) and timezone.now().timestamp() - at <= settings.AUTH_RECENT_SECONDS


def session_has_mfa(request: Any) -> bool:
    return request.session.get(SESSION_MFA_KEY) is not None
