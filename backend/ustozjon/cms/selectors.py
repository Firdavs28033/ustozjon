"""CMS read side. Student selectors return only published, deliverable content in the requested locale (AC2-4)."""

from typing import Any

from django.db.models import Prefetch, QuerySet

from . import lesson_types
from .models import (
    LOCALES,
    Course,
    Lesson,
    LessonTranslation,
    MediaAsset,
    Module,
    NodeStatus,
    Subject,
    Topic,
    TranslationStatus,
)

PUBLISHED = NodeStatus.PUBLISHED

# ---------------------------------------------------------------- Studio


def studio_tree() -> list[dict[str, Any]]:
    """Whole hierarchy with statuses for Studio navigation (small data set: one school's curriculum)."""
    lessons = Lesson.objects.prefetch_related(
        Prefetch(
            "translations",
            queryset=LessonTranslation.objects.only("lesson_id", "locale", "status", "title", "version_id"),
        )
    ).order_by("sort", "id")
    topics = Topic.objects.prefetch_related(Prefetch("lessons", queryset=lessons)).order_by("sort", "id")
    modules = Module.objects.prefetch_related(Prefetch("topics", queryset=topics)).order_by("sort", "id")
    courses = Course.objects.prefetch_related(Prefetch("modules", queryset=modules)).order_by("sort", "id")
    subjects = Subject.objects.prefetch_related(Prefetch("courses", queryset=courses)).order_by("sort", "id")

    def node(n: Any, kind: str, children: list[dict[str, Any]] | None) -> dict[str, Any]:
        data = {
            "id": str(n.public_id),
            "kind": kind,
            "status": n.status,
            "translations": n.translations,
        }
        if children is not None:
            data["children"] = children
        return data

    return [
        node(
            s,
            "subject",
            [
                node(
                    c,
                    "course",
                    [
                        node(
                            m,
                            "module",
                            [
                                node(t, "topic", [lesson_summary(lesson) for lesson in t.lessons.all()])
                                for t in m.topics.all()
                            ],
                        )
                        for m in c.modules.all()
                    ],
                )
                for c in s.courses.all()
            ],
        )
        for s in subjects
    ]


def lesson_summary(lesson: Lesson) -> dict[str, Any]:
    """Per-locale state: the live revision (if any) and the newest working revision."""
    rows = sorted(lesson.translations.all(), key=lambda t: t.version_id)
    locales: dict[str, Any] = {}
    for locale in LOCALES:
        mine = [t for t in rows if t.locale == locale]
        live = next((t for t in mine if t.status == TranslationStatus.PUBLISHED), None)
        working = mine[-1] if mine else None
        shown = working or live
        locales[locale] = {
            "title": shown.title if shown is not None else None,
            "live": live is not None,
            "status": working.status if working else None,
        }
    return {
        "id": str(lesson.public_id),
        "kind": "lesson",
        "lesson_type": lesson.lesson_type,
        "archived": lesson.archived_at is not None,
        "locales": locales,
    }


def review_queue() -> QuerySet[LessonTranslation]:
    return (
        LessonTranslation.objects.filter(
            status__in=[TranslationStatus.IN_REVIEW, TranslationStatus.APPROVED], lesson__archived_at=None
        )
        .select_related("lesson", "version", "author", "last_edited_by")
        .order_by("submitted_at", "id")
    )


# ---------------------------------------------------------------- student (published only)


def _visible_subjects() -> QuerySet[Subject]:
    return Subject.objects.filter(status=PUBLISHED)


def visible_courses() -> QuerySet[Course]:
    return Course.objects.filter(status=PUBLISHED, subject__status=PUBLISHED).select_related("subject")


def visible_course(public_id: Any) -> Course | None:
    return visible_courses().filter(public_id=public_id).first()


def visible_lessons(topic: Topic, actor: Any = None) -> list[Lesson]:
    """Published topics' lessons that have at least one live revision and a deliverable type (FR-047)."""
    result = []
    for lesson in topic.lessons.filter(archived_at=None).order_by("sort", "id"):
        if not lesson_types.is_deliverable(lesson.lesson_type, actor):
            continue  # e.g. a planned VIDEO lesson: hidden, never blocks the rest of the topic
        if any(t.status == TranslationStatus.PUBLISHED for t in lesson.translations.all()):
            result.append(lesson)
    return result


def course_outline(course: Course, actor: Any = None) -> list[dict[str, Any]]:
    live = Prefetch(
        "translations",
        queryset=LessonTranslation.objects.filter(status=TranslationStatus.PUBLISHED).only(
            "lesson_id", "locale", "status", "title"
        ),
    )
    modules = (
        course.modules.filter(status=PUBLISHED)
        .prefetch_related(
            Prefetch(
                "topics",
                queryset=Topic.objects.filter(status=PUBLISHED)
                .prefetch_related(Prefetch("lessons", queryset=Lesson.objects.prefetch_related(live)))
                .order_by("sort", "id"),
            )
        )
        .order_by("sort", "id")
    )
    outline = []
    for module in modules:
        topics = []
        for topic in module.topics.all():
            lessons = [
                {
                    "lesson": lesson,
                    "live": {t.locale: t for t in lesson.translations.all() if t.status == TranslationStatus.PUBLISHED},
                }
                for lesson in visible_lessons(topic, actor)
            ]
            topics.append({"topic": topic, "lessons": lessons})
        outline.append({"module": module, "topics": topics})
    return outline


def visible_lesson(public_id: Any, actor: Any = None) -> Lesson | None:
    lesson = (
        Lesson.objects.select_related("topic__module__course__subject")
        .filter(
            public_id=public_id,
            archived_at=None,
            topic__status=PUBLISHED,
            topic__module__status=PUBLISHED,
            topic__module__course__status=PUBLISHED,
            topic__module__course__subject__status=PUBLISHED,
        )
        .first()
    )
    if lesson is None or not lesson_types.is_deliverable(lesson.lesson_type, actor):
        return None
    return lesson


def live_translation(lesson: Lesson, locale: str) -> LessonTranslation | None:
    return lesson.translations.filter(locale=locale, status=TranslationStatus.PUBLISHED).first()


def live_locales(lesson: Lesson) -> list[str]:
    return sorted(lesson.translations.filter(status=TranslationStatus.PUBLISHED).values_list("locale", flat=True))


def visible_media(public_id: Any, actor: Any = None) -> MediaAsset | None:
    """An image is visible to students only if a live revision of a visible lesson uses it."""
    asset = MediaAsset.objects.filter(public_id=public_id).first()
    if asset is None:
        return None
    live = LessonTranslation.objects.filter(media=asset, status=TranslationStatus.PUBLISHED).select_related("lesson")
    for translation in live:
        if visible_lesson(translation.lesson.public_id, actor) is not None:
            return asset
    return None
