"""RFC 9457 Problem Details error responses with stable codes and localized titles."""

from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from django.utils.translation import gettext_lazy as _
from rest_framework import exceptions, status
from rest_framework.response import Response
from rest_framework.views import exception_handler

PROBLEM_CONTENT_TYPE = "application/problem+json"

TITLES: dict[str, Any] = {
    "not_authenticated": _("Authentication required"),
    "permission_denied": _("You do not have permission to perform this action"),
    "not_found": _("Not found"),
    "validation_error": _("Invalid input"),
    "idempotency_conflict": _("This request key was already used with different data"),
    "consent_required": _("Parental consent is required"),
    "rate_limited": _("Too many requests. Please try again later"),
    "mfa_required": _("Two-factor authentication is required"),
    "invalid_credentials": _("Invalid login details"),
    "account_locked": _("Too many attempts. Please try again later"),
    "otp_invalid": _("The code is invalid or has expired"),
    "method_not_allowed": _("Method not allowed"),
    "account_exists": _("An account with this phone number already exists"),
    "username_or_display_name_taken": _("This username or nickname is already taken"),
    "account_suspended": _("This account is paused. Please ask your parent"),
    "invite_invalid": _("This invitation is invalid or has expired"),
    "guardian_limit_reached": _("This child already has the maximum number of guardians"),
    "idempotency_key_required": _("An Idempotency-Key header is required"),
    "weak_password": _("The password is too weak"),
    "reauth_failed": _("The password is incorrect"),
    "reauth_required": _("Please sign in again to confirm this action"),
    "auth_invalid": _("This sign-in request is invalid or has expired. Please start again"),
    "link_failed": _("This sign-in method cannot be added to your account"),
    "last_login_method": _("You cannot remove your only sign-in method"),
    "export_unavailable": _("This export is no longer available. Please request a new one"),
    "error": _("Something went wrong"),
}


class ProblemError(exceptions.APIException):
    """Raise from services/views to return a Problem Details response with a stable code."""

    def __init__(self, code: str, status_code: int = status.HTTP_400_BAD_REQUEST, detail: str | None = None) -> None:
        self.status_code = status_code
        super().__init__(detail=detail or str(TITLES.get(code, TITLES["error"])), code=code)
        self.problem_code = code


def _code_for(exc: Exception, response_status: int) -> str:
    if isinstance(exc, ProblemError):
        return exc.problem_code
    if isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        return "not_authenticated"
    if isinstance(exc, (exceptions.PermissionDenied, DjangoPermissionDenied)):
        return "permission_denied"
    if isinstance(exc, (exceptions.NotFound, Http404)):
        return "not_found"
    if isinstance(exc, exceptions.ValidationError):
        return "validation_error"
    if isinstance(exc, exceptions.Throttled):
        return "rate_limited"
    if isinstance(exc, exceptions.MethodNotAllowed):
        return "method_not_allowed"
    return "error" if response_status >= 500 else "validation_error"


def _field_errors(data: Any) -> dict[str, list[str]]:
    """Reduce DRF validation detail to {field: [code, ...]} without echoing user input."""
    result: dict[str, list[str]] = {}
    if isinstance(data, dict):
        for field, value in data.items():
            items = value if isinstance(value, list) else [value]
            codes = [getattr(item, "code", "invalid") for item in items if not isinstance(item, (dict, list))]
            result[str(field)] = codes or ["invalid"]
    elif isinstance(data, list):
        result["non_field_errors"] = [getattr(item, "code", "invalid") for item in data]
    return result


def problem_details_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = exception_handler(exc, context)
    if response is None:
        return None
    code = _code_for(exc, response.status_code)
    request = context.get("request")
    body: dict[str, Any] = {
        "type": f"https://ustozjon.uz/problems/{code}",
        "title": str(TITLES.get(code, TITLES["error"])),
        "status": response.status_code,
        "code": code,
        "request_id": getattr(request, "request_id", "") if request is not None else "",
    }
    if isinstance(exc, exceptions.ValidationError):
        body["errors"] = _field_errors(exc.detail)
    response.data = body
    response.content_type = PROBLEM_CONTENT_TYPE
    return response
