"""Phase 2 acceptance workflow through the HTTP API (owner's 15 steps, ROADMAP AC2-1…AC2-4). Synthetic data."""

from typing import Any

import pytest
from rest_framework.test import APIClient

from conftest import doc, login_child, login_staff
from ustozjon.cms.models import FrozenRevisionError, LessonTranslation, WorkflowTransition
from ustozjon.core.models import AuditEvent
from ustozjon.identity.models import RoleCode

pytestmark = pytest.mark.django_db
API = "/api/v1/studio/cms"


def _ok(response: Any, code: int = 200) -> dict[str, Any]:
    assert response.status_code == code, response.content
    return response.json()


def _staff(make_staff, role: str) -> APIClient:  # type: ignore[no-untyped-def]
    client = APIClient()
    login_staff(client, make_staff(role))  # password + TOTP MFA (step 1)
    return client


def test_head_teacher_builds_and_publishes_a_bilingual_lesson(make_staff, make_child) -> None:
    head = _staff(make_staff, RoleCode.HEAD_TEACHER)
    reviewer = _staff(make_staff, RoleCode.CONTENT_EDITOR)

    # 2–5: hierarchy (approved order Subject → Course → Module → Topic, OD-24)
    subject = _ok(
        head.post(
            f"{API}/subjects/",
            {"code": "math", "translations": {"uz": {"title": "Matematika"}, "ru": {"title": "Математика"}}},
            format="json",
        ),
        201,
    )
    course = _ok(
        head.post(
            f"{API}/courses/",
            {
                "parent": subject["id"],
                "translations": {"uz": {"title": "5-sinf"}, "ru": {"title": "5 класс"}},
                "target_grade": 5,
            },
            format="json",
        ),
        201,
    )
    module = _ok(
        head.post(
            f"{API}/modules/",
            {"parent": course["id"], "translations": {"uz": {"title": "Kasrlar"}, "ru": {"title": "Дроби"}}},
            format="json",
        ),
        201,
    )
    topic = _ok(
        head.post(
            f"{API}/topics/",
            {
                "parent": module["id"],
                "translations": {"uz": {"title": "Oddiy kasrlar"}, "ru": {"title": "Обыкновенные дроби"}},
            },
            format="json",
        ),
        201,
    )

    # 6: Uzbek text lesson with a formula
    body_uz = doc("Kasr butunning qismini bildiradi.")
    body_uz["content"].append({"type": "mathBlock", "attrs": {"latex": "\\frac{1}{2} + \\frac{1}{4} = \\frac{3}{4}"}})
    lesson = _ok(
        head.post(
            f"{API}/lessons/",
            {
                "topic": topic["id"],
                "lesson_type": "TEXT",
                "source_locale": "uz",
                "title": "Kasr nima?",
                "body": body_uz,
            },
            format="json",
        ),
        201,
    )
    uz = lesson["translations"][0]
    assert uz["locale"] == "uz"
    assert uz["status"] == "DRAFT"

    # 7: Russian translation
    ru = _ok(
        head.post(
            f"{API}/lessons/{lesson['id']}/translations/",
            {"locale": "ru", "title": "Что такое дробь?", "body": doc("Дробь обозначает часть целого.")},
            format="json",
        ),
        201,
    )
    assert ru["outdated"] is False

    # 8: preview both language versions (Studio sees drafts; the student API does not)
    for tr in (uz, ru):
        preview = _ok(head.get(f"{API}/translations/{tr['id']}/"))
        assert preview["body"]["type"] == "doc"

    student = APIClient()
    login_child(student, make_child())
    assert student.get(f"/api/v1/learn/lessons/{lesson['id']}/?locale=uz").status_code == 404  # 12: unpublished

    # 9: submit for review
    for tr in (uz, ru):
        assert _ok(head.post(f"{API}/translations/{tr['id']}/submit/", format="json"))["status"] == "IN_REVIEW"
    # The author cannot approve their own text (AC2-2)
    r = head.post(f"{API}/translations/{uz['id']}/approve/", format="json")
    assert r.status_code == 403
    assert r.json()["code"] == "reviewer_is_author"
    # 10: independent review, then publication by the head teacher; the content editor cannot publish
    for tr in (uz, ru):
        assert _ok(reviewer.post(f"{API}/translations/{tr['id']}/approve/", format="json"))["status"] == "APPROVED"
        assert reviewer.post(f"{API}/translations/{tr['id']}/publish/", format="json").status_code == 403
        assert _ok(head.post(f"{API}/translations/{tr['id']}/publish/", format="json"))["status"] == "PUBLISHED"

    # Lesson published but the structure is still DRAFT: students see nothing yet (12)
    assert student.get(f"/api/v1/learn/lessons/{lesson['id']}/?locale=uz").status_code == 404
    for kind, node in (("subject", subject), ("course", course), ("module", module), ("topic", topic)):
        _ok(head.post(f"{API}/{kind}s/{node['id']}/publish/", format="json"))

    # 11: the student reads the lesson in the selected language, and only in that language
    got_uz = _ok(student.get(f"/api/v1/learn/lessons/{lesson['id']}/?locale=uz"))
    got_ru = _ok(student.get(f"/api/v1/learn/lessons/{lesson['id']}/?locale=ru"))
    assert (got_uz["locale"], got_uz["title"]) == ("uz", "Kasr nima?")
    assert (got_ru["locale"], got_ru["title"]) == ("ru", "Что такое дробь?")
    assert "Дробь" not in str(got_uz)
    assert "Kasr" not in str(got_ru)
    outline = _ok(student.get(f"/api/v1/learn/courses/{course['id']}/?locale=ru"))
    assert outline["modules"][0]["topics"][0]["lessons"][0]["title"] == "Что такое дробь?"

    # 15: history and audit preserved
    history = _ok(head.get(f"{API}/lessons/{lesson['id']}/history/"))
    actions = [(t["locale"], t["action"]) for t in history["transitions"]]
    for locale in ("uz", "ru"):
        for action in ("submit", "approve", "publish"):
            assert (locale, action) in actions
    assert AuditEvent.objects.filter(action="cms.translation.publish").count() == 2
    assert WorkflowTransition.objects.filter(object_type="course", action="publish").exists()


def test_missing_recorded_video_does_not_block_the_lesson(cms_content, make_child) -> None:
    """13: a planned VIDEO lesson in the same topic is hidden and the text lesson stays available (FR-047)."""
    student = APIClient()
    login_child(student, make_child())
    outline = _ok(student.get(f"/api/v1/learn/courses/{cms_content['course'].public_id}/?locale=uz"))
    lessons = outline["modules"][0]["topics"][0]["lessons"]
    assert [entry["lesson_type"] for entry in lessons] == ["TEXT"]
    assert _ok(student.get(f"/api/v1/learn/lessons/{cms_content['lesson'].public_id}/?locale=uz"))["title"] == "Kasrlar"
    assert student.get(f"/api/v1/learn/lessons/{cms_content['video'].public_id}/?locale=uz").status_code == 404
    assert cms_content["video"].required_for_completion is False


def test_planned_video_lesson_cannot_be_submitted_or_published(cms_content, make_staff) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    tr = cms_content["video"].translations.get()
    r = head.post(f"{API}/translations/{tr.public_id}/submit/", format="json")
    assert r.status_code == 409
    assert r.json()["code"] == "lesson_type_unavailable"
    for code in ("QUIZ", "LIVE", "AI_SESSION", "INTERACTIVE"):
        r = head.post(
            f"{API}/lessons/",
            {"topic": str(cms_content["topic"].public_id), "lesson_type": code, "title": "x"},
            format="json",
        )
        assert r.status_code == 409, code


def test_unauthorized_users_cannot_modify_or_publish(cms_content, make_staff, make_child, make_parent) -> None:
    """14: teacher edits but never publishes; super admin, support, moderator, parents, students change nothing."""
    ru = cms_content["ru"]
    teacher = _staff(make_staff, RoleCode.TEACHER)
    payload = {"title": "Дроби", "body": doc("Новый текст."), "revision": ru.edit_revision}
    assert teacher.patch(f"{API}/translations/{ru.public_id}/", payload, format="json").status_code == 200
    _ok(teacher.post(f"{API}/translations/{ru.public_id}/submit/", format="json"))
    assert teacher.post(f"{API}/translations/{ru.public_id}/approve/", format="json").status_code == 403
    _ok(
        APIClient.post(
            _staff(make_staff, RoleCode.CONTENT_EDITOR), f"{API}/translations/{ru.public_id}/approve/", format="json"
        )
    )
    assert teacher.post(f"{API}/translations/{ru.public_id}/publish/", format="json").status_code == 403
    assert (
        teacher.post(f"{API}/subjects/{cms_content['subject'].public_id}/unpublish/", format="json").status_code == 403
    )
    for role in (RoleCode.SUPER_ADMIN, RoleCode.SUPPORT, RoleCode.MODERATOR):
        client = _staff(make_staff, role)
        assert client.post(f"{API}/translations/{ru.public_id}/publish/", format="json").status_code == 403
        assert (
            client.post(f"{API}/lessons/{cms_content['lesson'].public_id}/archive/", format="json").status_code == 403
        )
    student = APIClient()
    login_child(student, make_child())
    assert student.post(f"{API}/translations/{ru.public_id}/publish/", format="json").status_code in (401, 403)
    assert APIClient().get(f"{API}/tree/").status_code in (401, 403)
    ru.refresh_from_db()
    assert ru.status == "APPROVED"


def test_studio_requires_mfa(make_staff) -> None:
    client = APIClient()
    login_staff(client, make_staff(RoleCode.HEAD_TEACHER), with_mfa=False)
    r = client.get(f"{API}/tree/")
    assert r.status_code == 403
    assert r.json()["code"] == "mfa_required"


def test_changing_the_source_marks_translation_outdated_and_blocks_publication(cms_content) -> None:
    """AC2-3, in a new version after the source was published."""
    head = APIClient()
    login_staff(head, cms_content["head"])
    lesson = cms_content["lesson"]
    ru = cms_content["ru"]
    editor = APIClient()
    login_staff(editor, cms_content["editor"])
    _ok(head.post(f"{API}/translations/{ru.public_id}/submit/", format="json"))
    # A new version starts; the uz text changes there while ru is copied unchanged.
    head.post(f"{API}/translations/{ru.public_id}/withdraw/", format="json")
    detail = _ok(head.post(f"{API}/lessons/{lesson.public_id}/new-version/", {"changelog": "fix"}, format="json"))
    assert detail["latest_version"] == 2
    uz2 = next(t for t in detail["translations"] if t["locale"] == "uz")
    ru2 = next(t for t in detail["translations"] if t["locale"] == "ru")
    _ok(
        head.patch(
            f"{API}/translations/{uz2['id']}/",
            {"title": "Kasrlar", "body": doc("Yangilangan matn."), "revision": uz2["edit_revision"]},
            format="json",
        )
    )
    ru2 = _ok(head.get(f"{API}/translations/{ru2['id']}/"))
    assert ru2["outdated"] is True
    r = head.post(f"{API}/translations/{ru2['id']}/submit/", format="json")
    assert r.status_code == 409
    assert r.json()["code"] == "translation_outdated"
    # Updating the translation against the new source clears the flag.
    ru2 = _ok(
        editor.patch(
            f"{API}/translations/{ru2['id']}/",
            {"title": "Дроби", "body": doc("Обновлённый текст."), "revision": ru2["edit_revision"]},
            format="json",
        )
    )
    assert ru2["outdated"] is False


def test_outdated_after_approval_cannot_be_published(cms_content, make_staff) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    editor = APIClient()
    login_staff(editor, cms_content["editor"])
    lesson = cms_content["lesson"]
    detail = _ok(head.post(f"{API}/lessons/{lesson.public_id}/new-version/", format="json"))
    uz2 = next(t for t in detail["translations"] if t["locale"] == "uz")
    ru2 = next(t for t in detail["translations"] if t["locale"] == "ru")
    ru2 = _ok(
        editor.patch(
            f"{API}/translations/{ru2['id']}/",
            {"title": "Дроби", "body": doc("Текст."), "revision": ru2["edit_revision"]},
            format="json",
        )
    )
    _ok(editor.post(f"{API}/translations/{ru2['id']}/submit/", format="json"))
    # head wrote the original ru text (authorship is kept across versions), so a third person reviews.
    assert head.post(f"{API}/translations/{ru2['id']}/approve/", format="json").status_code == 403
    _ok(_staff(make_staff, RoleCode.CONTENT_EDITOR).post(f"{API}/translations/{ru2['id']}/approve/", format="json"))
    # Source changes after the translation was approved.
    _ok(
        head.patch(
            f"{API}/translations/{uz2['id']}/",
            {"title": "Kasrlar", "body": doc("Boshqa matn."), "revision": uz2["edit_revision"]},
            format="json",
        )
    )
    r = head.post(f"{API}/translations/{ru2['id']}/publish/", format="json")
    assert r.status_code == 409
    assert r.json()["code"] == "translation_outdated"


def test_published_revisions_are_immutable_and_rollback_restores_previous(cms_content) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    editor = APIClient()
    login_staff(editor, cms_content["editor"])
    lesson, uz1 = cms_content["lesson"], cms_content["uz"]
    r = head.patch(
        f"{API}/translations/{uz1.public_id}/",
        {"title": "x", "body": doc("x"), "revision": uz1.edit_revision},
        format="json",
    )
    assert r.status_code == 409
    assert r.json()["code"] == "not_editable"
    fresh = LessonTranslation.objects.get(pk=uz1.pk)
    fresh.title = "tampered"
    with pytest.raises(FrozenRevisionError, match="immutable"):
        fresh.save()
    # v2 with corrected text, reviewed and published: v1 becomes ARCHIVED, v2 live
    detail = _ok(head.post(f"{API}/lessons/{lesson.public_id}/new-version/", format="json"))
    uz2 = next(t for t in detail["translations"] if t["locale"] == "uz")
    uz2 = _ok(
        head.patch(
            f"{API}/translations/{uz2['id']}/",
            {"title": "Kasrlar (2)", "body": doc("Ikkinchi versiya."), "revision": uz2["edit_revision"]},
            format="json",
        )
    )
    _ok(head.post(f"{API}/translations/{uz2['id']}/submit/", format="json"))
    _ok(editor.post(f"{API}/translations/{uz2['id']}/approve/", format="json"))
    _ok(head.post(f"{API}/translations/{uz2['id']}/publish/", format="json"))
    uz1.refresh_from_db()
    assert uz1.status == "ARCHIVED"
    assert LessonTranslation.objects.filter(lesson=lesson, locale="uz", status="PUBLISHED").count() == 1
    # Rollback makes v1 live again without editing it
    _ok(head.post(f"{API}/translations/{uz1.public_id}/rollback/", format="json"))
    uz1.refresh_from_db()
    assert uz1.status == "PUBLISHED"
    assert uz1.title == "Kasrlar"
    assert LessonTranslation.objects.get(public_id=uz2["id"]).status == "ARCHIVED"
    history = _ok(head.get(f"{API}/lessons/{lesson.public_id}/history/"))
    assert [v["version_no"] for v in history["versions"]] == [2, 1]
    assert any(t["action"] == "rollback" for t in history["transitions"])
    # Restore an older version as a new draft (FR-024)
    detail = _ok(head.post(f"{API}/lessons/{lesson.public_id}/new-version/", {"restore_from": 2}, format="json"))
    assert detail["latest_version"] == 3
    assert next(t for t in detail["translations"] if t["locale"] == "uz")["title"] == "Kasrlar (2)"


def test_unpublish_and_archive_remove_content_from_students(cms_content, make_child) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    student = APIClient()
    login_child(student, make_child())
    url = f"/api/v1/learn/lessons/{cms_content['lesson'].public_id}/?locale=uz"
    assert student.get(url).status_code == 200
    _ok(head.post(f"{API}/topics/{cms_content['topic'].public_id}/unpublish/", format="json"))
    assert student.get(url).status_code == 404
    _ok(head.post(f"{API}/topics/{cms_content['topic'].public_id}/publish/", format="json"))
    assert student.get(url).status_code == 200
    _ok(head.post(f"{API}/translations/{cms_content['uz'].public_id}/unpublish/", format="json"))
    assert student.get(url).status_code == 404
    _ok(head.post(f"{API}/translations/{cms_content['uz'].public_id}/rollback/", format="json"))
    _ok(head.post(f"{API}/lessons/{cms_content['lesson'].public_id}/archive/", format="json"))
    assert student.get(url).status_code == 404
    r = head.patch(
        f"{API}/translations/{cms_content['ru'].public_id}/",
        {"title": "x", "body": doc("x"), "revision": 1},
        format="json",
    )
    assert r.status_code == 409


def test_student_never_gets_another_locale(cms_content, make_child) -> None:
    """AC2-4: uz is live, ru is only a draft. A ru request gets 404 with the available languages, no uz body."""
    student = APIClient()
    login_child(student, make_child())
    r = student.get(f"/api/v1/learn/lessons/{cms_content['lesson'].public_id}/?locale=ru")
    assert r.status_code == 404
    assert r.json()["code"] == "translation_unavailable"
    assert r.json()["available_locales"] == ["uz"]
    assert "Kasr" not in r.content.decode()
    outline = _ok(student.get(f"/api/v1/learn/courses/{cms_content['course'].public_id}/?locale=ru"))
    entry = outline["modules"][0]["topics"][0]["lessons"][0]
    assert entry["title"] is None
    assert entry["available_locales"] == ["uz"]
    assert outline["modules"][0]["title"] is None  # module has no ru label: none is substituted
    assert student.get(f"/api/v1/learn/lessons/{cms_content['lesson'].public_id}/?locale=en").status_code == 400


def test_learning_content_flag_disables_the_student_api(cms_content, make_child) -> None:
    from ustozjon.platform.services import set_flag

    student = APIClient()
    login_child(student, make_child())
    set_flag("learning_content", enabled=False)
    assert student.get("/api/v1/learn/courses/").status_code == 404


def test_edit_conflict_is_detected(cms_content) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    ru = cms_content["ru"]
    payload = {"title": "Дроби", "body": doc("A"), "revision": ru.edit_revision}
    _ok(head.patch(f"{API}/translations/{ru.public_id}/", payload, format="json"))
    r = head.patch(f"{API}/translations/{ru.public_id}/", payload, format="json")
    assert r.status_code == 409
    assert r.json()["code"] == "edit_conflict"


def test_request_changes_needs_a_comment_and_returns_to_draft(cms_content) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    editor = APIClient()
    login_staff(editor, cms_content["editor"])
    ru = cms_content["ru"]
    _ok(head.post(f"{API}/translations/{ru.public_id}/submit/", format="json"))
    r = editor.post(f"{API}/translations/{ru.public_id}/request-changes/", {"comment": ""}, format="json")
    assert r.status_code == 400
    assert r.json()["code"] == "comment_required"
    got = _ok(
        editor.post(
            f"{API}/translations/{ru.public_id}/request-changes/", {"comment": "Atamalarni tekshiring"}, format="json"
        )
    )
    assert got["status"] == "DRAFT"
    assert got["review_comment"] == "Atamalarni tekshiring"


def test_ai_assisted_draft_still_needs_independent_review(cms_content) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    ru = cms_content["ru"]
    LessonTranslation.objects.filter(pk=ru.pk).update(ai_assisted=True, status="APPROVED")  # forged state, no reviewer
    r = head.post(f"{API}/translations/{ru.public_id}/publish/", format="json")
    assert r.status_code == 409
    assert r.json()["code"] == "review_required"


def test_structure_reorder_and_prerequisite_cycle(cms_content) -> None:
    head = APIClient()
    login_staff(head, cms_content["head"])
    module = cms_content["module"]
    t1 = cms_content["topic"]
    t2 = _ok(
        head.post(
            f"{API}/topics/", {"parent": str(module.public_id), "translations": {"uz": {"title": "B"}}}, format="json"
        ),
        201,
    )
    _ok(
        head.post(
            f"{API}/topics/reorder/",
            {"parent": str(module.public_id), "ids": [t2["id"], str(t1.public_id)]},
            format="json",
        )
    )
    listed = _ok(head.get(f"{API}/topics/?parent={module.public_id}"))["results"]
    assert [t["id"] for t in listed] == [t2["id"], str(t1.public_id)]
    assert (
        head.post(
            f"{API}/topics/reorder/", {"parent": str(module.public_id), "ids": [t2["id"]]}, format="json"
        ).status_code
        == 400
    )
    _ok(head.post(f"{API}/topics/{t2['id']}/prerequisites/", {"requires": str(t1.public_id)}, format="json"), 201)
    r = head.post(f"{API}/topics/{t1.public_id}/prerequisites/", {"requires": t2["id"]}, format="json")
    assert r.status_code == 409
    assert r.json()["code"] == "prerequisite_cycle"
    lessons = [str(cms_content["video"].public_id), str(cms_content["lesson"].public_id)]
    _ok(head.post(f"{API}/lessons/reorder/", {"parent": str(t1.public_id), "ids": lessons}, format="json"))


def test_unpublished_media_is_not_served_to_students(cms_content, make_child) -> None:
    student = APIClient()
    login_child(student, make_child())
    r = student.get(f"/api/v1/learn/media/{cms_content['image'].public_id}/")
    assert r.status_code == 200
    assert r["Content-Type"] == "image/png"
    assert r["X-Content-Type-Options"] == "nosniff"
    assert "sandbox" in r["Content-Security-Policy"]
    head = APIClient()
    login_staff(head, cms_content["head"])
    _ok(head.post(f"{API}/translations/{cms_content['uz'].public_id}/unpublish/", format="json"))
    assert student.get(f"/api/v1/learn/media/{cms_content['image'].public_id}/").status_code == 404
