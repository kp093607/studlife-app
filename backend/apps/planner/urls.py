from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import PomodoroStateView, StudySessionViewSet, StudyTaskViewSet, TimetableSlotViewSet

router = DefaultRouter()
router.register("timetable", TimetableSlotViewSet, basename="timetable")
router.register("tasks", StudyTaskViewSet, basename="study-tasks")
router.register("sessions", StudySessionViewSet, basename="study-sessions")

urlpatterns = [
    path("pomodoro/", PomodoroStateView.as_view(), name="pomodoro-state"),
    path("", include(router.urls)),
]
