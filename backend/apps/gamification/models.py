from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class XPTransaction(TimeStampedUUIDModel):
    """Verified XP award record with unique source constraint to prevent duplicate claims."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="xp_transactions"
    )
    action_type = models.CharField(max_length=60, db_index=True)
    source_key = models.CharField(max_length=120)
    points = models.PositiveIntegerField()
    description = models.CharField(max_length=255)

    class Meta:
        unique_together = [("user", "action_type", "source_key")]
        ordering = ["-created_at"]


class AchievementBadge(TimeStampedUUIDModel):
    code = models.CharField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField()
    xp_reward = models.PositiveIntegerField(default=50)
    icon_name = models.CharField(max_length=50, default="Award")
    threshold = models.PositiveIntegerField(default=1)


class UserAchievement(TimeStampedUUIDModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements"
    )
    badge = models.ForeignKey(AchievementBadge, on_delete=models.CASCADE, related_name="awarded_users")
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [("user", "badge")]


class StudentCertificate(TimeStampedUUIDModel):
    """Achievement wallet certificates uploaded/recorded by the student (never fake accredited)."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="certificates"
    )
    title = models.CharField(max_length=180)
    issuer = models.CharField(max_length=160)
    issued_date = models.DateField(null=True, blank=True)
    credential_url = models.URLField(blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-issued_date", "-created_at"]
