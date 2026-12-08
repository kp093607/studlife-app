from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class NoteFolder(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="note_folders"
    )
    name = models.CharField(max_length=120)
    subject_name = models.CharField(max_length=120, blank=True)
    color_hex = models.CharField(max_length=16, default="#2A7B7B")

    class Meta:
        unique_together = [("owner", "name")]
        ordering = ["name"]

    def __str__(self):
        return self.name


class Note(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notes"
    )
    folder = models.ForeignKey(
        NoteFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name="notes"
    )
    title = models.CharField(max_length=200)
    subject_name = models.CharField(max_length=120, blank=True, db_index=True)
    tags = models.JSONField(default=list, blank=True)
    content_html = models.TextField(blank=True)
    plain_text = models.TextField(blank=True)
    is_pinned = models.BooleanField(default=False, db_index=True)
    is_archived = models.BooleanField(default=False, db_index=True)
    version_number = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-is_pinned", "-updated_at"]
        indexes = [models.Index(fields=["owner", "is_archived", "is_pinned"])]

    def __str__(self):
        return self.title


class NoteVersion(TimeStampedUUIDModel):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField()
    title = models.CharField(max_length=200)
    content_html = models.TextField(blank=True)

    class Meta:
        ordering = ["-version_number"]
