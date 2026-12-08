from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class TimetableSlot(TimeStampedUUIDModel):
    DAY_CHOICES = [
        (0, "Monday"), (1, "Tuesday"), (2, "Wednesday"),
        (3, "Thursday"), (4, "Friday"), (5, "Saturday"), (6, "Sunday"),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="timetable_slots")
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES)
    subject_name = models.CharField(max_length=140)
    title = models.CharField(max_length=160, blank=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    location = models.CharField(max_length=120, blank=True)
    color_hex = models.CharField(max_length=16, default="#2A7B7B")

    class Meta:
        ordering = ["day_of_week", "start_time"]


class StudyTask(TimeStampedUUIDModel):
    TYPE_CHOICES = [
        ("study", "Study Session"),
        ("assignment", "Assignment"),
        ("exam_prep", "Exam Countdown"),
        ("revision", "Revision"),
        ("milestone", "Milestone"),
    ]
    PRIORITY_CHOICES = [("low", "Low"), ("medium", "Medium"), ("high", "High"), ("urgent", "Urgent")]
    STATUS_CHOICES = [("todo", "To Do"), ("in_progress", "In Progress"), ("completed", "Completed")]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_tasks")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    subject_name = models.CharField(max_length=120, blank=True)
    task_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default="study")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="todo", db_index=True)
    due_date = models.DateTimeField(null=True, blank=True, db_index=True)
    estimated_minutes = models.PositiveIntegerField(default=45)
    completed_at = models.DateTimeField(null=True, blank=True)

    # Reminder config with duplicate-prevention flag
    reminder_at = models.DateTimeField(null=True, blank=True)
    timezone_name = models.CharField(max_length=64, default="UTC")
    reminder_sent = models.BooleanField(default=False)

    class Meta:
        ordering = ["status", "due_date", "-created_at"]


class StudySession(TimeStampedUUIDModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="study_sessions")
    subject_name = models.CharField(max_length=120, blank=True)
    topic_name = models.CharField(max_length=150, blank=True)
    session_mode = models.CharField(
        max_length=20,
        choices=[("pomodoro", "Pomodoro"), ("deep_work", "Deep Work"), ("revision", "Revision")],
        default="pomodoro",
    )
    duration_minutes = models.PositiveIntegerField(default=25)
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]


class PomodoroState(TimeStampedUUIDModel):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="pomodoro_state"
    )
    mode = models.CharField(max_length=20, default="focus")  # focus | short_break | long_break
    focus_minutes = models.PositiveSmallIntegerField(default=25)
    break_minutes = models.PositiveSmallIntegerField(default=5)
    remaining_seconds = models.PositiveIntegerField(default=1500)
    is_running = models.BooleanField(default=False)
    last_started_at = models.DateTimeField(null=True, blank=True)
    subject_name = models.CharField(max_length=120, blank=True)
    completed_cycles_today = models.PositiveSmallIntegerField(default=0)
