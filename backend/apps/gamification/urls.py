from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import GamificationSummaryView, StudentCertificateViewSet

router = DefaultRouter()
router.register("certificates", StudentCertificateViewSet, basename="certificates")

urlpatterns = [
    path("summary/", GamificationSummaryView.as_view(), name="gamification-summary"),
    path("", include(router.urls)),
]
