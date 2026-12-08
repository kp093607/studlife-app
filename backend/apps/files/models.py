import os
import uuid
from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


def vault_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"vault/{instance.owner_id}/{uuid.uuid4().hex}{ext}"


class FileFolder(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="file_folders"
    )
    name = models.CharField(max_length=120)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, null=True, blank=True, related_name="subfolders"
    )

    class Meta:
        unique_together = [("owner", "parent", "name")]
        ordering = ["name"]

    def __str__(self):
        return self.name


class VaultFile(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="vault_files"
    )
    folder = models.ForeignKey(
        FileFolder, on_delete=models.SET_NULL, null=True, blank=True, related_name="files"
    )
    file = models.FileField(upload_to=vault_upload_path)
    original_name = models.CharField(max_length=200)
    file_type = models.CharField(max_length=30, db_index=True)
    mime_type = models.CharField(max_length=120, blank=True)
    size_bytes = models.PositiveBigIntegerField(default=0)
    is_favorite = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False, db_index=True)
    scan_status = models.CharField(max_length=50, default="clean_boundary_checked")
    version_number = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["owner", "is_deleted", "file_type"])]

    def __str__(self):
        return self.original_name
