"""Object-level authorization policies (API_SPEC §2). Default deny."""

from typing import Any

from .models import ParentChildLink, StudentProfile, User, UserKind


def is_self(actor: Any, student: StudentProfile) -> bool:
    return bool(getattr(actor, "is_authenticated", False)) and student.user_id == actor.pk


def is_linked_parent(actor: Any, student: StudentProfile) -> bool:
    if not getattr(actor, "is_authenticated", False) or actor.kind != UserKind.PARENT:
        return False
    return ParentChildLink.objects.filter(
        parent__user=actor, student=student, status=ParentChildLink.Status.ACTIVE
    ).exists()


def owns_session(actor: User, session_user_id: int) -> bool:
    return actor.pk == session_user_id
