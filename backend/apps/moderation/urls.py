from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import ContentReportViewSet

router = DefaultRouter()
router.register("reports", ContentReportViewSet, basename="moderation-reports")

urlpatterns = [path("", include(router.urls))]
