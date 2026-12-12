"""DRF permission classes for identity-aware endpoints."""

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request

from ustozjon.core.errors import ProblemError

from .models import UserKind
from .services import session_has_mfa


def _authed(request: Request) -> bool:
    return bool(request.user and request.user.is_authenticated)


class IsParent(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return _authed(request) and request.user.kind == UserKind.PARENT  # type: ignore[union-attr]


class IsStudent(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return _authed(request) and request.user.kind == UserKind.STUDENT  # type: ignore[union-attr]


class IsStaff(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return _authed(request) and request.user.kind == UserKind.STAFF  # type: ignore[union-attr]


class IsStaffWithMfa(BasePermission):
    """Studio access: staff account, verified TOTP in this session (SECURITY T3, AC1-3)."""

    def has_permission(self, request: Request, view: Any) -> bool:
        if not (_authed(request) and request.user.kind == UserKind.STAFF):  # type: ignore[union-attr]
            return False
        if not session_has_mfa(request):
            raise ProblemError("mfa_required", status_code=403)
        return True


def HasPermissionCode(code: str) -> type[BasePermission]:  # noqa: N802 - factory reads like a class
    """Role-based permission check by code (e.g. 'studio.access'). Combine with object policies in views."""

    class _HasPermissionCode(BasePermission):
        def has_permission(self, request: Request, view: Any) -> bool:
            return _authed(request) and code in request.user.permission_codes()  # type: ignore[union-attr]

    _HasPermissionCode.__name__ = f"HasPermission[{code}]"
    return _HasPermissionCode
