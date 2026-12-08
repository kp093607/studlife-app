from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class ContentReport(TimeStampedUUIDModel):
    TARGET_TYPES = [
        ("library_material", "Library Material"),
        ("group_message", "Group Discussion"),
        ("ai_message", "AI Answer"),
        ("user", "User"),
    ]
    STATUS_CHOICES = [
        ("open", "Open"),
        ("under_review", "Under Review"),
        ("resolved_removed", "Resolved - Removed"),
        ("dismissed", "Dismissed"),
    ]

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submitted_reports"
    )
    target_type = models.CharField(max_length=40, choices=TARGET_TYPES)
    target_id = models.CharField(max_length=80)
    reason = models.CharField(max_length=120)
    details = models.TextField(blank=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="open", db_index=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_reports"
    )
    resolution_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
