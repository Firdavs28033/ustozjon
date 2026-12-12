from django.db.models import QuerySet

from .models import (
    ConsentRecord,
    DataRequest,
    ParentChildLink,
    ParentProfile,
    StaffInvite,
    StudentProfile,
    User,
    UserSession,
)


def children_of(parent: ParentProfile) -> QuerySet[StudentProfile]:
    return (
        StudentProfile.objects.filter(parent_links__parent=parent, parent_links__status=ParentChildLink.Status.ACTIVE)
        .select_related("user", "district")
        .order_by("id")
    )


def child_of(parent: ParentProfile, public_id: str) -> StudentProfile | None:
    return children_of(parent).filter(user__public_id=public_id).first()


def consents_of(parent: ParentProfile) -> QuerySet[ConsentRecord]:
    return ConsentRecord.objects.filter(parent=parent).select_related("document").order_by("-id")


def active_sessions_of(user: User) -> QuerySet[UserSession]:
    return UserSession.objects.filter(user=user, revoked_at=None).order_by("-last_seen_at")


def student_summary(student_user_id: int) -> dict[str, str] | None:
    """Pseudonymous summary for notifications: public id and display name only."""
    profile = StudentProfile.objects.filter(user_id=student_user_id).select_related("user").first()
    if profile is None:
        return None
    return {"public_id": str(profile.user.public_id), "display_name": profile.display_name}


def active_parent_user_ids(student_user_id: int) -> list[int]:
    return list(
        ParentChildLink.objects.filter(
            student__user_id=student_user_id, status=ParentChildLink.Status.ACTIVE
        ).values_list("parent__user_id", flat=True)
    )


def guardian_links_of(student: StudentProfile) -> QuerySet[ParentChildLink]:
    return (
        ParentChildLink.objects.filter(student=student)
        .exclude(status=ParentChildLink.Status.REVOKED)
        .select_related("parent")
        .order_by("-is_primary", "id")
    )


def staff_invites() -> QuerySet[StaffInvite]:
    return StaffInvite.objects.order_by("-id")


def data_requests_of(parent: ParentProfile) -> QuerySet[DataRequest]:
    return DataRequest.objects.filter(requested_by=parent).select_related("student__user").order_by("-id")
