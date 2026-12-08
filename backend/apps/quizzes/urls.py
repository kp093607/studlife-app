from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import QuizAttemptViewSet, QuizViewSet, SmartRevisionViewSet

router = DefaultRouter()
router.register("quizzes", QuizViewSet, basename="quizzes")
router.register("attempts", QuizAttemptViewSet, basename="quiz-attempts")
router.register("smart-revision", SmartRevisionViewSet, basename="smart-revision")

urlpatterns = [path("", include(router.urls))]
