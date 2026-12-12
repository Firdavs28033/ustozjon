"""Invitation workflows (part of the identity service layer): second guardian (FR-005) and staff accounts (F-06).

Tokens are random, single use, short lived and stored only as keyed hashes. Links put the token in the URL
fragment (`#token=`) so it is not sent to servers or written to access logs.
"""

from datetime import timedelta
from typing import Any

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils import timezone

from ustozjon.core import services as core
from ustozjon.core.errors import ProblemError
from ustozjon.core.providers import load_provider

from . import crypto
from .models import (
    AuthIdentity,
    AuthProvider,
    GuardianInvite,
    ParentChildLink,
    ParentProfile,
    RoleCode,
    StaffInvite,
    StudentProfile,
    User,
    UserKind,
)
from .services import _assign_role, has_required_child_consent

# SUPER_ADMIN is deliberately not invitable: it is created only with server access
# (`create_staff_user`), so a hijacked admin session cannot mint further admins.
STAFF_INVITABLE_ROLES = frozenset(
    {
        RoleCode.HEAD_TEACHER,
        RoleCode.TEACHER,
        RoleCode.CONTENT_EDITOR,
        RoleCode.MODERATOR,
        RoleCode.SUPPORT,
    }
)


def _expires() -> Any:
    return timezone.now() + timedelta(hours=settings.INVITE_TTL_HOURS)


# ---------------------------------------------------------------- guardian invitations


def is_primary_parent(parent: ParentProfile, student: StudentProfile) -> bool:
    return ParentChildLink.objects.filter(
        parent=parent, student=student, is_primary=True, status=ParentChildLink.Status.ACTIVE
    ).exists()


def create_guardian_invite(
    request: Any, parent: ParentProfile, student: StudentProfile, *, email: str | None = None, phone: str | None = None
) -> GuardianInvite:
    """Invite a second guardian by e-mail (default) or by phone (only while the `auth_sms` flag is on)."""
    from ustozjon.platform.services import is_enabled

    from .passwordless import normalize_email, subject_hash

    if not is_primary_parent(parent, student):
        raise ProblemError("permission_denied", status_code=403)
    if bool(email) == bool(phone):
        raise ProblemError("validation_error")
    if phone and not is_enabled("auth_sms"):
        raise ProblemError("validation_error")  # SMS delivery is disabled; invite by e-mail instead
    if email:
        email = normalize_email(email)
        channel = GuardianInvite.Channel.EMAIL
        recipient_hash = subject_hash(AuthProvider.EMAIL, email)
        own = AuthIdentity.objects.filter(user=parent.user, provider=AuthProvider.EMAIL, subject_hash=recipient_hash)
        if own.exists() or (parent.user.email or "").lower() == email:
            raise ProblemError("validation_error")
    else:
        channel = GuardianInvite.Channel.PHONE
        recipient_hash = crypto.keyed_hash(str(phone), "phone")
        if parent.user.phone_e164 == phone:
            raise ProblemError("validation_error")
    active = ParentChildLink.objects.filter(student=student).exclude(status=ParentChildLink.Status.REVOKED).count()
    if active >= settings.MAX_GUARDIANS_PER_CHILD:
        raise ProblemError("guardian_limit_reached", status_code=409)
    token = crypto.url_token()
    with transaction.atomic():
        # Only one pending invitation per child at a time.
        GuardianInvite.objects.filter(student=student, status=GuardianInvite.Status.PENDING).update(
            status=GuardianInvite.Status.REVOKED
        )
        invite = GuardianInvite.objects.create(
            student=student,
            invited_by=parent,
            channel=channel,
            recipient_hash=recipient_hash,
            token_hash=crypto.keyed_hash(token, "guardian_invite"),
            expires_at=_expires(),
        )
        core.audit(
            "identity.guardian_invite.created",
            actor=parent.user,
            obj=invite,
            request=request,
            diff={"channel": channel},
        )
    link = f"{settings.FRONTEND_ORIGIN}/guardian-invite#token={token}"
    locale = parent.user.preferred_locale
    if email:
        load_provider(settings.EMAIL_OTP_PROVIDER).send_guardian_invite(email, link, locale)
    else:
        load_provider(settings.SMS_PROVIDER).send_guardian_invite(str(phone), link, locale)
    return invite


def _matches_invite(user: User, invite: GuardianInvite) -> bool:
    """The invitee must hold a *verified* sign-in method for the invited address (never an unverified field)."""
    if invite.channel == GuardianInvite.Channel.EMAIL:
        return AuthIdentity.objects.filter(
            user=user, provider=AuthProvider.EMAIL, subject_hash=invite.recipient_hash, verified_at__isnull=False
        ).exists()
    return user.phone_e164 is not None and crypto.keyed_hash(user.phone_e164, "phone") == invite.recipient_hash


def accept_guardian_invite(request: Any, parent: ParentProfile, token: str) -> ParentChildLink:
    """The invitee must be a parent with a verified method for the invited address and who has given consent.

    The resulting link stays PENDING_INVITE until the primary parent approves it.
    """
    with transaction.atomic():
        invite = (
            GuardianInvite.objects.select_for_update()
            .select_related("student__user", "invited_by__user")
            .filter(token_hash=crypto.keyed_hash(token, "guardian_invite"), status=GuardianInvite.Status.PENDING)
            .first()
        )
        if invite is None or invite.expires_at < timezone.now():
            raise ProblemError("invite_invalid")
        if not _matches_invite(parent.user, invite):
            raise ProblemError("invite_invalid")  # same error: do not confirm which address was invited
        if not has_required_child_consent(parent):
            raise ProblemError("consent_required", status_code=403)
        try:
            link = ParentChildLink.objects.create(
                parent=parent,
                student=invite.student,
                is_primary=False,
                status=ParentChildLink.Status.PENDING_INVITE,
                created_via=ParentChildLink.CreatedVia.GUARDIAN_INVITE,
            )
        except IntegrityError:
            raise ProblemError("invite_invalid") from None
        invite.status = GuardianInvite.Status.ACCEPTED
        invite.accepted_by = parent
        invite.accepted_at = timezone.now()
        invite.save(update_fields=["status", "accepted_by", "accepted_at", "updated_at"])
        core.audit("identity.guardian_invite.accepted", actor=parent.user, obj=invite, request=request)
        core.publish(
            "identity.guardian_invite_accepted",
            {
                "primary_parent_user_id": invite.invited_by.user_id,
                "student_user_id": invite.student.user_id,
                "link_public_id": str(link.public_id),
            },
        )
    return link


def approve_guardian_link(
    request: Any, parent: ParentProfile, student: StudentProfile, link_id: str
) -> ParentChildLink:
    if not is_primary_parent(parent, student):
        raise ProblemError("permission_denied", status_code=403)
    link = ParentChildLink.objects.filter(
        public_id=link_id, student=student, status=ParentChildLink.Status.PENDING_INVITE
    ).first()
    if link is None:
        raise ProblemError("not_found", status_code=404)
    link.status = ParentChildLink.Status.ACTIVE
    link.save(update_fields=["status", "updated_at"])
    core.audit("identity.guardian_link.approved", actor=parent.user, obj=link, request=request)
    core.publish(
        "identity.guardian_link_approved",
        {"guardian_user_id": link.parent.user_id, "student_user_id": student.user_id},
    )
    return link


def revoke_guardian_link(request: Any, parent: ParentProfile, student: StudentProfile, link_id: str) -> None:
    if not is_primary_parent(parent, student):
        raise ProblemError("permission_denied", status_code=403)
    link = (
        ParentChildLink.objects.filter(public_id=link_id, student=student, is_primary=False)
        .exclude(status=ParentChildLink.Status.REVOKED)
        .first()
    )
    if link is None:
        raise ProblemError("not_found", status_code=404)
    link.status = ParentChildLink.Status.REVOKED
    link.save(update_fields=["status", "updated_at"])
    core.audit("identity.guardian_link.revoked", actor=parent.user, obj=link, request=request)


# ---------------------------------------------------------------- staff invitations


def create_staff_invite(request: Any, inviter: User, email: str, role: str) -> StaffInvite:
    if role not in STAFF_INVITABLE_ROLES:
        raise ProblemError("validation_error")
    if User.objects.filter(email__iexact=email).exists():
        raise ProblemError("account_exists", status_code=409)
    token = crypto.url_token()
    with transaction.atomic():
        StaffInvite.objects.filter(email__iexact=email, status=StaffInvite.Status.PENDING).update(
            status=StaffInvite.Status.REVOKED
        )
        invite = StaffInvite.objects.create(
            email=email.lower(),
            role=role,
            token_hash=crypto.keyed_hash(token, "staff_invite"),
            expires_at=_expires(),
            invited_by=inviter,
        )
        core.audit("identity.staff_invite.created", actor=inviter, obj=invite, request=request, diff={"role": role})
    send_mail(
        subject="Ustozjon Studio invitation",
        message=(
            "You have been invited to Ustozjon Studio.\n"
            f"Open this link within {settings.INVITE_TTL_HOURS} hours to set your password:\n"
            f"{settings.STUDIO_ORIGIN}/accept-invite#token={token}\n"
            "Two-factor authentication (TOTP) is required at first sign-in.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[invite.email],
    )
    return invite


def revoke_staff_invite(request: Any, actor: User, invite: StaffInvite) -> None:
    if invite.status == StaffInvite.Status.PENDING:
        invite.status = StaffInvite.Status.REVOKED
        invite.save(update_fields=["status", "updated_at"])
        core.audit("identity.staff_invite.revoked", actor=actor, obj=invite, request=request)


def accept_staff_invite(request: Any, token: str, password: str) -> User:
    with transaction.atomic():
        invite = (
            StaffInvite.objects.select_for_update()
            .filter(token_hash=crypto.keyed_hash(token, "staff_invite"), status=StaffInvite.Status.PENDING)
            .first()
        )
        if invite is None or invite.expires_at < timezone.now():
            raise ProblemError("invite_invalid")
        user = User(kind=UserKind.STAFF, email=invite.email)
        try:
            validate_password(password, user)
        except Exception:  # noqa: BLE001 - map any validator failure to one stable code
            raise ProblemError("weak_password") from None
        user.set_password(password)
        try:
            user.save()
        except IntegrityError:
            raise ProblemError("invite_invalid") from None
        _assign_role(user, invite.role)
        invite.status = StaffInvite.Status.ACCEPTED
        invite.accepted_user = user
        invite.accepted_at = timezone.now()
        invite.save(update_fields=["status", "accepted_user", "accepted_at", "updated_at"])
        core.audit("identity.staff_invite.accepted", actor=user, obj=invite, request=request)
    return user
