from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


DEFAULT_WIDGETS = [
    {"id": "daily_goals", "title": "Daily Study Goals", "visible": True, "order": 1},
    {"id": "today_schedule", "title": "Today's Schedule", "visible": True, "order": 2},
    {"id": "upcoming_deadlines", "title": "Upcoming Deadlines & Exams", "visible": True, "order": 3},
    {"id": "recent_work", "title": "Recent Notes & DOCSTUDIO", "visible": True, "order": 4},
    {"id": "quiz_and_weak_topics", "title": "Quiz Results & Focus Topics", "visible": True, "order": 5},
    {"id": "recommended_actions", "title": "Recommended Next Activities", "visible": True, "order": 6},
]


class DashboardPreference(TimeStampedUUIDModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="dashboard_preference"
    )
    widgets = models.JSONField(default=list)
