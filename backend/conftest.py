"""Shared test fixtures. All people and data here are synthetic."""

from collections.abc import Callable
from typing import Any

import pyotp
import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from ustozjon.identity import crypto, services
from ustozjon.identity.models import (
    ConsentDocument,
    ParentChildLink,
    ParentProfile,
    Role,
    RoleCode,
    StudentProfile,
    User,
    UserKind,
    UserRole,
)

PARENT_PASSWORD = "Synthetic-Pass-123"
STAFF_PASSWORD = "Synthetic-Staff-Pass-123"
CHILD_PIN = "482915"

_counter = {"n": 0}


def _next() -> int:
    _counter["n"] += 1
    return _counter["n"]


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    cache.clear()


@pytest.fixture
def api() -> APIClient:
    return APIClient(enforce_csrf_checks=False)


@pytest.fixture
def consent_docs(db: Any) -> list[ConsentDocument]:
    docs = []
    for code in ("child_data_processing", "terms_of_service"):
        for locale in ("uz", "ru"):
            docs.append(
                ConsentDocument.objects.create(
                    code=code,
                    version=1,
                    locale=locale,
                    title=f"Test {code} {locale}",
                    body_md="Synthetic test document",
                    required_for_child_profile=True,
                    effective_at=timezone.now(),
                )
            )
    return docs


def _role(user: User, code: str) -> None:
    UserRole.objects.create(user=user, role=Role.objects.get(code=code))


@pytest.fixture
def make_parent(db: Any) -> Callable[..., User]:
    def factory(phone: str | None = None) -> User:
        n = _next()
        user = User(kind=UserKind.PARENT, phone_e164=phone or f"+998900{n:06d}")
        user.set_password(PARENT_PASSWORD)
        user.save()
        ParentProfile.objects.create(user=user, full_name=f"Test Parent {n}", verified_phone_at=timezone.now())
        _role(user, RoleCode.PARENT)
        return user

    return factory


@pytest.fixture
def make_child(db: Any) -> Callable[..., User]:
    def factory(parent: User | None = None) -> User:
        n = _next()
        user = User(kind=UserKind.STUDENT, username=f"pupil{n:04d}")
        user.set_password(CHILD_PIN)
        user.save()
        profile = StudentProfile.objects.create(user=user, display_name=f"Bolakay {n}", birth_year=2015, grade=4)
        _role(user, RoleCode.STUDENT)
        if parent is not None:
            ParentChildLink.objects.create(
                parent=parent.parent_profile,
                student=profile,
                is_primary=True,
                created_via=ParentChildLink.CreatedVia.CREATED_CHILD,
            )
        return user

    return factory


@pytest.fixture
def make_staff(db: Any) -> Callable[..., User]:
    def factory(role: str = RoleCode.TEACHER) -> User:
        return services.create_staff_user(email=f"staff{_next()}@example.test", password=STAFF_PASSWORD, role=role)

    return factory


def totp_now(user: User) -> str:
    device = user.mfa_devices.order_by("-id").first()
    assert device is not None
    return pyotp.TOTP(crypto.decrypt(device.secret_encrypted)).now()


def login_parent(client: APIClient, user: User) -> None:
    r = client.post("/api/v1/auth/login/", {"identifier": user.phone_e164, "password": PARENT_PASSWORD}, format="json")
    assert r.status_code == 200, r.content


def login_child(client: APIClient, user: User) -> None:
    r = client.post("/api/v1/auth/student/login/", {"username": user.username, "pin": CHILD_PIN}, format="json")
    assert r.status_code == 200, r.content


def login_staff(client: APIClient, user: User, *, with_mfa: bool = True) -> None:
    r = client.post("/api/v1/auth/login/", {"identifier": user.email, "password": STAFF_PASSWORD}, format="json")
    assert r.status_code == 200, r.content
    if with_mfa:
        r = client.post("/api/v1/staff/mfa/totp/setup/", format="json")
        assert r.status_code == 200, r.content
        r = client.post("/api/v1/staff/mfa/totp/verify/", {"code": totp_now(user)}, format="json")
        assert r.status_code == 200, r.content


# ---------------------------------------------------------------- CMS fixtures (synthetic content)


def doc(*paragraphs: str) -> dict[str, Any]:
    """Minimal lesson body document with one paragraph per argument."""
    return {
        "type": "doc",
        "content": [{"type": "paragraph", "content": [{"type": "text", "text": p}]} for p in paragraphs],
    }


def png_bytes(width: int = 8, height: int = 8) -> bytes:
    import io

    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (width, height), (91, 54, 201)).save(out, format="PNG")
    return out.getvalue()


@pytest.fixture
def cms_content(make_staff: Callable[..., User]) -> dict[str, Any]:
    """A published Subject → Course → Module → Topic chain with one lesson live in Uzbek (uz) only, plus a draft
    Russian translation, a planned VIDEO placeholder and an image used by the live revision."""
    from django.core.files.uploadedfile import SimpleUploadedFile

    from ustozjon.cms import media
    from ustozjon.cms import services as cms

    head = make_staff(RoleCode.HEAD_TEACHER)
    editor = make_staff(RoleCode.CONTENT_EDITOR)
    image = media.upload_image(head, SimpleUploadedFile("a.png", png_bytes(), content_type="image/png"))
    subject = cms.create_node(head, "subject", parent=None, translations={"uz": {"title": "Matematika"}}, code="math")
    course = cms.create_node(
        head, "course", parent=subject, translations={"uz": {"title": "Kurs"}, "ru": {"title": "Курс"}}
    )
    module = cms.create_node(head, "module", parent=course, translations={"uz": {"title": "Modul"}})
    topic = cms.create_node(head, "topic", parent=module, translations={"uz": {"title": "Kasrlar"}})
    for node in (subject, course, module, topic):
        cms.node_action(head, node, "publish")
    body = doc("Kasr — butunning bir qismi.")
    body["content"].append({"type": "image", "attrs": {"asset": str(image.public_id), "alt": "kasr"}})
    lesson = cms.create_lesson(head, topic, lesson_type="TEXT", source_locale="uz", title="Kasrlar", body=body)
    uz = lesson.translations.get(locale="uz")
    cms.translation_action(head, uz, "submit")
    cms.translation_action(editor, uz, "approve")
    cms.translation_action(head, uz, "publish")
    ru = cms.add_translation(head, lesson, locale="ru", title="Дроби", body=doc("Дробь — часть целого."))
    video = cms.create_lesson(head, topic, lesson_type="VIDEO", source_locale="uz", title="Video dars", body=None)
    return {
        "head": head,
        "editor": editor,
        "subject": subject,
        "course": course,
        "module": module,
        "topic": topic,
        "lesson": lesson,
        "uz": uz,
        "ru": ru,
        "video": video,
        "image": image,
    }
