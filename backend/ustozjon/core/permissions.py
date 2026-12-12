"""Base permission classes. The project default is DenyAll: each view must opt in explicitly."""

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request


class DenyAll(BasePermission):
    def has_permission(self, request: Request, view: Any) -> bool:
        return False


class AllowAnonymousEndpoint(BasePermission):
    """Explicit marker for endpoints that are intentionally public (auth, geo). Throttles still apply."""

    def has_permission(self, request: Request, view: Any) -> bool:
        return True
