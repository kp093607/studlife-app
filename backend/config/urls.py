"""STUDLIFE URL Configuration (versioned under /api/v1/ + OpenAPI docs)."""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

api_v1_patterns = [
    path("common/", include("apps.common.urls")),
    path("auth/", include("apps.accounts.urls")),
    path("institutions/", include("apps.institutions.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("audit-logs/", include("apps.audit_logs.urls")),
    path("moderation/", include("apps.moderation.urls")),
    path("library/", include("apps.library.urls")),
    path("notes/", include("apps.notes.urls")),
    path("flashcards/", include("apps.flashcards.urls")),
    path("quizzes/", include("apps.quizzes.urls")),
    path("examinations/", include("apps.examinations.urls")),
    path("docstudio/", include("apps.docstudio.urls")),
    path("files/", include("apps.files.urls")),
    path("planner/", include("apps.planner.urls")),
    path("groups/", include("apps.groups.urls")),
    path("projects/", include("apps.projects.urls")),
    path("career/", include("apps.career.urls")),
    path("ai/", include("apps.ai_assistant.urls")),
    path("analytics/", include("apps.analytics.urls")),
    path("gamification/", include("apps.gamification.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
]

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1_patterns)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
