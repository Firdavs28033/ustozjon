from django.urls import path

from . import views as v

urlpatterns = [
    path("studio/cms/tree/", v.StudioTreeView.as_view(), name="studio-cms-tree"),
    path("studio/cms/lesson-types/", v.LessonTypeListView.as_view(), name="studio-cms-lesson-types"),
    path("studio/cms/review-queue/", v.ReviewQueueView.as_view(), name="studio-cms-review-queue"),
    # Literal routes before the generic "<action>" routes below.
    path(
        "studio/cms/topics/<uuid:node_id>/prerequisites/",
        v.TopicPrerequisiteListView.as_view(),
        name="studio-cms-topic-prerequisites",
    ),
    path(
        "studio/cms/topics/<uuid:node_id>/prerequisites/<uuid:requires_id>/",
        v.TopicPrerequisiteDetailView.as_view(),
        name="studio-cms-topic-prerequisite",
    ),
]

for kind in ("subject", "course", "module", "topic"):
    urlpatterns += [
        path(f"studio/cms/{kind}s/", v.NodeListView.as_view(kind=kind), name=f"studio-cms-{kind}s"),
        path(f"studio/cms/{kind}s/reorder/", v.NodeReorderView.as_view(kind=kind), name=f"studio-cms-{kind}s-reorder"),
        path(f"studio/cms/{kind}s/<uuid:node_id>/", v.NodeDetailView.as_view(kind=kind), name=f"studio-cms-{kind}"),
        path(
            f"studio/cms/{kind}s/<uuid:node_id>/<str:action>/",
            v.NodeActionView.as_view(kind=kind),
            name=f"studio-cms-{kind}-action",
        ),
    ]

urlpatterns += [
    path("studio/cms/lessons/", v.LessonListView.as_view(), name="studio-cms-lessons"),
    path("studio/cms/lessons/reorder/", v.LessonReorderView.as_view(), name="studio-cms-lessons-reorder"),
    path("studio/cms/lessons/<uuid:lesson_id>/", v.LessonDetailView.as_view(), name="studio-cms-lesson"),
    path(
        "studio/cms/lessons/<uuid:lesson_id>/history/", v.LessonHistoryView.as_view(), name="studio-cms-lesson-history"
    ),
    path(
        "studio/cms/lessons/<uuid:lesson_id>/translations/",
        v.LessonTranslationCreateView.as_view(),
        name="studio-cms-lesson-translations",
    ),
    path(
        "studio/cms/lessons/<uuid:lesson_id>/<str:action>/",
        v.LessonActionView.as_view(),
        name="studio-cms-lesson-action",
    ),
    path(
        "studio/cms/translations/<uuid:translation_id>/",
        v.TranslationDetailView.as_view(),
        name="studio-cms-translation",
    ),
    path(
        "studio/cms/translations/<uuid:translation_id>/<str:action>/",
        v.TranslationActionView.as_view(),
        name="studio-cms-translation-action",
    ),
    path("studio/cms/media/", v.MediaUploadView.as_view(), name="studio-cms-media"),
    path("studio/cms/media/<uuid:asset_id>/", v.StudioMediaView.as_view(), name="studio-cms-media-file"),
    # Student-facing, published content only.
    path("learn/courses/", v.LearnCourseListView.as_view(), name="learn-courses"),
    path("learn/courses/<uuid:course_id>/", v.LearnCourseDetailView.as_view(), name="learn-course"),
    path("learn/lessons/<uuid:lesson_id>/", v.LearnLessonView.as_view(), name="learn-lesson"),
    path("learn/media/<uuid:asset_id>/", v.LearnMediaView.as_view(), name="learn-media"),
]
