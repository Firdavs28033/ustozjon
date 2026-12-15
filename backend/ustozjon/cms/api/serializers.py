"""Input serializers and output builders for the CMS API. Outputs use public UUIDs only."""

from typing import Any

from rest_framework import serializers

from .. import lesson_types, services
from ..models import LOCALES, Lesson, LessonTranslation, StructureNode, Subject, TranslationStatus

# ---------------------------------------------------------------- input


class NodeCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    parent = serializers.UUIDField(required=False, allow_null=True)  # type: ignore[assignment]
    translations = serializers.JSONField()
    code = serializers.SlugField(max_length=64, required=False)
    is_exam_subject = serializers.BooleanField(required=False)
    exam_spec_ref = serializers.CharField(max_length=300, required=False, allow_blank=True)
    target_grade = serializers.IntegerField(min_value=1, max_value=11, required=False, allow_null=True)


class NodeUpdateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    translations = serializers.JSONField(required=False)
    is_exam_subject = serializers.BooleanField(required=False)
    exam_spec_ref = serializers.CharField(max_length=300, required=False, allow_blank=True)
    target_grade = serializers.IntegerField(min_value=1, max_value=11, required=False, allow_null=True)


class ReorderSerializer(serializers.Serializer):  # type: ignore[type-arg]
    parent = serializers.UUIDField(required=False, allow_null=True)  # type: ignore[assignment]
    ids = serializers.ListField(child=serializers.UUIDField(), max_length=500)


class PrerequisiteSerializer(serializers.Serializer):  # type: ignore[type-arg]
    requires = serializers.UUIDField()


class LessonCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    topic = serializers.UUIDField()
    lesson_type = serializers.ChoiceField(choices=sorted(lesson_types.REGISTRY))
    source_locale = serializers.ChoiceField(choices=LOCALES, default="uz")
    title = serializers.CharField(max_length=200)
    body = serializers.JSONField(required=False)
    required_for_completion = serializers.BooleanField(default=True)


class LessonUpdateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    required_for_completion = serializers.BooleanField(required=False)
    source_locale = serializers.ChoiceField(choices=LOCALES, required=False)


class NewVersionSerializer(serializers.Serializer):  # type: ignore[type-arg]
    restore_from = serializers.IntegerField(min_value=1, required=False)
    changelog = serializers.CharField(max_length=300, required=False, allow_blank=True)


class TranslationCreateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    locale = serializers.ChoiceField(choices=LOCALES)
    title = serializers.CharField(max_length=200)
    body = serializers.JSONField(required=False)


class TranslationUpdateSerializer(serializers.Serializer):  # type: ignore[type-arg]
    title = serializers.CharField(max_length=200)
    body = serializers.JSONField()
    revision = serializers.IntegerField(min_value=1)


class TransitionSerializer(serializers.Serializer):  # type: ignore[type-arg]
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True)


# ---------------------------------------------------------------- output


def _who(user: Any) -> dict[str, Any] | None:
    if user is None:
        return None
    return {"id": str(user.public_id), "email": user.email}


def node_out(node: StructureNode, *, actor: Any = None) -> dict[str, Any]:
    kind = services.kind_of(node)
    parent = services.parent_of(node)
    data: dict[str, Any] = {
        "id": str(node.public_id),
        "kind": kind,
        "parent": str(parent.public_id) if parent else None,
        "status": node.status,
        "sort": node.sort,
        "translations": node.translations,
        "published_at": node.published_at,
        "archived_at": node.archived_at,
        "created_at": node.created_at,
        "updated_at": node.updated_at,
    }
    if isinstance(node, Subject):
        data.update(code=node.code, is_exam_subject=node.is_exam_subject, exam_spec_ref=node.exam_spec_ref)
    if hasattr(node, "target_grade"):
        data["target_grade"] = node.target_grade
    if kind == "topic":
        data["prerequisites"] = [
            {"id": str(p.requires.public_id), "translations": p.requires.translations}
            for p in node.prerequisites.select_related("requires").order_by("id")  # type: ignore[attr-defined]
        ]
    if actor is not None:
        perms = actor.permission_codes()
        data["can_manage"] = "cms.structure.manage" in perms
        data["can_publish"] = "cms.structure.publish" in perms
    return data


def translation_out(tr: LessonTranslation, *, actor: Any, full: bool = True) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": str(tr.public_id),
        "locale": tr.locale,
        "title": tr.title,
        "status": tr.status,
        "version_no": tr.version.version_no,
        "is_live": tr.status == TranslationStatus.PUBLISHED,
        "outdated": services.is_outdated(tr),
        "is_source": tr.locale == tr.lesson.source_locale,
        "edit_revision": tr.edit_revision,
        "ai_assisted": tr.ai_assisted,
        "author": _who(tr.author),
        "last_edited_by": _who(tr.last_edited_by),
        "reviewer": _who(tr.reviewer),
        "publisher": _who(tr.publisher),
        "review_comment": tr.review_comment,
        "submitted_at": tr.submitted_at,
        "approved_at": tr.approved_at,
        "published_at": tr.published_at,
        "archived_at": tr.archived_at,
        "updated_at": tr.updated_at,
        "allowed_actions": services.allowed_actions(actor, tr),
    }
    if full:
        data["body"] = tr.body
    return data


def lesson_out(lesson: Lesson, *, actor: Any) -> dict[str, Any]:
    version = services.latest_version(lesson)
    topic = lesson.topic
    module = topic.module
    course = module.course
    live = {
        t.locale: {
            "id": str(t.public_id),
            "version_no": t.version.version_no,
            "title": t.title,
            "published_at": t.published_at,
        }
        for t in lesson.translations.filter(status=TranslationStatus.PUBLISHED).select_related("version")
    }
    definition = lesson_types.REGISTRY[lesson.lesson_type]
    perms = actor.permission_codes()
    return {
        "id": str(lesson.public_id),
        "lesson_type": lesson.lesson_type,
        "type_implemented": definition.implemented,
        "type_deliverable": lesson_types.is_deliverable(lesson.lesson_type),
        "source_locale": lesson.source_locale,
        "required_for_completion": lesson.required_for_completion,
        "archived_at": lesson.archived_at,
        "latest_version": version.version_no,
        "breadcrumbs": [
            {"kind": "subject", "id": str(course.subject.public_id), "translations": course.subject.translations},
            {"kind": "course", "id": str(course.public_id), "translations": course.translations},
            {"kind": "module", "id": str(module.public_id), "translations": module.translations},
            {"kind": "topic", "id": str(topic.public_id), "translations": topic.translations},
        ],
        "translations": [
            translation_out(t, actor=actor)
            for t in version.translations.select_related(
                "version", "lesson", "author", "last_edited_by", "reviewer", "publisher"
            ).order_by("locale")
        ],
        "live": live,
        "can_edit": "cms.content.edit" in perms and lesson.archived_at is None,
        "can_publish": "cms.content.publish" in perms,
        "missing_locales": [loc for loc in LOCALES if not version.translations.filter(locale=loc).exists()],
    }


def history_out(lesson: Lesson, *, actor: Any) -> dict[str, Any]:
    versions = []
    for version in lesson.versions.select_related("created_by", "restored_from").order_by("-version_no"):
        versions.append(
            {
                "version_no": version.version_no,
                "created_at": version.created_at,
                "created_by": _who(version.created_by),
                "changelog": version.changelog,
                "restored_from": version.restored_from.version_no if version.restored_from else None,
                "translations": [
                    translation_out(t, actor=actor, full=False)
                    for t in version.translations.select_related(
                        "version", "lesson", "author", "last_edited_by", "reviewer", "publisher"
                    ).order_by("locale")
                ],
            }
        )
    transitions = [
        {
            "created_at": t.created_at,
            "object_type": t.object_type,
            "action": t.action,
            "locale": t.locale,
            "version_no": t.version_no,
            "from_status": t.from_status,
            "to_status": t.to_status,
            "actor": _who(t.actor),
            "comment": t.comment,
        }
        for t in lesson.transitions.select_related("actor").order_by("-id")[:500]
    ]
    return {"versions": versions, "transitions": transitions}


def lesson_types_out(actor: Any = None) -> list[dict[str, Any]]:
    return [
        {
            "code": d.code,
            "implemented": d.implemented,
            "can_create": lesson_types.can_create(d.code),
            "placeholder_only": not d.implemented and d.placeholder_allowed,
            "deliverable": lesson_types.is_deliverable(d.code, actor),
            "phase": d.phase,
        }
        for d in lesson_types.REGISTRY.values()
    ]
