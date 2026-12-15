"""CMS HTTP API. Studio endpoints: staff + TOTP MFA + `cms.content.read` + flag `studio`; writes are re-checked by
permission code in the service layer. Student endpoints: signed-in student + flag `learning_content`; only
published content in the requested locale, never a silent fallback (CONTENT_LOCALIZATION §3)."""

from typing import Any

from django.http import Http404, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ustozjon.core.errors import ProblemError
from ustozjon.identity.permissions import HasPermissionCode, IsStaffWithMfa, IsStudent
from ustozjon.platform.services import require_flag

from .. import media, selectors, services
from ..models import LOCALES, Lesson, LessonTranslation, LessonVersion, MediaAsset, Topic, TopicPrerequisite
from . import serializers as s

STUDIO: list[type[BasePermission]] = [IsStaffWithMfa, HasPermissionCode("cms.content.read")]
OBJ = {200: OpenApiTypes.OBJECT}


def _valid(serializer_class: Any, data: Any) -> dict[str, Any]:
    ser = serializer_class(data=data)
    ser.is_valid(raise_exception=True)
    return dict(ser.validated_data)


def _node_or_404(kind: str, public_id: Any) -> Any:
    model = services.STRUCTURE[kind][0]
    node = model.objects.filter(public_id=public_id).first()
    if node is None:
        raise Http404
    return node


def _lesson_or_404(public_id: Any) -> Lesson:
    lesson = Lesson.objects.select_related("topic__module__course__subject").filter(public_id=public_id).first()
    if lesson is None:
        raise Http404
    return lesson


def _translation_or_404(public_id: Any) -> LessonTranslation:
    tr = (
        LessonTranslation.objects.select_related(
            "lesson", "version", "author", "last_edited_by", "reviewer", "publisher"
        )
        .filter(public_id=public_id)
        .first()
    )
    if tr is None:
        raise Http404
    return tr


# ---------------------------------------------------------------- Studio: navigation


class StudioTreeView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        # Permission codes let the UI hide actions the user cannot take; the server re-checks every action.
        user: Any = request.user
        perms = sorted(code for code in user.permission_codes() if code.startswith("cms."))
        return Response({"results": selectors.studio_tree(), "permissions": perms})


class LessonTypeListView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        return Response({"results": s.lesson_types_out(request.user)})


class ReviewQueueView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        items = []
        for tr in selectors.review_queue()[:200]:
            data = s.translation_out(tr, actor=request.user, full=False)
            data["lesson_id"] = str(tr.lesson.public_id)
            items.append(data)
        return Response({"results": items})


# ---------------------------------------------------------------- Studio: structure


class NodeListView(APIView):
    permission_classes = STUDIO
    kind = ""

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        model, parent_model, field = services.STRUCTURE[self.kind]
        qs = model.objects.all().order_by("sort", "id")
        parent_id = request.query_params.get("parent")
        if parent_model is not None and parent_id:
            try:
                qs = qs.filter(**{f"{field}__public_id": parent_id})
            except Exception:  # noqa: BLE001 - malformed UUID
                raise Http404 from None
        return Response({"results": [s.node_out(n, actor=request.user) for n in qs[:500]]})

    @extend_schema(request=s.NodeCreateSerializer, responses={201: OpenApiTypes.OBJECT})
    @require_flag("studio")
    def post(self, request: Request) -> Response:
        services.require(request.user, "cms.structure.manage")
        d = _valid(s.NodeCreateSerializer, request.data)
        _, parent_model, _ = services.STRUCTURE[self.kind]
        parent = None
        if parent_model is not None:
            if not d.get("parent"):
                raise ProblemError("validation_error")
            parent = parent_model.objects.filter(public_id=d["parent"]).first()
            if parent is None:
                raise Http404
        extra: dict[str, Any] = {}
        if self.kind == "subject":
            if not d.get("code"):
                raise ProblemError("validation_error")
            if services.STRUCTURE["subject"][0].objects.filter(code=d["code"]).exists():
                raise ProblemError("code_taken", status_code=409)
            extra = {
                "code": d["code"],
                "is_exam_subject": d.get("is_exam_subject", False),
                "exam_spec_ref": d.get("exam_spec_ref", ""),
            }
        if self.kind == "course" and "target_grade" in d:
            extra["target_grade"] = d["target_grade"]
        node = services.create_node(
            request.user, self.kind, parent=parent, translations=d["translations"], request=request, **extra
        )
        return Response(s.node_out(node, actor=request.user), status=status.HTTP_201_CREATED)


class NodeDetailView(APIView):
    permission_classes = STUDIO
    kind = ""

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request, node_id: str) -> Response:
        return Response(s.node_out(_node_or_404(self.kind, node_id), actor=request.user))

    @extend_schema(request=s.NodeUpdateSerializer, responses=OBJ)
    @require_flag("studio")
    def patch(self, request: Request, node_id: str) -> Response:
        node = _node_or_404(self.kind, node_id)
        d = _valid(s.NodeUpdateSerializer, request.data)
        extra = {}
        if self.kind == "subject":
            extra = {k: d[k] for k in ("is_exam_subject", "exam_spec_ref") if k in d}
        if self.kind == "course" and "target_grade" in d:
            extra["target_grade"] = d["target_grade"]
        services.update_node(request.user, node, translations=d.get("translations"), request=request, **extra)
        node.refresh_from_db()
        return Response(s.node_out(node, actor=request.user))


class NodeActionView(APIView):
    permission_classes = STUDIO
    kind = ""

    @extend_schema(request=None, responses=OBJ)
    @require_flag("studio")
    def post(self, request: Request, node_id: str, action: str) -> Response:
        node = _node_or_404(self.kind, node_id)
        services.node_action(request.user, node, action, request=request)
        node.refresh_from_db()
        return Response(s.node_out(node, actor=request.user))


class NodeReorderView(APIView):
    permission_classes = STUDIO
    kind = ""

    @extend_schema(request=s.ReorderSerializer, responses=OBJ)
    @require_flag("studio")
    def post(self, request: Request) -> Response:
        services.require(request.user, "cms.structure.manage")
        d = _valid(s.ReorderSerializer, request.data)
        model, parent_model, field = services.STRUCTURE[self.kind]
        if parent_model is not None:
            parent = parent_model.objects.filter(public_id=d.get("parent")).first() if d.get("parent") else None
            if parent is None:
                raise Http404
            items = list(model.objects.filter(**{field: parent}))  # type: ignore[misc]
        else:
            items = list(model.objects.all())
        services.reorder(
            request.user, items, [str(i) for i in d["ids"]], permission="cms.structure.manage", request=request
        )
        return Response({"ok": True})


class TopicPrerequisiteListView(APIView):
    permission_classes = STUDIO

    @extend_schema(request=s.PrerequisiteSerializer, responses={201: OpenApiTypes.OBJECT})
    @require_flag("studio")
    def post(self, request: Request, node_id: str) -> Response:
        services.require(request.user, "cms.structure.manage")
        topic = _node_or_404("topic", node_id)
        d = _valid(s.PrerequisiteSerializer, request.data)
        requires = Topic.objects.filter(public_id=d["requires"]).first()
        if requires is None:
            raise Http404
        services.add_prerequisite(request.user, topic, requires, request=request)
        return Response(s.node_out(topic, actor=request.user), status=status.HTTP_201_CREATED)


class TopicPrerequisiteDetailView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses={204: None})
    @require_flag("studio")
    def delete(self, request: Request, node_id: str, requires_id: str) -> Response:
        services.require(request.user, "cms.structure.manage")
        prerequisite = TopicPrerequisite.objects.filter(
            topic__public_id=node_id, requires__public_id=requires_id
        ).first()
        if prerequisite is None:
            raise Http404
        services.remove_prerequisite(request.user, prerequisite, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------- Studio: lessons


class LessonListView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request) -> Response:
        topic = _node_or_404("topic", request.query_params.get("topic") or "00000000-0000-0000-0000-000000000000")
        lessons = topic.lessons.prefetch_related("translations").order_by("sort", "id")
        return Response({"results": [selectors.lesson_summary(lesson) for lesson in lessons]})

    @extend_schema(request=s.LessonCreateSerializer, responses={201: OpenApiTypes.OBJECT})
    @require_flag("studio")
    def post(self, request: Request) -> Response:
        services.require(request.user, "cms.content.edit")
        d = _valid(s.LessonCreateSerializer, request.data)
        topic = _node_or_404("topic", d["topic"])
        lesson = services.create_lesson(
            request.user,
            topic,
            lesson_type=d["lesson_type"],
            source_locale=d["source_locale"],
            title=d["title"],
            body=d.get("body"),
            required_for_completion=d["required_for_completion"],
            request=request,
        )
        return Response(s.lesson_out(lesson, actor=request.user), status=status.HTTP_201_CREATED)


class LessonDetailView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request, lesson_id: str) -> Response:
        return Response(s.lesson_out(_lesson_or_404(lesson_id), actor=request.user))

    @extend_schema(request=s.LessonUpdateSerializer, responses=OBJ)
    @require_flag("studio")
    def patch(self, request: Request, lesson_id: str) -> Response:
        lesson = _lesson_or_404(lesson_id)
        services.update_lesson(request.user, lesson, request=request, **_valid(s.LessonUpdateSerializer, request.data))
        return Response(s.lesson_out(_lesson_or_404(lesson_id), actor=request.user))


class LessonReorderView(APIView):
    permission_classes = STUDIO

    @extend_schema(request=s.ReorderSerializer, responses=OBJ)
    @require_flag("studio")
    def post(self, request: Request) -> Response:
        services.require(request.user, "cms.content.edit")
        d = _valid(s.ReorderSerializer, request.data)
        topic = _node_or_404("topic", d.get("parent") or "00000000-0000-0000-0000-000000000000")
        services.reorder(
            request.user, list(topic.lessons.all()), [str(i) for i in d["ids"]], permission="cms.content.edit",
            request=request,
        )  # fmt: skip
        return Response({"ok": True})


class LessonActionView(APIView):
    permission_classes = STUDIO

    @extend_schema(request=s.NewVersionSerializer, responses=OBJ)
    @require_flag("studio")
    def post(self, request: Request, lesson_id: str, action: str) -> Response:
        lesson = _lesson_or_404(lesson_id)
        if action == "archive":
            services.archive_lesson(request.user, lesson, request=request)
        elif action == "unarchive":
            services.unarchive_lesson(request.user, lesson, request=request)
        elif action == "new-version":
            d = _valid(s.NewVersionSerializer, request.data)
            restore_from = None
            if d.get("restore_from"):
                restore_from = LessonVersion.objects.filter(lesson=lesson, version_no=d["restore_from"]).first()
                if restore_from is None:
                    raise Http404
            services.new_version(
                request.user, lesson, restore_from=restore_from, changelog=d.get("changelog", ""), request=request
            )
        else:
            raise Http404
        return Response(s.lesson_out(_lesson_or_404(lesson_id), actor=request.user))


class LessonHistoryView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request, lesson_id: str) -> Response:
        return Response(s.history_out(_lesson_or_404(lesson_id), actor=request.user))


class LessonTranslationCreateView(APIView):
    permission_classes = STUDIO

    @extend_schema(request=s.TranslationCreateSerializer, responses={201: OpenApiTypes.OBJECT})
    @require_flag("studio")
    def post(self, request: Request, lesson_id: str) -> Response:
        services.require(request.user, "cms.content.edit")
        lesson = _lesson_or_404(lesson_id)
        d = _valid(s.TranslationCreateSerializer, request.data)
        tr = services.add_translation(
            request.user, lesson, locale=d["locale"], title=d["title"], body=d.get("body"), request=request
        )
        return Response(s.translation_out(_translation_or_404(tr.public_id), actor=request.user), status=201)


class TranslationDetailView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses=OBJ)
    @require_flag("studio")
    def get(self, request: Request, translation_id: str) -> Response:
        tr = _translation_or_404(translation_id)
        data = s.translation_out(tr, actor=request.user)
        data["lesson_id"] = str(tr.lesson.public_id)
        source = services.source_translation(tr)
        data["source"] = (
            {"id": str(source.public_id), "locale": source.locale, "title": source.title, "body": source.body}
            if source
            else None
        )
        return Response(data)

    @extend_schema(request=s.TranslationUpdateSerializer, responses=OBJ)
    @require_flag("studio")
    def patch(self, request: Request, translation_id: str) -> Response:
        services.require(request.user, "cms.content.edit")
        tr = _translation_or_404(translation_id)
        d = _valid(s.TranslationUpdateSerializer, request.data)
        services.edit_translation(
            request.user, tr, title=d["title"], body=d["body"], revision=d["revision"], request=request
        )
        return Response(s.translation_out(_translation_or_404(translation_id), actor=request.user))


class TranslationActionView(APIView):
    permission_classes = STUDIO

    @extend_schema(request=s.TransitionSerializer, responses=OBJ)
    @require_flag("studio")
    def post(self, request: Request, translation_id: str, action: str) -> Response:
        tr = _translation_or_404(translation_id)
        d = _valid(s.TransitionSerializer, request.data or {})
        services.translation_action(
            request.user, tr, action.replace("-", "_"), comment=d.get("comment", ""), request=request
        )
        return Response(s.translation_out(_translation_or_404(translation_id), actor=request.user))


# ---------------------------------------------------------------- Studio: media


def _image_response(asset: MediaAsset) -> HttpResponse:
    response = HttpResponse(media.open_asset(asset), content_type=asset.mime)
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["Content-Disposition"] = "inline"
    response["Cache-Control"] = "private, max-age=3600"
    return response


class MediaUploadView(APIView):
    permission_classes = STUDIO
    parser_classes = [MultiPartParser]

    @extend_schema(request={"multipart/form-data": OpenApiTypes.OBJECT}, responses={201: OpenApiTypes.OBJECT})
    @require_flag("studio")
    @require_flag("media_library")
    def post(self, request: Request) -> Response:
        services.require(request.user, "cms.media.upload")
        asset = media.upload_image(request.user, request.FILES.get("file"), request=request)
        return Response(
            {"id": str(asset.public_id), "mime": asset.mime, "width": asset.width, "height": asset.height},
            status=status.HTTP_201_CREATED,
        )


class StudioMediaView(APIView):
    permission_classes = STUDIO

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    @require_flag("studio")
    def get(self, request: Request, asset_id: str) -> HttpResponse:
        asset = MediaAsset.objects.filter(public_id=asset_id).first()
        if asset is None:
            raise Http404
        return _image_response(asset)


# ---------------------------------------------------------------- student: published content only


def _locale(request: Request) -> str:
    requested = request.query_params.get("locale")
    if requested:
        if requested not in LOCALES:
            raise ProblemError("validation_error")
        return requested
    preferred = getattr(request.user, "preferred_locale", "") or "uz"
    return preferred if preferred in LOCALES else "uz"


def _label(translations: dict[str, Any], locale: str) -> dict[str, Any]:
    entry = translations.get(locale) or {}
    return {
        "title": entry.get("title") or None,
        "description": entry.get("description") or "",
        "available_locales": sorted(loc for loc, v in translations.items() if v.get("title")),
    }


class LearnCourseListView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(responses=OBJ)
    @require_flag("learning_content")
    def get(self, request: Request) -> Response:
        locale = _locale(request)
        results = [
            {
                "id": str(c.public_id),
                **_label(c.translations, locale),
                "subject": {"id": str(c.subject.public_id), **_label(c.subject.translations, locale)},
                "target_grade": c.target_grade,
            }
            for c in selectors.visible_courses().order_by("subject__sort", "sort", "id")[:200]
        ]
        return Response({"locale": locale, "results": results})


class LearnCourseDetailView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(responses=OBJ)
    @require_flag("learning_content")
    def get(self, request: Request, course_id: str) -> Response:
        locale = _locale(request)
        course = selectors.visible_course(course_id)
        if course is None:
            raise Http404
        modules = []
        for m in selectors.course_outline(course, request.user):
            topics = []
            for t in m["topics"]:
                lessons = []
                for entry in t["lessons"]:
                    lesson, live = entry["lesson"], entry["live"]
                    mine = live.get(locale)
                    lessons.append(
                        {
                            "id": str(lesson.public_id),
                            "lesson_type": lesson.lesson_type,
                            # Title only in the requested locale; other languages are listed, never substituted.
                            "title": mine.title if mine else None,
                            "available_locales": sorted(live),
                            "required_for_completion": lesson.required_for_completion,
                        }
                    )
                topics.append(
                    {"id": str(t["topic"].public_id), **_label(t["topic"].translations, locale), "lessons": lessons}
                )
            modules.append(
                {"id": str(m["module"].public_id), **_label(m["module"].translations, locale), "topics": topics}
            )
        return Response(
            {
                "id": str(course.public_id),
                "locale": locale,
                **_label(course.translations, locale),
                "subject": {"id": str(course.subject.public_id), **_label(course.subject.translations, locale)},
                "modules": modules,
            }
        )


class LearnLessonView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(responses=OBJ)
    @require_flag("learning_content")
    def get(self, request: Request, lesson_id: str) -> Response:
        locale = _locale(request)
        lesson = selectors.visible_lesson(lesson_id, request.user)
        if lesson is None:
            raise Http404
        tr = selectors.live_translation(lesson, locale)
        if tr is None:
            available = selectors.live_locales(lesson)
            if not available:
                raise Http404
            raise ProblemError("translation_unavailable", status_code=404, extensions={"available_locales": available})
        topic = lesson.topic
        return Response(
            {
                "id": str(lesson.public_id),
                "lesson_type": lesson.lesson_type,
                "locale": tr.locale,
                "title": tr.title,
                "body": tr.body,
                "version_no": tr.version.version_no,
                "available_locales": selectors.live_locales(lesson),
                "topic": {"id": str(topic.public_id), **_label(topic.translations, locale)},
                "course_id": str(topic.module.course.public_id),
            }
        )


class LearnMediaView(APIView):
    permission_classes = [IsStudent]

    @extend_schema(responses={200: OpenApiTypes.BINARY})
    @require_flag("learning_content")
    def get(self, request: Request, asset_id: str) -> HttpResponse:
        asset = selectors.visible_media(asset_id, request.user)
        if asset is None:
            raise Http404
        return _image_response(asset)
