from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class Notification(TimeStampedUUIDModel):
    CATEGORY_CHOICES = [
        ("system", "System"),
        ("deadline", "Deadline"),
        ("exam", "Examination"),
        ("quiz", "Quiz"),
        ("group", "Group Study"),
        ("project", "Project"),
        ("career", "Career"),
        ("gamification", "Achievement"),
        ("moderation", "Moderation"),
    ]

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="system")
    action_url = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["recipient", "is_read", "created_at"])]

    def __str__(self):
        return f"{self.recipient_id}: {self.title}"
