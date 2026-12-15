"""CMS write services: structure, lessons, translations and the publication workflow (FR-020–FR-024).

Every function checks the actor's permission codes itself (default deny), validates business rules on the server and
records a WorkflowTransition plus an audit event. Views only translate HTTP to these calls.

Workflow per translation (FR-022, CONTENT_LOCALIZATION §3):
    DRAFT --submit--> IN_REVIEW --approve--> APPROVED --publish--> PUBLISHED --unpublish/superseded--> ARCHIVED
    IN_REVIEW/APPROVED --request_changes (reviewer) / withdraw (editor)--> DRAFT
    ARCHIVED (previously published) --rollback--> PUBLISHED
Rules: reviewer ≠ author and ≠ last editor (AC2-2); only HEAD_TEACHER publishes; outdated translations cannot be
approved or published (AC2-3); published revisions are immutable, corrections create a new version (FR-024).
"""

import hashlib
import json
from collections.abc import Iterable
from typing import Any

from django.db import transaction
from django.db.models import Max, Model
from django.utils import timezone

from ustozjon.core import services as core
from ustozjon.core.errors import ProblemError

from . import lesson_types, richtext
from .models import (
    LOCALES,
    Course,
    Lesson,
    LessonTranslation,
    LessonVersion,
    MediaAsset,
    Module,
    NodeStatus,
    StructureNode,
    Subject,
    Topic,
    TopicPrerequisite,
    TranslationStatus,
    WorkflowTransition,
)

MAX_TITLE = 200
MAX_DESCRIPTION = 2000

# kind -> (model, parent model, parent field)
STRUCTURE: dict[str, tuple[Any, Any, str | None]] = {
    "subject": (Subject, None, None),
    "course": (Course, Subject, "subject"),
    "module": (Module, Course, "course"),
    "topic": (Topic, Module, "module"),
}
PENDING = (TranslationStatus.DRAFT, TranslationStatus.IN_REVIEW, TranslationStatus.APPROVED)


# ---------------------------------------------------------------- helpers


def require(actor: Any, code: str) -> None:
    if code not in actor.permission_codes():
        raise ProblemError("permission_denied", status_code=403)


def has(actor: Any, code: str) -> bool:
    return code in actor.permission_codes()


def kind_of(node: Model) -> str:
    for kind, (model, _, _) in STRUCTURE.items():
        if isinstance(node, model):
            return kind
    raise ValueError(type(node).__name__)


def _record(
    actor: Any,
    action: str,
    *,
    object_type: str,
    obj: Any,
    from_status: str = "",
    to_status: str = "",
    lesson: Lesson | None = None,
    locale: str = "",
    version_no: int | None = None,
    comment: str = "",
    request: Any = None,
) -> None:
    WorkflowTransition.objects.create(
        object_type=object_type,
        object_id=obj.public_id,
        lesson=lesson,
        locale=locale,
        version_no=version_no,
        action=action,
        from_status=from_status,
        to_status=to_status,
        actor=actor,
        comment=comment,
    )
    core.audit(
        f"cms.{object_type}.{action}",
        actor=actor,
        actor_role=",".join(sorted(actor.role_codes())),
        obj=obj,
        request=request,
        diff={k: v for k, v in {"from": from_status, "to": to_status, "locale": locale}.items() if v},
    )


def content_hash(title: str, body: Any) -> str:
    return hashlib.sha256(json.dumps({"t": title, "b": body}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def clean_translations(value: Any, *, partial_base: dict[str, Any] | None = None) -> dict[str, Any]:
    """Validate structure labels: {"uz": {"title", "description"}, "ru": {...}}; at least one title."""
    if not isinstance(value, dict) or set(value) - set(LOCALES):
        raise ProblemError("validation_error")
    result: dict[str, Any] = dict(partial_base or {})
    for locale, entry in value.items():
        if entry is None:
            result.pop(locale, None)
            continue
        if not isinstance(entry, dict) or set(entry) - {"title", "description"}:
            raise ProblemError("validation_error")
        title = str(entry.get("title") or "").strip()
        description = str(entry.get("description") or "").strip()
        if len(title) > MAX_TITLE or len(description) > MAX_DESCRIPTION:
            raise ProblemError("validation_error")
        if not title and not description:
            result.pop(locale, None)
            continue
        if not title:
            raise ProblemError("title_required")
        result[locale] = {"title": title, "description": description}
    if not result:
        raise ProblemError("title_required")
    return result


def _next_sort(qs: Any) -> int:
    return int(qs.aggregate(m=Max("sort"))["m"] or 0) + 10


def parent_of(node: StructureNode) -> StructureNode | None:
    _, _, field = STRUCTURE[kind_of(node)]
    return getattr(node, field) if field else None


def ancestors_published(node: StructureNode) -> bool:
    current: StructureNode | None = node
    while current is not None:
        if current.status != NodeStatus.PUBLISHED:
            return False
        current = parent_of(current)
    return True


def _children_qs(kind: str, parent: StructureNode | None) -> Any:
    model, _, field = STRUCTURE[kind]
    return model.objects.filter(**({field: parent} if field else {}))


# ---------------------------------------------------------------- structure


def create_node(
    actor: Any, kind: str, *, parent: StructureNode | None, translations: Any, request: Any = None, **extra: Any
) -> StructureNode:
    require(actor, "cms.structure.manage")
    model, parent_model, field = STRUCTURE[kind]
    if parent_model is not None:
        if not isinstance(parent, parent_model):
            raise ProblemError("validation_error")
        if parent.status == NodeStatus.ARCHIVED:
            raise ProblemError("parent_archived", status_code=409)
    with transaction.atomic():
        node = model(
            translations=clean_translations(translations),
            created_by=actor,
            sort=_next_sort(_children_qs(kind, parent)),
            **({field: parent} if field else {}),
            **extra,
        )
        node.save()
        _record(actor, "created", object_type=kind, obj=node, to_status=node.status, request=request)
    return node


def update_node(
    actor: Any, node: StructureNode, *, translations: Any = None, request: Any = None, **extra: Any
) -> None:
    require(actor, "cms.structure.manage")
    if node.status == NodeStatus.ARCHIVED:
        raise ProblemError("archived", status_code=409)
    with transaction.atomic():
        if translations is not None:
            node.translations = clean_translations(translations, partial_base=node.translations)
        for key, value in extra.items():
            setattr(node, key, value)
        node.save()
        _record(actor, "updated", object_type=kind_of(node), obj=node, request=request)


NODE_ACTIONS = {
    # action: (permission, allowed from, to)
    "publish": ("cms.structure.publish", {NodeStatus.DRAFT}, NodeStatus.PUBLISHED),
    "unpublish": ("cms.structure.publish", {NodeStatus.PUBLISHED}, NodeStatus.DRAFT),
    "archive": ("cms.structure.publish", {NodeStatus.DRAFT, NodeStatus.PUBLISHED}, NodeStatus.ARCHIVED),
    "restore": ("cms.structure.manage", {NodeStatus.ARCHIVED}, NodeStatus.DRAFT),
}


def node_action(actor: Any, node: StructureNode, action: str, *, request: Any = None) -> None:
    if action not in NODE_ACTIONS:
        raise ProblemError("not_found", status_code=404)
    permission, allowed_from, to_status = NODE_ACTIONS[action]
    require(actor, permission)
    with transaction.atomic():
        node = type(node)._default_manager.select_for_update().get(pk=node.pk)
        if node.status not in allowed_from:
            raise ProblemError("invalid_transition", status_code=409)
        if action == "publish" and not any(node.title(locale) for locale in LOCALES):
            raise ProblemError("title_required")
        from_status = node.status
        node.status = to_status
        now = timezone.now()
        if action == "publish":
            node.published_at = node.published_at or now
        node.archived_at = now if to_status == NodeStatus.ARCHIVED else None
        node.save(update_fields=["status", "published_at", "archived_at", "updated_at"])
        _record(
            actor, action, object_type=kind_of(node), obj=node, from_status=from_status, to_status=to_status,
            request=request,
        )  # fmt: skip


def reorder(actor: Any, items: list[Any], ordered_ids: list[str], *, permission: str, request: Any = None) -> None:
    """Set sort order of siblings. `items` are all siblings; `ordered_ids` must be a permutation of their ids."""
    require(actor, permission)
    by_id = {str(item.public_id): item for item in items}
    if sorted(by_id) != sorted(ordered_ids) or len(set(ordered_ids)) != len(ordered_ids):
        raise ProblemError("validation_error")
    with transaction.atomic():
        for index, public_id in enumerate(ordered_ids):
            item = by_id[public_id]
            if item.sort != (index + 1) * 10:
                item.sort = (index + 1) * 10
                item.save(update_fields=["sort", "updated_at"])
        if items:
            first = items[0]
            object_type = "lesson" if isinstance(first, Lesson) else kind_of(first)
            core.audit(f"cms.{object_type}.reordered", actor=actor, obj=first, request=request)


# ---------------------------------------------------------------- prerequisites (authored data; enforced in Phase 3)


def _course_of_topic(topic: Topic) -> int:
    return topic.module.course_id


def add_prerequisite(actor: Any, topic: Topic, requires: Topic, *, request: Any = None) -> TopicPrerequisite:
    require(actor, "cms.structure.manage")
    if topic.pk == requires.pk or _course_of_topic(topic) != _course_of_topic(requires):
        raise ProblemError("validation_error")
    with transaction.atomic():
        edges: dict[int, set[int]] = {}
        course_id = _course_of_topic(topic)
        for t_id, r_id in TopicPrerequisite.objects.filter(topic__module__course_id=course_id).values_list(
            "topic_id", "requires_id"
        ):
            edges.setdefault(t_id, set()).add(r_id)
        # Adding topic -> requires closes a cycle if `topic` is reachable from `requires`.
        stack, seen = [requires.pk], set()
        while stack:
            current = stack.pop()
            if current == topic.pk:
                raise ProblemError("prerequisite_cycle", status_code=409)
            if current in seen:
                continue
            seen.add(current)
            stack.extend(edges.get(current, ()))
        prerequisite, created = TopicPrerequisite.objects.get_or_create(
            topic=topic, requires=requires, defaults={"created_by": actor}
        )
        if created:
            _record(actor, "prerequisite_added", object_type="topic", obj=topic, comment=str(requires.public_id))
    return prerequisite


def remove_prerequisite(actor: Any, prerequisite: TopicPrerequisite, *, request: Any = None) -> None:
    require(actor, "cms.structure.manage")
    with transaction.atomic():
        topic, requires_id = prerequisite.topic, str(prerequisite.requires.public_id)
        prerequisite.delete()
        _record(actor, "prerequisite_removed", object_type="topic", obj=topic, comment=requires_id, request=request)


# ---------------------------------------------------------------- lessons and translations


def _clean_body(body: Any) -> tuple[Any, list[MediaAsset]]:
    try:
        asset_ids = richtext.validate_document(body)
    except richtext.DocumentError as exc:
        raise ProblemError("invalid_document", extensions={"path": exc.path, "reason": exc.code}) from None
    assets = list(MediaAsset.objects.filter(public_id__in=asset_ids))
    if len(assets) != len(asset_ids):
        raise ProblemError("invalid_document", extensions={"path": "$", "reason": "unknown_image"})
    return body, assets


def _clean_title(title: Any) -> str:
    value = str(title or "").strip()
    if not value:
        raise ProblemError("title_required")
    if len(value) > MAX_TITLE:
        raise ProblemError("validation_error")
    return value


def latest_version(lesson: Lesson) -> LessonVersion:
    version = lesson.versions.order_by("-version_no").first()
    if version is None:  # every lesson is created with version 1
        raise ProblemError("not_found", status_code=404)
    return version


def source_translation(translation: LessonTranslation) -> LessonTranslation | None:
    if translation.locale == translation.lesson.source_locale:
        return None
    return translation.version.translations.filter(locale=translation.lesson.source_locale).first()


def is_outdated(translation: LessonTranslation) -> bool:
    """A non-source translation is OUTDATED when the source text changed after it was translated (AC2-3)."""
    source = source_translation(translation)
    return source is not None and translation.source_hash != source.content_hash


def _ensure_editable_lesson(lesson: Lesson) -> None:
    if lesson.archived_at is not None:
        raise ProblemError("archived", status_code=409)


def create_lesson(
    actor: Any,
    topic: Topic,
    *,
    lesson_type: str,
    source_locale: str,
    title: Any,
    body: Any,
    required_for_completion: bool = True,
    request: Any = None,
) -> Lesson:
    require(actor, "cms.content.edit")
    if not lesson_types.can_create(lesson_type):
        raise ProblemError("lesson_type_unavailable", status_code=409)
    if source_locale not in LOCALES:
        raise ProblemError("validation_error")
    if topic.status == NodeStatus.ARCHIVED:
        raise ProblemError("parent_archived", status_code=409)
    clean_title = _clean_title(title)
    clean_body, assets = _clean_body(body if body is not None else richtext.EMPTY_DOCUMENT)
    with transaction.atomic():
        lesson = Lesson.objects.create(
            topic=topic,
            lesson_type=lesson_type,
            source_locale=source_locale,
            # A planned placeholder is never required: it must not block completion (FR-047).
            required_for_completion=required_for_completion and lesson_types.REGISTRY[lesson_type].implemented,
            sort=_next_sort(topic.lessons.all()),
            created_by=actor,
        )
        version = LessonVersion.objects.create(lesson=lesson, version_no=1, created_by=actor)
        translation = LessonTranslation.objects.create(
            version=version,
            lesson=lesson,
            locale=source_locale,
            title=clean_title,
            body=clean_body,
            content_hash=content_hash(clean_title, clean_body),
            author=actor,
            last_edited_by=actor,
        )
        translation.media.set(assets)
        _record(actor, "created", object_type="lesson", obj=lesson, lesson=lesson, version_no=1, request=request)
        _record(
            actor, "created", object_type="translation", obj=translation, lesson=lesson, locale=source_locale,
            version_no=1, to_status=translation.status, request=request,
        )  # fmt: skip
    return lesson


def update_lesson(actor: Any, lesson: Lesson, *, request: Any = None, **fields: Any) -> None:
    require(actor, "cms.content.edit")
    _ensure_editable_lesson(lesson)
    allowed = {"required_for_completion", "source_locale"}
    if set(fields) - allowed:
        raise ProblemError("validation_error")
    if "source_locale" in fields:
        if fields["source_locale"] not in LOCALES:
            raise ProblemError("validation_error")
        if lesson.translations.filter(published_at__isnull=False).exists():
            raise ProblemError("source_locale_locked", status_code=409)
    if fields.get("required_for_completion") and not lesson_types.REGISTRY[lesson.lesson_type].implemented:
        raise ProblemError("lesson_type_unavailable", status_code=409)
    with transaction.atomic():
        for key, value in fields.items():
            setattr(lesson, key, value)
        lesson.save()
        _record(actor, "updated", object_type="lesson", obj=lesson, lesson=lesson, request=request)


def add_translation(actor: Any, lesson: Lesson, *, locale: str, title: Any, body: Any, request: Any = None) -> Any:
    require(actor, "cms.content.edit")
    _ensure_editable_lesson(lesson)
    if locale not in LOCALES:
        raise ProblemError("validation_error")
    clean_title = _clean_title(title)
    clean_body, assets = _clean_body(body if body is not None else richtext.EMPTY_DOCUMENT)
    with transaction.atomic():
        version = latest_version(lesson)
        if version.translations.filter(locale=locale).exists():
            raise ProblemError("translation_exists", status_code=409)
        source = version.translations.filter(locale=lesson.source_locale).first()
        translation = LessonTranslation.objects.create(
            version=version,
            lesson=lesson,
            locale=locale,
            title=clean_title,
            body=clean_body,
            content_hash=content_hash(clean_title, clean_body),
            source_hash=source.content_hash if (source and locale != lesson.source_locale) else "",
            author=actor,
            last_edited_by=actor,
        )
        translation.media.set(assets)
        _record(
            actor, "created", object_type="translation", obj=translation, lesson=lesson, locale=locale,
            version_no=version.version_no, to_status=translation.status, request=request,
        )  # fmt: skip
    return translation


def edit_translation(
    actor: Any, translation: LessonTranslation, *, title: Any, body: Any, revision: Any, request: Any = None
) -> LessonTranslation:
    require(actor, "cms.content.edit")
    with transaction.atomic():
        translation = (
            LessonTranslation.objects.select_for_update().select_related("lesson", "version").get(pk=translation.pk)
        )
        _ensure_editable_lesson(translation.lesson)
        if translation.status != TranslationStatus.DRAFT:
            raise ProblemError("not_editable", status_code=409)
        if translation.version_id != latest_version(translation.lesson).pk:
            raise ProblemError("not_editable", status_code=409)
        if str(revision) != str(translation.edit_revision):
            raise ProblemError("edit_conflict", status_code=409)
        clean_title = _clean_title(title)
        clean_body, assets = _clean_body(body)
        translation.title = clean_title
        translation.body = clean_body
        translation.content_hash = content_hash(clean_title, clean_body)
        source = source_translation(translation)
        if source is not None:
            # The editor saw the current source text side by side: this translation is now based on it.
            translation.source_hash = source.content_hash
        translation.last_edited_by = actor
        translation.edit_revision += 1
        translation.save()
        translation.media.set(assets)
        core.audit("cms.translation.edited", actor=actor, obj=translation, request=request)
    return translation


TRANSLATION_ACTIONS = ("submit", "withdraw", "approve", "request_changes", "publish", "unpublish", "rollback")


def translation_action(
    actor: Any, translation: LessonTranslation, action: str, *, comment: str = "", request: Any = None
) -> LessonTranslation:
    if action not in TRANSLATION_ACTIONS:
        raise ProblemError("not_found", status_code=404)
    comment = (comment or "").strip()[:1000]
    with transaction.atomic():
        lesson = Lesson.objects.select_for_update().get(pk=translation.lesson_id)
        translation = LessonTranslation.objects.select_related("version", "lesson").get(pk=translation.pk)
        _ensure_editable_lesson(lesson)
        handler = globals()[f"_do_{action}"]
        from_status = translation.status
        handler(actor, lesson, translation, comment)
        _record(
            actor, action, object_type="translation", obj=translation, lesson=lesson, locale=translation.locale,
            version_no=translation.version.version_no, from_status=from_status, to_status=translation.status,
            comment=comment, request=request,
        )  # fmt: skip
    return translation


def _is_latest(translation: LessonTranslation) -> bool:
    return translation.version_id == latest_version(translation.lesson).pk


def _expect(translation: LessonTranslation, *statuses: str) -> None:
    if translation.status not in statuses:
        raise ProblemError("invalid_transition", status_code=409)


def _set_status(translation: LessonTranslation, status: str, **fields: Any) -> None:
    translation.status = status
    for key, value in fields.items():
        setattr(translation, key, value)
    translation.save(update_fields=["status", *fields, "updated_at"])


def _do_submit(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    require(actor, "cms.content.edit")
    _expect(tr, TranslationStatus.DRAFT)
    if not _is_latest(tr):
        raise ProblemError("not_editable", status_code=409)
    if not lesson_types.REGISTRY[lesson.lesson_type].implemented:
        raise ProblemError("lesson_type_unavailable", status_code=409)
    if not richtext.plain_text(tr.body):
        raise ProblemError("body_required")
    if tr.locale != lesson.source_locale and source_translation(tr) is None:
        raise ProblemError("source_missing", status_code=409)
    if is_outdated(tr):
        raise ProblemError("translation_outdated", status_code=409)
    _set_status(tr, TranslationStatus.IN_REVIEW, submitted_at=timezone.now(), review_comment="")


def _do_withdraw(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    require(actor, "cms.content.edit")
    _expect(tr, TranslationStatus.IN_REVIEW, TranslationStatus.APPROVED)
    _set_status(tr, TranslationStatus.DRAFT, reviewer=None, approved_at=None)


def _do_approve(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    require(actor, "cms.content.review")
    _expect(tr, TranslationStatus.IN_REVIEW)
    if actor.pk in (tr.author_id, tr.last_edited_by_id):
        raise ProblemError("reviewer_is_author", status_code=403)
    if is_outdated(tr):
        raise ProblemError("translation_outdated", status_code=409)
    _set_status(tr, TranslationStatus.APPROVED, reviewer=actor, approved_at=timezone.now(), review_comment=comment)


def _do_request_changes(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    require(actor, "cms.content.review")
    _expect(tr, TranslationStatus.IN_REVIEW, TranslationStatus.APPROVED)
    if not comment:
        raise ProblemError("comment_required")
    _set_status(tr, TranslationStatus.DRAFT, reviewer=None, approved_at=None, review_comment=comment)


def _do_publish(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    require(actor, "cms.content.publish")
    _expect(tr, TranslationStatus.APPROVED)
    if not _is_latest(tr):
        raise ProblemError("not_editable", status_code=409)
    if not lesson_types.is_deliverable(lesson.lesson_type):
        raise ProblemError("lesson_type_unavailable", status_code=409)
    # Invariant: an independent human review happened (AC2-2; AI_POLICY: AI-assisted drafts need human review).
    if tr.reviewer_id is None or tr.reviewer_id in (tr.author_id, tr.last_edited_by_id):
        raise ProblemError("review_required", status_code=409)
    if is_outdated(tr):
        raise ProblemError("translation_outdated", status_code=409)
    now = timezone.now()
    for live in LessonTranslation.objects.filter(lesson=lesson, locale=tr.locale, status=TranslationStatus.PUBLISHED):
        _set_status(live, TranslationStatus.ARCHIVED, archived_at=now)
        _record(
            actor, "superseded", object_type="translation", obj=live, lesson=lesson, locale=live.locale,
            version_no=live.version.version_no, from_status=TranslationStatus.PUBLISHED,
            to_status=TranslationStatus.ARCHIVED,
        )  # fmt: skip
    _set_status(tr, TranslationStatus.PUBLISHED, published_at=now, publisher=actor)


def _do_unpublish(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    require(actor, "cms.content.publish")
    _expect(tr, TranslationStatus.PUBLISHED)
    _set_status(tr, TranslationStatus.ARCHIVED, archived_at=timezone.now())


def _do_rollback(actor: Any, lesson: Lesson, tr: LessonTranslation, comment: str) -> None:
    """Make a previously published (immutable, already reviewed) revision live again."""
    require(actor, "cms.content.publish")
    _expect(tr, TranslationStatus.ARCHIVED)
    if tr.published_at is None:
        raise ProblemError("invalid_transition", status_code=409)
    if not lesson_types.is_deliverable(lesson.lesson_type):
        raise ProblemError("lesson_type_unavailable", status_code=409)
    now = timezone.now()
    for live in LessonTranslation.objects.filter(lesson=lesson, locale=tr.locale, status=TranslationStatus.PUBLISHED):
        _set_status(live, TranslationStatus.ARCHIVED, archived_at=now)
        _record(
            actor, "superseded", object_type="translation", obj=live, lesson=lesson, locale=live.locale,
            version_no=live.version.version_no, from_status=TranslationStatus.PUBLISHED,
            to_status=TranslationStatus.ARCHIVED,
        )  # fmt: skip
    _set_status(tr, TranslationStatus.PUBLISHED, archived_at=None)


def new_version(
    actor: Any, lesson: Lesson, *, restore_from: LessonVersion | None = None, changelog: str = "", request: Any = None
) -> LessonVersion:
    """Start a new draft version from the latest (or a restored older) version (FR-024 restore-as-new-draft).

    All texts of the base version are copied as DRAFT, so unfinished work is carried over; unfinished rows of the
    previous version are then archived (superseded). Live revisions stay live until the new version's
    translations are published.
    """
    require(actor, "cms.content.edit")
    with transaction.atomic():
        lesson = Lesson.objects.select_for_update().get(pk=lesson.pk)
        _ensure_editable_lesson(lesson)
        current = latest_version(lesson)
        base = restore_from or current
        if base.lesson_id != lesson.pk:
            raise ProblemError("validation_error")
        # A new version is needed only to change frozen (published) text; unpublished drafts are edited in place.
        if restore_from is None and not current.translations.filter(published_at__isnull=False).exists():
            raise ProblemError("draft_exists", status_code=409)
        version = LessonVersion.objects.create(
            lesson=lesson,
            version_no=current.version_no + 1,
            created_by=actor,
            changelog=(changelog or "").strip()[:300],
            restored_from=restore_from,
        )
        now = timezone.now()
        for old in current.translations.filter(status__in=PENDING):
            _set_status(old, TranslationStatus.ARCHIVED, archived_at=now)
        source_hashes: dict[str, str] = {}
        copies: list[tuple[LessonTranslation, list[MediaAsset]]] = []
        for original in base.translations.order_by("locale"):
            copy = LessonTranslation(
                version=version,
                lesson=lesson,
                locale=original.locale,
                title=original.title,
                body=original.body,
                content_hash=original.content_hash,
                source_hash=original.source_hash,
                ai_assisted=original.ai_assisted,
                # Authorship follows the text, not the person who opened the new version, so the
                # reviewer ≠ author rule still applies to the people who wrote it.
                author_id=original.author_id,
                last_edited_by_id=original.last_edited_by_id,
            )
            copy.save()
            copies.append((copy, list(original.media.all())))
            source_hashes[original.locale] = original.content_hash
        for copy, assets in copies:
            copy.media.set(assets)
        _record(
            actor, "restored" if restore_from else "new_version", object_type="lesson", obj=lesson, lesson=lesson,
            version_no=version.version_no, comment=f"from v{base.version_no}", request=request,
        )  # fmt: skip
    return version


def archive_lesson(actor: Any, lesson: Lesson, *, request: Any = None) -> None:
    require(actor, "cms.content.publish")
    with transaction.atomic():
        lesson = Lesson.objects.select_for_update().get(pk=lesson.pk)
        _ensure_editable_lesson(lesson)
        now = timezone.now()
        for tr in lesson.translations.filter(status__in=[*PENDING, TranslationStatus.PUBLISHED]):
            _set_status(tr, TranslationStatus.ARCHIVED, archived_at=now)
        lesson.archived_at = now
        lesson.save(update_fields=["archived_at", "updated_at"])
        _record(
            actor, "archive", object_type="lesson", obj=lesson, lesson=lesson, to_status="ARCHIVED", request=request
        )


def unarchive_lesson(actor: Any, lesson: Lesson, *, request: Any = None) -> None:
    """Bring an archived lesson back as editable. Nothing becomes live: revisions must be rolled back/published."""
    require(actor, "cms.content.publish")
    with transaction.atomic():
        if lesson.archived_at is None:
            raise ProblemError("invalid_transition", status_code=409)
        lesson.archived_at = None
        lesson.save(update_fields=["archived_at", "updated_at"])
        _record(actor, "restore", object_type="lesson", obj=lesson, lesson=lesson, request=request)


def allowed_actions(actor: Any, translation: LessonTranslation) -> list[str]:
    """Actions the UI may offer. The server re-checks everything on submit."""
    if translation.lesson.archived_at is not None:
        return []
    perms = actor.permission_codes()
    latest = _is_latest(translation)
    implemented = lesson_types.REGISTRY[translation.lesson.lesson_type].implemented
    status = translation.status
    actions: list[str] = []
    if "cms.content.edit" in perms:
        if status == TranslationStatus.DRAFT and latest:
            actions.append("edit")
            if implemented:
                actions.append("submit")
        if status in (TranslationStatus.IN_REVIEW, TranslationStatus.APPROVED):
            actions.append("withdraw")
    if "cms.content.review" in perms and status == TranslationStatus.IN_REVIEW:
        if actor.pk not in (translation.author_id, translation.last_edited_by_id):
            actions.append("approve")
        actions.append("request_changes")
    if "cms.content.review" in perms and status == TranslationStatus.APPROVED:
        actions.append("request_changes")
    if "cms.content.publish" in perms:
        if status == TranslationStatus.APPROVED and latest and implemented:
            actions.append("publish")
        if status == TranslationStatus.PUBLISHED:
            actions.append("unpublish")
        if status == TranslationStatus.ARCHIVED and translation.published_at is not None and implemented:
            actions.append("rollback")
    return actions


def lessons_in(topic: Topic) -> Iterable[Lesson]:
    return topic.lessons.all()
