from datetime import timedelta
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.gamification.services import award_xp
from apps.notifications.services import notify_user
from .models import PomodoroState, StudySession, StudyTask, TimetableSlot


class TimetableSlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = TimetableSlot
        fields = ["id", "day_of_week", "subject_name", "title", "start_time", "end_time", "location", "color_hex"]


class StudyTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudyTask
        fields = [
            "id", "title", "description", "subject_name", "task_type",
            "priority", "status", "due_date", "estimated_minutes",
            "completed_at", "reminder_at", "timezone_name", "reminder_sent", "created_at",
        ]
        read_only_fields = ["id", "completed_at", "reminder_sent", "created_at"]


class StudySessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudySession
        fields = [
            "id", "subject_name", "topic_name", "session_mode",
            "duration_minutes", "started_at", "ended_at", "is_completed", "notes",
        ]


class PomodoroStateSerializer(serializers.ModelSerializer):
    class Meta:
        model = PomodoroState
        fields = [
            "mode", "focus_minutes", "break_minutes", "remaining_seconds",
            "is_running", "last_started_at", "subject_name", "completed_cycles_today", "updated_at",
        ]


def compute_study_streak(user) -> int:
    """Calculate consecutive study days ending today or yesterday from real StudySession records."""
    dates = set(
        StudySession.objects.filter(owner=user, is_completed=True)
        .values_list("started_at__date", flat=True)
    )
    if not dates:
        return 0
    today = timezone.now().date()
    cursor = today if today in dates else (today - timedelta(days=1))
    streak = 0
    while cursor in dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


class TimetableSlotViewSet(viewsets.ModelViewSet):
    serializer_class = TimetableSlotSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return TimetableSlot.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class StudyTaskViewSet(viewsets.ModelViewSet):
    serializer_class = StudyTaskSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "priority", "task_type", "subject_name"]
    search_fields = ["title", "description", "subject_name"]

    def get_queryset(self):
        return StudyTask.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        prev = self.get_object()
        new_status = serializer.validated_data.get("status", prev.status)
        extra = {}
        if new_status == "completed" and prev.status != "completed":
            extra["completed_at"] = timezone.now()
        elif new_status != "completed" and prev.status == "completed":
            extra["completed_at"] = None
        if "reminder_at" in serializer.validated_data and serializer.validated_data["reminder_at"] != prev.reminder_at:
            extra["reminder_sent"] = False
        task = serializer.save(**extra)
        if task.status == "completed":
            award_xp(self.request.user, "task_completed", str(task.id), 15, f"Completed task: {task.title}")

    @action(detail=False, methods=["post"])
    def dispatch_due_reminders(self, request):
        """Idempotent reminder trigger preventing duplicate notifications."""
        now = timezone.now()
        due = StudyTask.objects.filter(
            owner=request.user,
            status__in=["todo", "in_progress"],
            reminder_at__lte=now,
            reminder_sent=False,
        )
        sent_count = 0
        for task in due:
            notify_user(
                request.user,
                f"Reminder: {task.title}",
                f"Scheduled study reminder ({task.subject_name or task.task_type}).",
                category="deadline",
                action_url="/planner",
            )
            task.reminder_sent = True
            task.save(update_fields=["reminder_sent", "updated_at"])
            sent_count += 1
        return Response({"dispatched": sent_count})


class StudySessionViewSet(viewsets.ModelViewSet):
    serializer_class = StudySessionSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["session_mode", "subject_name"]

    def get_queryset(self):
        return StudySession.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        session = serializer.save(owner=self.request.user)
        if session.is_completed and session.duration_minutes >= 10:
            award_xp(
                self.request.user,
                "study_session",
                str(session.id),
                min(40, session.duration_minutes // 2),
                f"Logged {session.duration_minutes}m study session",
            )

    @action(detail=False, methods=["get"])
    def summary(self, request):
        qs = self.get_queryset().filter(is_completed=True)
        total_minutes = sum(s.duration_minutes for s in qs)
        today = timezone.now().date()
        today_minutes = sum(s.duration_minutes for s in qs.filter(started_at__date=today))
        return Response({
            "total_minutes": total_minutes,
            "today_minutes": today_minutes,
            "study_streak_days": compute_study_streak(request.user),
            "sessions_count": qs.count(),
        })


class PomodoroStateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        state, _ = PomodoroState.objects.get_or_create(owner=request.user)
        return Response(PomodoroStateSerializer(state).data)

    def patch(self, request):
        state, _ = PomodoroState.objects.get_or_create(owner=request.user)
        ser = PomodoroStateSerializer(state, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        return Response(ser.data)
