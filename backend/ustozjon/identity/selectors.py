from django.db.models import QuerySet

from .models import ConsentRecord, ParentChildLink, ParentProfile, StudentProfile, User, UserSession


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
