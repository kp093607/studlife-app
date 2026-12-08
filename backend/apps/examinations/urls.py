from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import ExamAttemptViewSet, ExaminationViewSet

router = DefaultRouter()
router.register("exams", ExaminationViewSet, basename="examinations")
router.register("attempts", ExamAttemptViewSet, basename="exam-attempts")

urlpatterns = [path("", include(router.urls))]
