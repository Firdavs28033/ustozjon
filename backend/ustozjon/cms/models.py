"""Course content (PRD §4.2, ADR-0003, ADR-0011). Hierarchy Subject → Course → Module → Topic → Lesson (OD-24).

- Structure nodes (subject/course/module/topic) carry short per-locale labels in `translations` and a simple
  publication status. They are not versioned: their only text is titles and short descriptions.
- Lessons are versioned: Lesson → LessonVersion → LessonTranslation (one row per locale) with its own workflow
  DRAFT → IN_REVIEW → APPROVED → PUBLISHED → ARCHIVED. A translation that has ever been published is immutable
  except for its status (rollback/unpublish); corrections create a new version.
- Lesson bodies are structured JSON documents validated by `richtext.validate_document` (no stored HTML).
"""

from typing import Any, ClassVar

from django.conf import settings
from django.db import models

from ustozjon.core.models import AppendOnlyModel, PublicIdModel, TimeStampedModel


class Locale(models.TextChoices):
    UZ = "uz"
    RU = "ru"


LOCALES = tuple(Locale.values)


class NodeStatus(models.TextChoices):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class StructureNode(PublicIdModel):
    """Shared fields of subject, course, module and topic."""

    sort = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=NodeStatus.choices, default=NodeStatus.DRAFT)
    # {"uz": {"title": "...", "description": "..."}, "ru": {...}} — validated by the service layer.
    translations = models.JSONField(default=dict)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def title(self, locale: str) -> str | None:
        entry = self.translations.get(locale) or {}
        return entry.get("title") or None


class Subject(StructureNode):
    """Root of the hierarchy. Configurable data (FR-028); MVP subjects only after OD-01 verification (OD-25)."""

    code = models.SlugField(max_length=64, unique=True)
    is_exam_subject = models.BooleanField(default=False)
    exam_spec_ref = models.CharField(max_length=300, blank=True)

    class Meta:
        db_table = "cms_subject"
        ordering = ["sort", "id"]


class Course(StructureNode):
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="courses")
    target_grade = models.PositiveSmallIntegerField(null=True, blank=True)

    class Meta:
        db_table = "cms_course"
        ordering = ["sort", "id"]


class Module(StructureNode):
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="modules")

    class Meta:
        db_table = "cms_module"
        ordering = ["sort", "id"]


class Topic(StructureNode):
    module = models.ForeignKey(Module, on_delete=models.PROTECT, related_name="topics")

    class Meta:
        db_table = "cms_topic"
        ordering = ["sort", "id"]


class TopicPrerequisite(TimeStampedModel):
    """Authored prerequisite: `topic` should be learned after `requires`. Same course; cycles rejected.
    Enforcement for students belongs to the learning engine (Phase 3)."""

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="prerequisites")
    requires = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="required_by")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "cms_topic_prerequisite"
        constraints = [
            models.UniqueConstraint(fields=["topic", "requires"], name="cms_prerequisite_unique"),
            models.CheckConstraint(condition=~models.Q(topic=models.F("requires")), name="cms_prerequisite_not_self"),
        ]


class Lesson(PublicIdModel):
    topic = models.ForeignKey(Topic, on_delete=models.PROTECT, related_name="lessons")
    lesson_type = models.CharField(max_length=32)  # code from lesson_types.REGISTRY, validated in services
    sort = models.PositiveIntegerField(default=0)
    source_locale = models.CharField(max_length=8, choices=Locale.choices, default=Locale.UZ)
    required_for_completion = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "cms_lesson"
        ordering = ["sort", "id"]


class LessonVersion(TimeStampedModel):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="versions")
    version_no = models.PositiveIntegerField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    changelog = models.CharField(max_length=300, blank=True)
    restored_from = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    content_schema_version = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "cms_lesson_version"
        ordering = ["version_no"]
        constraints = [models.UniqueConstraint(fields=["lesson", "version_no"], name="cms_lesson_version_unique")]


class TranslationStatus(models.TextChoices):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class FrozenRevisionError(Exception):
    """A translation that has been published may only change its status."""


class LessonTranslation(PublicIdModel):
    version = models.ForeignKey(LessonVersion, on_delete=models.CASCADE, related_name="translations")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="translations")  # denormalized
    locale = models.CharField(max_length=8, choices=Locale.choices)
    title = models.CharField(max_length=200)
    body = models.JSONField(default=dict)
    status = models.CharField(max_length=16, choices=TranslationStatus.choices, default=TranslationStatus.DRAFT)
    content_hash = models.CharField(max_length=64)
    # Non-source locales: content_hash of the source-locale translation this text was translated from (OUTDATED
    # when it differs from the current source; ADR-0003, AC2-3).
    source_hash = models.CharField(max_length=64, blank=True)
    edit_revision = models.PositiveIntegerField(default=1)  # optimistic concurrency for simultaneous editors
    ai_assisted = models.BooleanField(default=False)  # AI_POLICY: marker kept in history, review mandatory
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    last_edited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    publisher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="+"
    )
    review_comment = models.CharField(max_length=1000, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)  # first publication; set once
    archived_at = models.DateTimeField(null=True, blank=True)
    media = models.ManyToManyField("MediaAsset", blank=True, related_name="translations")  # type: ignore[var-annotated]

    STATUS_ONLY_FIELDS: ClassVar[frozenset[str]] = frozenset({"status", "archived_at", "updated_at"})

    class Meta:
        db_table = "cms_lesson_translation"
        constraints = [
            models.UniqueConstraint(fields=["version", "locale"], name="cms_translation_unique_locale"),
            # At most one live (PUBLISHED) revision per lesson and locale.
            models.UniqueConstraint(
                fields=["lesson", "locale"],
                condition=models.Q(status="PUBLISHED"),
                name="cms_translation_one_published",
            ),
        ]
        indexes = [models.Index(fields=["lesson", "locale", "status"])]

    @classmethod
    def from_db(cls, db: Any, field_names: Any, values: Any) -> "LessonTranslation":
        instance = super().from_db(db, field_names, values)
        instance._was_published = instance.published_at is not None  # type: ignore[attr-defined]
        return instance

    def save(self, *args: Any, **kwargs: Any) -> None:
        if getattr(self, "_was_published", False):
            update_fields = kwargs.get("update_fields")
            if not update_fields or not set(update_fields) <= self.STATUS_ONLY_FIELDS:
                raise FrozenRevisionError("published revisions are immutable")
        super().save(*args, **kwargs)
        if self.published_at is not None:
            self._was_published = True

    def delete(self, *args: Any, **kwargs: Any) -> Any:
        if self.published_at is not None:
            raise FrozenRevisionError("published revisions cannot be deleted")
        return super().delete(*args, **kwargs)


class WorkflowTransition(AppendOnlyModel):
    """Append-only publication history (CONTENT_POLICY §3). Mirrors the audit log with content-specific fields."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    object_type = models.CharField(max_length=32)  # subject | course | module | topic | lesson | translation
    object_id = models.UUIDField(db_index=True)
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, null=True, blank=True, related_name="transitions")
    locale = models.CharField(max_length=8, blank=True)
    version_no = models.PositiveIntegerField(null=True, blank=True)
    action = models.CharField(max_length=32)
    from_status = models.CharField(max_length=16, blank=True)
    to_status = models.CharField(max_length=16, blank=True)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    comment = models.CharField(max_length=1000, blank=True)

    class Meta:
        db_table = "cms_workflow_transition"
        ordering = ["id"]


class MediaAsset(PublicIdModel):
    """Studio image (F-17). Stored only after validation and re-encoding; served through authorized endpoints."""

    class Kind(models.TextChoices):
        IMAGE = "IMAGE"

    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.IMAGE)
    storage_key = models.CharField(max_length=200, unique=True)
    mime = models.CharField(max_length=64)
    size = models.PositiveIntegerField()
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")

    class Meta:
        db_table = "cms_media_asset"
