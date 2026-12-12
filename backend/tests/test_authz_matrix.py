"""Authorization matrix (TEST_STRATEGY §4, SECURITY T1, AC1-4).

Every API endpoint must have an entry. For each (endpoint, method) the test calls it as every actor and checks:
- actors in `allow` are not refused (status is not 401/403/404 caused by authorization);
- every other actor is refused with 401, 403 or 404.
Business-level outcomes (400 validation, 409, 429) count as "not refused".
"""

from collections.abc import Callable
from typing import Any

import pytest
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from conftest import login_child, login_parent, login_staff
from ustozjon.identity.models import ConsentRecord, ParentChildLink, RoleCode, UserSession

pytestmark = pytest.mark.django_db

ANON = "anonymous"
STUDENT_SELF = "student_self"
STUDENT_OTHER = "student_other"
PARENT_LINKED = "parent_linked"
PARENT_UNLINKED = "parent_unlinked"
STAFF_NO_MFA = "staff_no_mfa"
STAFF_ROLES = {
    "teacher": RoleCode.TEACHER,
    "content_editor": RoleCode.CONTENT_EDITOR,
    "head_teacher": RoleCode.HEAD_TEACHER,
    "moderator": RoleCode.MODERATOR,
    "support": RoleCode.SUPPORT,
    "super_admin": RoleCode.SUPER_ADMIN,
}
ALL = {ANON, STUDENT_SELF, STUDENT_OTHER, PARENT_LINKED, PARENT_UNLINKED, STAFF_NO_MFA, *STAFF_ROLES}
AUTHENTICATED = ALL - {ANON}
STAFF_MFA = set(STAFF_ROLES)
STAFF_ANY = STAFF_MFA | {STAFF_NO_MFA}
PARENTS = {PARENT_LINKED, PARENT_UNLINKED}

# (url name, method) -> (path template, actors allowed)
# Path placeholders: {child} = linked child of parent_linked, {session} = a session of parent_linked,
# {consent} = a consent record of parent_linked.
MATRIX: dict[tuple[str, str], tuple[str, set[str]]] = {
    ("health", "get"): ("/api/v1/health/", ALL),
    ("me-flags", "get"): ("/api/v1/me/flags/", AUTHENTICATED),
    ("geo-regions", "get"): ("/api/v1/geo/regions/", ALL),
    ("geo-districts", "get"): ("/api/v1/geo/regions/TK/districts/", ALL),
    ("auth-csrf", "get"): ("/api/v1/auth/csrf/", ALL),
    ("auth-otp-request", "post"): ("/api/v1/auth/otp/request/", ALL),
    ("auth-parent-register", "post"): ("/api/v1/auth/parent/register/", ALL),
    ("auth-login", "post"): ("/api/v1/auth/login/", ALL),
    ("auth-logout", "post"): ("/api/v1/auth/logout/", AUTHENTICATED),
    ("auth-student-login", "post"): ("/api/v1/auth/student/login/", ALL),
    ("auth-student-handoff", "post"): ("/api/v1/auth/student/handoff/", ALL),
    ("me", "get"): ("/api/v1/me/", AUTHENTICATED),
    ("me", "patch"): ("/api/v1/me/", AUTHENTICATED),
    ("me-sessions", "get"): ("/api/v1/me/sessions/", AUTHENTICATED),
    ("me-session-detail", "delete"): ("/api/v1/me/sessions/{session}/", {PARENT_LINKED}),
    ("staff-totp-setup", "post"): ("/api/v1/staff/mfa/totp/setup/", {STAFF_NO_MFA}),
    ("staff-totp-verify", "post"): ("/api/v1/staff/mfa/totp/verify/", STAFF_ANY),
    ("studio-whoami", "get"): ("/api/v1/studio/whoami/", STAFF_MFA),
    ("parent-consent-documents", "get"): ("/api/v1/parent/consent-documents/", PARENTS),
    ("parent-consents", "get"): ("/api/v1/parent/consents/", PARENTS),
    ("parent-consents", "post"): ("/api/v1/parent/consents/", PARENTS),
    ("parent-consent-withdraw", "post"): ("/api/v1/parent/consents/{consent}/withdraw/", {PARENT_LINKED}),
    ("parent-children", "get"): ("/api/v1/parent/children/", PARENTS),
    ("parent-children", "post"): ("/api/v1/parent/children/", PARENTS),
    ("parent-child-detail", "get"): ("/api/v1/parent/children/{child}/", {PARENT_LINKED}),
    ("parent-child-detail", "patch"): ("/api/v1/parent/children/{child}/", {PARENT_LINKED}),
    ("parent-child-handoff", "post"): ("/api/v1/parent/children/{child}/handoff/", {PARENT_LINKED}),
}

# Endpoints that are not part of the API surface tested here.
EXCLUDED_URL_NAMES = {"schema"}


def _iter_names(patterns: list[Any]) -> set[str]:
    names: set[str] = set()
    for p in patterns:
        if isinstance(p, URLResolver):
            names |= _iter_names(p.url_patterns)
        elif isinstance(p, URLPattern) and p.name:
            names.add(p.name)
    return names


def test_every_url_has_a_matrix_entry() -> None:
    names = _iter_names(get_resolver().url_patterns) - EXCLUDED_URL_NAMES
    covered = {name for name, _ in MATRIX}
    assert names - covered == set(), f"URL patterns without authorization matrix entry: {names - covered}"


def test_every_view_method_has_a_matrix_entry() -> None:
    """A view method without an entry (e.g. a new PUT handler) fails CI."""
    resolver = get_resolver()

    def walk(patterns: list[Any]) -> list[URLPattern]:
        out: list[URLPattern] = []
        for p in patterns:
            if isinstance(p, URLResolver):
                out += walk(p.url_patterns)
            elif isinstance(p, URLPattern):
                out.append(p)
        return out

    missing = []
    for p in walk(resolver.url_patterns):
        if p.name in EXCLUDED_URL_NAMES or not hasattr(p.callback, "cls"):
            continue
        for method in ("get", "post", "put", "patch", "delete"):
            if hasattr(p.callback.cls, method) and (p.name, method) not in MATRIX:
                missing.append((p.name, method))
    assert missing == []


@pytest.fixture
def world(make_parent, make_child, make_staff, consent_docs) -> dict[str, Any]:
    parent_linked = make_parent()
    child = make_child(parent_linked)
    other_child = make_child(make_parent())
    parent_unlinked = make_parent()

    clients: dict[str, APIClient] = {ANON: APIClient()}
    for actor, user, login in (
        (STUDENT_SELF, child, login_child),
        (STUDENT_OTHER, other_child, login_child),
        (PARENT_LINKED, parent_linked, login_parent),
        (PARENT_UNLINKED, parent_unlinked, login_parent),
    ):
        clients[actor] = APIClient()
        login(clients[actor], user)
    clients[STAFF_NO_MFA] = APIClient()
    login_staff(clients[STAFF_NO_MFA], make_staff(RoleCode.TEACHER), with_mfa=False)
    for actor, role in STAFF_ROLES.items():
        clients[actor] = APIClient()
        login_staff(clients[actor], make_staff(role))

    # Objects owned by parent_linked, referenced by object-level endpoints.
    spare = APIClient()
    login_parent(spare, parent_linked)
    session = UserSession.objects.filter(user=parent_linked, revoked_at=None).order_by("-id").first()
    consent = ConsentRecord.objects.create(
        parent=parent_linked.parent_profile,
        document=consent_docs[0],
        granted_at=session.created_at,  # type: ignore[union-attr]
    )
    assert ParentChildLink.objects.filter(parent=parent_linked.parent_profile).exists()
    return {
        "clients": clients,
        "vars": {"child": child.public_id, "session": session.public_id, "consent": consent.public_id},  # type: ignore[union-attr]
    }


REFUSED = {401, 403, 404}


@pytest.mark.parametrize(("key"), sorted(MATRIX), ids=lambda k: f"{k[0]}:{k[1]}")
def test_authorization_matrix(world: dict[str, Any], key: tuple[str, str]) -> None:
    template, allowed = MATRIX[key]
    path = template.format(**world["vars"])
    method = key[1]
    failures = []
    # Run allowed actors last so state-changing calls (logout, revoke) do not affect refused checks.
    for actor in sorted(ALL, key=lambda a: (a in allowed, a)):
        client: APIClient = world["clients"][actor]
        call: Callable[..., Any] = getattr(client, method)
        response = call(path, {}, format="json") if method in {"post", "patch", "put"} else call(path)
        refused = response.status_code in REFUSED
        if actor in allowed and refused:
            failures.append(f"{actor}: expected access, got {response.status_code}")
        if actor not in allowed and not refused:
            failures.append(f"{actor}: expected refusal, got {response.status_code}")
    assert failures == [], f"{key}: {failures}"
