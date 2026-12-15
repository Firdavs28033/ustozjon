"""Data export and deletion workflows (part of the identity service layer; FR-009, FR-222, CHILD_SAFETY §3, §6).

- Export: built by a Celery task, stored for DATA_EXPORT_TTL_DAYS, downloadable only by the requesting parent.
- Deletion: the subject is suspended immediately (sessions revoked), erased after DELETION_GRACE_DAYS unless the
  parent cancels. Erasure walks every `pii_fields` declaration and anonymizes the rows; consent and audit records are
  kept without personal data, as evidence.
- Withdrawing a required consent suspends the parent's children and schedules their deletion (CHILD_SAFETY §3).
"""

import uuid
from datetime import timedelta
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from ustozjon.core import services as core
from ustozjon.core.errors import ProblemError

from . import export_crypto
from .models import (
    AuthChallenge,
    AuthIdentity,
    ConsentRecord,
    DataRequest,
    GuardianInvite,
    MfaDevice,
    ParentChildLink,
    ParentProfile,
    StudentLoginHandoff,
    StudentProfile,
    User,
    UserSession,
)
from .passwordless import login_methods
from .services import revoke_all_sessions

OPEN_STATUSES = (DataRequest.Status.PENDING, DataRequest.Status.SCHEDULED)


# ---------------------------------------------------------------- helpers


def _children_only_this_parent_guards(parent: ParentProfile) -> list[StudentProfile]:
    """Children whose only active guardian is this parent (deleted together with the parent account)."""
    result = []
    for link in ParentChildLink.objects.filter(parent=parent, status=ParentChildLink.Status.ACTIVE).select_related(
        "student__user"
    ):
        others = (
            ParentChildLink.objects.filter(student=link.student, status=ParentChildLink.Status.ACTIVE)
            .exclude(parent=parent)
            .exists()
        )
        if not others:
            result.append(link.student)
    return result


def _suspend(user: User) -> None:
    if user.suspended_at is None:
        user.suspended_at = timezone.now()
        user.save(update_fields=["suspended_at"])
    revoke_all_sessions(user)


def _unsuspend(user: User) -> None:
    if user.suspended_at is not None and user.deleted_at is None:
        user.suspended_at = None
        user.save(update_fields=["suspended_at"])


# ---------------------------------------------------------------- export


def request_export(request: Any, parent: ParentProfile, student: StudentProfile | None) -> DataRequest:
    data_request = DataRequest.objects.create(
        requested_by=parent,
        kind=DataRequest.Kind.EXPORT,
        subject=DataRequest.Subject.CHILD if student else DataRequest.Subject.ACCOUNT,
        student=student,
    )
    core.audit("identity.data_export.requested", actor=parent.user, obj=data_request, request=request)
    transaction.on_commit(lambda: _enqueue(data_request.pk))
    return data_request


def _enqueue(data_request_id: int) -> None:
    from .tasks import build_export

    build_export.delay(data_request_id)


def _student_export(profile: StudentProfile) -> dict[str, Any]:
    user = profile.user
    return {
        "id": str(user.public_id),
        "username": user.username,
        "display_name": profile.display_name,
        "first_name": profile.first_name,
        "birth_year": profile.birth_year,
        "grade": profile.grade,
        "district_code": profile.district.code if profile.district else None,
        "ranking_visibility": profile.ranking_visibility,
        "preferred_locale": user.preferred_locale,
        "created_at": user.created_at.isoformat(),
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "sessions": _sessions(user),
    }


def _sessions(user: User) -> list[dict[str, Any]]:
    return [
        {
            "device": s.device_label,
            "created_at": s.created_at.isoformat(),
            "revoked_at": s.revoked_at and s.revoked_at.isoformat(),
        }
        for s in UserSession.objects.filter(user=user).order_by("id")[:200]
    ]


def build_export_payload(data_request: DataRequest) -> dict[str, Any]:
    parent = data_request.requested_by
    payload: dict[str, Any] = {
        "format": "ustozjon.data-export.v1",
        "generated_at": timezone.now().isoformat(),
        "request_id": str(data_request.public_id),
    }
    if data_request.subject == DataRequest.Subject.CHILD and data_request.student is not None:
        payload["child"] = _student_export(data_request.student)
        return payload
    user = parent.user
    payload["parent"] = {
        "id": str(user.public_id),
        "full_name": parent.full_name,
        "phone": user.phone_e164,
        "email": user.email,
        "preferred_locale": user.preferred_locale,
        "created_at": user.created_at.isoformat(),
        "sessions": _sessions(user),
        # Masked like in the cabinet (data minimisation): the export carries no full e-mail address or Telegram id
        # beyond what the profile itself already holds. The export itself is encrypted at rest (F-05).
        "login_methods": [
            {
                "provider": m["provider"],
                "label": m["label"],
                "verified_at": m["verified_at"] and m["verified_at"].isoformat(),
                "last_used_at": m["last_used_at"] and m["last_used_at"].isoformat(),
            }
            for m in login_methods(user)
        ],
        "consents": [
            {
                "code": c.document.code,
                "version": c.document.version,
                "locale": c.document.locale,
                "granted_at": c.granted_at.isoformat(),
                "withdrawn_at": c.withdrawn_at and c.withdrawn_at.isoformat(),
            }
            for c in ConsentRecord.objects.filter(parent=parent).select_related("document").order_by("id")
        ],
    }
    payload["children"] = [
        _student_export(link.student)
        for link in ParentChildLink.objects.filter(parent=parent, status=ParentChildLink.Status.ACTIVE)
        .select_related("student__user", "student__district")
        .order_by("id")
    ]
    return payload


def _export_aad(data_request: DataRequest) -> bytes:
    return export_crypto.associated_data(data_request.public_id, data_request.requested_by.user.public_id)


def read_export(data_request: DataRequest) -> dict[str, Any]:
    """Decrypt a READY, unexpired export for its requester. Raises ProblemError when it is gone or unreadable.

    Authorization (requester only) is the caller's job; the associated data additionally binds the ciphertext to
    this request and this parent, so a copied or swapped ciphertext never decrypts.
    """
    if (
        data_request.kind != DataRequest.Kind.EXPORT
        or data_request.status != DataRequest.Status.READY
        or data_request.export_ciphertext is None
        or (data_request.expires_at is not None and data_request.expires_at <= timezone.now())
    ):
        raise ProblemError("export_unavailable", status_code=410)
    try:
        return export_crypto.decrypt_payload(
            data_request.export_key_id, data_request.export_ciphertext, aad=_export_aad(data_request)
        )
    except export_crypto.ExportCryptoError as exc:
        core.audit("identity.data_export.unreadable", obj=data_request, diff={"reason": type(exc).__name__})
        raise ProblemError("export_unavailable", status_code=410) from None


def _clear_export_fields() -> dict[str, Any]:
    return {"export_ciphertext": None, "export_key_id": ""}


def complete_export(data_request_id: int) -> None:
    with transaction.atomic():
        data_request = (
            DataRequest.objects.select_for_update(of=("self",))
            .select_related("requested_by__user", "student__user")
            .filter(pk=data_request_id, kind=DataRequest.Kind.EXPORT, status=DataRequest.Status.PENDING)
            .first()
        )
        if data_request is None:
            return  # already processed (idempotent)
        data_request.export_key_id, data_request.export_ciphertext = export_crypto.encrypt_payload(
            build_export_payload(data_request), aad=_export_aad(data_request)
        )
        data_request.status = DataRequest.Status.READY
        data_request.completed_at = timezone.now()
        data_request.expires_at = timezone.now() + timedelta(days=settings.DATA_EXPORT_TTL_DAYS)
        data_request.save(
            update_fields=[
                "export_ciphertext",
                "export_key_id",
                "status",
                "completed_at",
                "expires_at",
                "updated_at",
            ]
        )
        core.publish(
            "identity.data_export_ready",
            {"parent_user_id": data_request.requested_by.user_id, "request_public_id": str(data_request.public_id)},
        )


# ---------------------------------------------------------------- deletion


def request_deletion(request: Any, parent: ParentProfile, student: StudentProfile | None) -> DataRequest:
    subject = DataRequest.Subject.CHILD if student else DataRequest.Subject.ACCOUNT
    existing = DataRequest.objects.filter(
        requested_by=parent, kind=DataRequest.Kind.DELETE, subject=subject, student=student, status__in=OPEN_STATUSES
    ).first()
    if existing is not None:
        return existing
    scheduled_for = timezone.now() + timedelta(days=settings.DELETION_GRACE_DAYS)
    with transaction.atomic():
        data_request = DataRequest.objects.create(
            requested_by=parent,
            kind=DataRequest.Kind.DELETE,
            subject=subject,
            student=student,
            status=DataRequest.Status.SCHEDULED,
            scheduled_for=scheduled_for,
        )
        if student is not None:
            _suspend(student.user)
        else:
            for child in _children_only_this_parent_guards(parent):
                _suspend(child.user)
            # The parent keeps access during the grace period to export data or cancel.
        core.audit("identity.deletion.scheduled", actor=parent.user, obj=data_request, request=request)
        core.publish(
            "identity.deletion_scheduled",
            {
                "parent_user_id": parent.user_id,
                "request_public_id": str(data_request.public_id),
                "scheduled_for": scheduled_for.isoformat(),
                "student_user_id": student.user_id if student else None,
            },
        )
    return data_request


def cancel_deletion(request: Any, parent: ParentProfile, data_request: DataRequest) -> DataRequest:
    if data_request.kind != DataRequest.Kind.DELETE or data_request.status != DataRequest.Status.SCHEDULED:
        raise ProblemError("validation_error")
    from .services import has_required_child_consent

    if not has_required_child_consent(parent):
        raise ProblemError("consent_required", status_code=403)  # children stay suspended without consent
    with transaction.atomic():
        data_request.status = DataRequest.Status.CANCELLED
        data_request.save(update_fields=["status", "updated_at"])
        targets = (
            [data_request.student] if data_request.student is not None else _children_only_this_parent_guards(parent)
        )
        for child in targets:
            _unsuspend(child.user)
        core.audit("identity.deletion.cancelled", actor=parent.user, obj=data_request, request=request)
        core.publish(
            "identity.deletion_cancelled",
            {"parent_user_id": parent.user_id, "request_public_id": str(data_request.public_id)},
        )
    return data_request


def _wipe_ready_exports(qs: Any) -> None:
    qs.filter(kind=DataRequest.Kind.EXPORT, status=DataRequest.Status.READY).update(
        status=DataRequest.Status.EXPIRED, **_clear_export_fields()
    )


def _erase_user(user: User) -> None:
    """Anonymize a user and its profiles by walking pii_fields; remove credentials and sessions."""
    tag = uuid.uuid4().hex[:12]
    for field in User.pii_fields:
        setattr(user, field, None)
    user.username = f"deleted-{tag}" if user.username else None
    user.set_unusable_password()
    user.is_active = False
    user.deleted_at = timezone.now()
    user.suspended_at = user.suspended_at or user.deleted_at
    user.save()
    UserSession.objects.filter(user=user).delete()
    MfaDevice.objects.filter(user=user).delete()
    AuthIdentity.objects.filter(user=user).delete()  # frees the e-mail / Telegram account for a fresh sign-up
    AuthChallenge.objects.filter(initiated_by=user).delete()
    if hasattr(user, "student_profile"):
        profile = user.student_profile
        # Ready exports that contain this child (its own export or any guardian's account export) are wiped before
        # the links are revoked, so no readable copy outlives the erasure.
        guardian_ids = ParentChildLink.objects.filter(student=profile).values_list("parent_id", flat=True)
        _wipe_ready_exports(
            DataRequest.objects.filter(student=profile)
            | DataRequest.objects.filter(requested_by_id__in=list(guardian_ids), subject=DataRequest.Subject.ACCOUNT)
        )
        for field in StudentProfile.pii_fields:
            setattr(profile, field, "")
        profile.display_name = f"deleted-{tag}"
        profile.avatar_config_json = {}
        profile.district = None
        profile.ranking_visibility = StudentProfile.RankingVisibility.HIDDEN
        profile.save()
        StudentLoginHandoff.objects.filter(student=profile).delete()
        GuardianInvite.objects.filter(student=profile, status=GuardianInvite.Status.PENDING).update(
            status=GuardianInvite.Status.REVOKED
        )
        ParentChildLink.objects.filter(student=profile).update(status=ParentChildLink.Status.REVOKED)
    if hasattr(user, "parent_profile"):
        profile_p = user.parent_profile
        _wipe_ready_exports(DataRequest.objects.filter(requested_by=profile_p))
        for field in ParentProfile.pii_fields:
            setattr(profile_p, field, "")
        profile_p.save()
        ParentChildLink.objects.filter(parent=profile_p).update(status=ParentChildLink.Status.REVOKED)
    core.audit("identity.user.erased", object_type="identity.user", object_id=str(user.public_id))


def execute_deletion(data_request_id: int) -> bool:
    """Erase the subject of a due deletion request. Idempotent; returns True when it erased something."""
    with transaction.atomic():
        data_request = (
            DataRequest.objects.select_for_update(of=("self",))
            .select_related("requested_by__user", "student__user")
            .filter(pk=data_request_id, kind=DataRequest.Kind.DELETE, status=DataRequest.Status.SCHEDULED)
            .first()
        )
        if data_request is None or (data_request.scheduled_for and data_request.scheduled_for > timezone.now()):
            return False
        parent = data_request.requested_by
        if data_request.student is not None:
            _erase_user(data_request.student.user)
        else:
            for child in _children_only_this_parent_guards(parent):
                _erase_user(child.user)
            _erase_user(parent.user)
        data_request.status = DataRequest.Status.COMPLETED
        data_request.completed_at = timezone.now()
        data_request.export_ciphertext = None
        data_request.export_key_id = ""
        data_request.save(update_fields=["status", "completed_at", "export_ciphertext", "export_key_id", "updated_at"])
    return True


def process_due() -> dict[str, int]:
    """Periodic job: run due deletions and expire old exports."""
    now = timezone.now()
    due = list(
        DataRequest.objects.filter(
            kind=DataRequest.Kind.DELETE, status=DataRequest.Status.SCHEDULED, scheduled_for__lte=now
        ).values_list("pk", flat=True)
    )
    erased = sum(1 for pk in due if execute_deletion(pk))
    expired = DataRequest.objects.filter(
        kind=DataRequest.Kind.EXPORT, status=DataRequest.Status.READY, expires_at__lte=now
    ).update(status=DataRequest.Status.EXPIRED, **_clear_export_fields())
    return {"erased": erased, "exports_expired": expired}


# ---------------------------------------------------------------- consent withdrawal (CHILD_SAFETY §3)


def on_required_consent_withdrawn(request: Any, parent: ParentProfile) -> int:
    """Children this parent alone guards are suspended and scheduled for deletion; for children with another
    active guardian only this parent's link is revoked. Returns the number of suspended children."""
    suspended = 0
    links = ParentChildLink.objects.filter(parent=parent, status=ParentChildLink.Status.ACTIVE).select_related(
        "student__user"
    )
    for link in list(links):
        others = (
            ParentChildLink.objects.filter(student=link.student, status=ParentChildLink.Status.ACTIVE)
            .exclude(parent=parent)
            .exists()
        )
        if others:
            link.status = ParentChildLink.Status.REVOKED
            link.save(update_fields=["status", "updated_at"])
            core.audit("identity.guardian_link.revoked_by_consent_withdrawal", actor=parent.user, obj=link)
        else:
            request_deletion(request, parent, link.student)
            suspended += 1
    if suspended:
        core.publish("identity.children_suspended", {"parent_user_id": parent.user_id, "count": suspended})
    return suspended
