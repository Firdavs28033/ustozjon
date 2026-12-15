"""Authorization matrix (TEST_STRATEGY §4, SECURITY T1, AC1-4).

Every API endpoint must have an entry. For each (endpoint, method) the test calls it as every actor and checks:
- actors in `allow` are not refused (status is not 401/403/404 caused by authorization);
- every other actor is refused with 401, 403 or 404.
Business-level outcomes (400 validation, 409, 429) count as "not refused".
"""

import uuid
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import pytest
from django.core.cache import cache
from django.urls import URLPattern, URLResolver, get_resolver
from django.utils import timezone
from rest_framework.test import APIClient

from conftest import login_child, login_parent, login_staff
from ustozjon.identity import crypto, privacy
from ustozjon.identity.models import (
    AuthIdentity,
    ConsentRecord,
    DataRequest,
    ParentChildLink,
    RoleCode,
    StaffInvite,
    UserSession,
)
from ustozjon.notifications.models import Notification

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
    # Phone + SMS sign-up stays behind the disabled `auth_sms` flag (ADR-0012): refused (404) for everyone.
    ("auth-otp-request", "post"): ("/api/v1/auth/otp/request/", set()),
    ("auth-parent-register", "post"): ("/api/v1/auth/parent/register/", set()),
    ("auth-login", "post"): ("/api/v1/auth/login/", ALL),
    ("auth-methods", "get"): ("/api/v1/auth/methods/", ALL),
    ("auth-telegram-start", "post"): ("/api/v1/auth/telegram/start/", ALL),
    ("auth-email-start", "post"): ("/api/v1/auth/email/start/", ALL),
    ("auth-challenge-status", "get"): ("/api/v1/auth/challenges/{challenge}/", ALL),
    ("auth-challenge-complete", "post"): ("/api/v1/auth/challenges/{challenge}/complete/", ALL),
    ("auth-challenge-cancel", "post"): ("/api/v1/auth/challenges/{challenge}/cancel/", ALL),
    ("auth-parent-register-passwordless", "post"): ("/api/v1/auth/parent/register/passwordless/", ALL),
    ("me-login-methods", "get"): ("/api/v1/me/login-methods/", PARENTS),
    ("me-login-method-detail", "delete"): ("/api/v1/me/login-methods/{login_method}/", {PARENT_LINKED}),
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
    ("me-notifications", "get"): ("/api/v1/me/notifications/", AUTHENTICATED),
    ("me-notifications-read-all", "post"): ("/api/v1/me/notifications/read-all/", AUTHENTICATED),
    ("me-notification-read", "post"): ("/api/v1/me/notifications/{notification}/read/", {PARENT_LINKED}),
    ("parent-guardian-invite", "post"): ("/api/v1/parent/children/{child}/guardian-invites/", {PARENT_LINKED}),
    ("parent-guardians", "get"): ("/api/v1/parent/children/{child}/guardians/", {PARENT_LINKED}),
    ("parent-guardian-detail", "delete"): ("/api/v1/parent/children/{child}/guardians/{link}/", {PARENT_LINKED}),
    ("parent-guardian-approve", "post"): ("/api/v1/parent/children/{child}/guardians/{link}/approve/", {PARENT_LINKED}),
    ("parent-guardian-invite-accept", "post"): ("/api/v1/parent/guardian-invites/accept/", PARENTS),
    ("parent-data-requests", "get"): ("/api/v1/parent/data-requests/", PARENTS),
    ("parent-data-requests", "post"): ("/api/v1/parent/data-requests/", PARENTS),
    ("parent-data-request-download", "get"): ("/api/v1/parent/data-requests/{export}/download/", {PARENT_LINKED}),
    ("parent-data-request-cancel", "post"): ("/api/v1/parent/data-requests/{deletion}/cancel/", {PARENT_LINKED}),
    ("studio-staff-invites", "get"): ("/api/v1/studio/staff-invites/", {"super_admin"}),
    ("studio-staff-invites", "post"): ("/api/v1/studio/staff-invites/", {"super_admin"}),
    ("studio-staff-invite-revoke", "post"): ("/api/v1/studio/staff-invites/{invite}/revoke/", {"super_admin"}),
    ("auth-staff-accept-invite", "post"): ("/api/v1/auth/staff/accept-invite/", ALL),
}

# ---- Phase 2: Studio / CMS (permission codes in identity/rbac.py) and student content API
CMS_READERS = {"super_admin", "head_teacher", "teacher", "content_editor"}
CMS_EDITORS = {"head_teacher", "teacher", "content_editor"}
CMS_REVIEWERS = {"head_teacher", "content_editor"}
CMS_PUBLISHERS = {"head_teacher"}
STUDENTS = {STUDENT_SELF, STUDENT_OTHER}
MATRIX.update(
    {
        ("studio-cms-tree", "get"): ("/api/v1/studio/cms/tree/", CMS_READERS),
        ("studio-cms-lesson-types", "get"): ("/api/v1/studio/cms/lesson-types/", CMS_READERS),
        ("studio-cms-review-queue", "get"): ("/api/v1/studio/cms/review-queue/", CMS_READERS),
        ("studio-cms-topic-prerequisites", "post"): (
            "/api/v1/studio/cms/topics/{topic}/prerequisites/",
            CMS_PUBLISHERS,
        ),
        ("studio-cms-topic-prerequisite", "delete"): (
            "/api/v1/studio/cms/topics/{topic2}/prerequisites/{topic}/",
            CMS_PUBLISHERS,
        ),
        ("studio-cms-lessons", "get"): ("/api/v1/studio/cms/lessons/?topic={topic}", CMS_READERS),
        ("studio-cms-lessons", "post"): ("/api/v1/studio/cms/lessons/", CMS_EDITORS),
        ("studio-cms-lessons-reorder", "post"): ("/api/v1/studio/cms/lessons/reorder/", CMS_EDITORS),
        ("studio-cms-lesson", "get"): ("/api/v1/studio/cms/lessons/{lesson}/", CMS_READERS),
        ("studio-cms-lesson", "patch"): ("/api/v1/studio/cms/lessons/{lesson}/", CMS_EDITORS),
        ("studio-cms-lesson-history", "get"): ("/api/v1/studio/cms/lessons/{lesson}/history/", CMS_READERS),
        ("studio-cms-lesson-translations", "post"): ("/api/v1/studio/cms/lessons/{lesson}/translations/", CMS_EDITORS),
        ("studio-cms-lesson-action", "post"): ("/api/v1/studio/cms/lessons/{lesson}/new-version/", CMS_EDITORS),
        ("studio-cms-translation", "get"): ("/api/v1/studio/cms/translations/{translation}/", CMS_READERS),
        ("studio-cms-translation", "patch"): ("/api/v1/studio/cms/translations/{translation}/", CMS_EDITORS),
        ("studio-cms-translation-action", "post"): (
            "/api/v1/studio/cms/translations/{translation}/submit/",
            CMS_EDITORS,
        ),
        ("studio-cms-media", "post"): ("/api/v1/studio/cms/media/", CMS_EDITORS),
        ("studio-cms-media-file", "get"): ("/api/v1/studio/cms/media/{image}/", CMS_READERS),
        ("learn-courses", "get"): ("/api/v1/learn/courses/", STUDENTS),
        ("learn-course", "get"): ("/api/v1/learn/courses/{course}/", STUDENTS),
        ("learn-lesson", "get"): ("/api/v1/learn/lessons/{lesson}/", STUDENTS),
        ("learn-media", "get"): ("/api/v1/learn/media/{image}/", STUDENTS),
    }
)
for _kind in ("subject", "course", "module", "topic"):
    MATRIX.update(
        {
            (f"studio-cms-{_kind}s", "get"): (f"/api/v1/studio/cms/{_kind}s/", CMS_READERS),
            (f"studio-cms-{_kind}s", "post"): (f"/api/v1/studio/cms/{_kind}s/", CMS_PUBLISHERS),
            (f"studio-cms-{_kind}s-reorder", "post"): (f"/api/v1/studio/cms/{_kind}s/reorder/", CMS_PUBLISHERS),
            (f"studio-cms-{_kind}", "get"): (f"/api/v1/studio/cms/{_kind}s/{{{_kind}}}/", CMS_READERS),
            (f"studio-cms-{_kind}", "patch"): (f"/api/v1/studio/cms/{_kind}s/{{{_kind}}}/", CMS_PUBLISHERS),
            (f"studio-cms-{_kind}-action", "post"): (
                f"/api/v1/studio/cms/{_kind}s/{{{_kind}}}/unpublish/",
                CMS_PUBLISHERS,
            ),
        }
    )

# Endpoints that are not part of the API surface tested here.
# The Telegram webhook is authenticated by Telegram's secret header, not by a user; covered in test_passwordless.py.
EXCLUDED_URL_NAMES = {"schema", "auth-telegram-webhook"}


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
def world(make_parent, make_child, make_staff, consent_docs, cms_content) -> dict[str, Any]:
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
    for doc in consent_docs:
        if doc.locale == "uz":
            ConsentRecord.objects.create(parent=parent_linked.parent_profile, document=doc, granted_at=timezone.now())
    consent = ConsentRecord.objects.filter(parent=parent_linked.parent_profile).first()
    assert consent is not None
    co_guardian = make_parent()
    link = ParentChildLink.objects.create(
        parent=co_guardian.parent_profile,
        student=child.student_profile,
        status=ParentChildLink.Status.PENDING_INVITE,
        created_via=ParentChildLink.CreatedVia.GUARDIAN_INVITE,
    )
    notification = Notification.objects.create(
        recipient=parent_linked, kind=Notification.Kind.CHILD_ACCOUNT_LOCKED, params={}, dedupe_key="authz"
    )
    export = DataRequest.objects.create(
        requested_by=parent_linked.parent_profile,
        kind=DataRequest.Kind.EXPORT,
        subject=DataRequest.Subject.ACCOUNT,
    )
    privacy.complete_export(export.pk)  # encrypted, READY
    deletion = DataRequest.objects.create(
        requested_by=parent_linked.parent_profile,
        kind=DataRequest.Kind.DELETE,
        subject=DataRequest.Subject.ACCOUNT,
        status=DataRequest.Status.SCHEDULED,
        scheduled_for=timezone.now() + timedelta(days=14),
    )
    invite = StaffInvite.objects.create(
        email="invitee@example.test",
        role=RoleCode.TEACHER,
        token_hash="x" * 64,
        expires_at=timezone.now() + timedelta(days=1),
        invited_by=make_staff(RoleCode.SUPER_ADMIN),
    )
    assert ParentChildLink.objects.filter(parent=parent_linked.parent_profile).exists()
    login_method = AuthIdentity.objects.create(
        user=parent_linked,
        provider="EMAIL",
        subject_hash="m" * 64,
        subject_encrypted=crypto.encrypt("p@example.test"),
        verified_at=timezone.now(),
    )
    AuthIdentity.objects.create(
        user=parent_linked,
        provider="TELEGRAM",
        subject_hash="t" * 64,
        subject_encrypted=crypto.encrypt("1001"),
        verified_at=timezone.now(),
    )
    from ustozjon.cms import services as cms

    cms_topic2 = cms.create_node(
        cms_content["head"], "topic", parent=cms_content["module"], translations={"uz": {"title": "Ikkinchi"}}
    )
    cms.add_prerequisite(cms_content["head"], cms_topic2, cms_content["topic"])
    return {
        "clients": clients,
        "vars": {
            "child": child.public_id,
            "session": session.public_id,  # type: ignore[union-attr]
            "consent": consent.public_id,
            "link": link.public_id,
            "notification": notification.public_id,
            "export": export.public_id,
            "deletion": deletion.public_id,
            "invite": invite.public_id,
            "login_method": login_method.public_id,
            "challenge": uuid.uuid4(),
            **{k: cms_content[k].public_id for k in ("subject", "course", "module", "topic", "lesson", "image")},
            "translation": cms_content["ru"].public_id,
            "topic2": cms_topic2.public_id,
        },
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
        cache.clear()  # throttles are not under test here; each actor starts with a fresh budget
        client: APIClient = world["clients"][actor]
        call: Callable[..., Any] = getattr(client, method)
        response = call(path, {}, format="json") if method in {"post", "patch", "put"} else call(path)
        refused = response.status_code in REFUSED
        if actor in allowed and refused:
            failures.append(f"{actor}: expected access, got {response.status_code}")
        if actor not in allowed and not refused:
            failures.append(f"{actor}: expected refusal, got {response.status_code}")
    assert failures == [], f"{key}: {failures}"
