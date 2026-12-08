import os
import uuid
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from apps.common.models import TimeStampedUUIDModel


def library_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"library/{uuid.uuid4().hex}{ext}"


class ResourceCategory(TimeStampedUUIDModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class StudyMaterial(TimeStampedUUIDModel):
    STATUS_CHOICES = [
        ("pending", "Pending Moderation"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
    ]
    ACCESS_CHOICES = [
        ("public", "Public Platform"),
        ("institution", "Institution Only"),
    ]

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="uploaded_materials"
    )
    institution = models.ForeignKey(
        "institutions.Institution", on_delete=models.SET_NULL, null=True, blank=True, related_name="materials"
    )
    category = models.ForeignKey(
        ResourceCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="materials"
    )
    title = models.CharField(max_length=200, db_index=True)
    description = models.TextField(blank=True)
    department_name = models.CharField(max_length=150, blank=True, db_index=True)
    subject_name = models.CharField(max_length=150, blank=True, db_index=True)
    semester_number = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True)
    tags = models.JSONField(default=list, blank=True)

    file = models.FileField(upload_to=library_upload_path, null=True, blank=True)
    file_name = models.CharField(max_length=200, blank=True)
    file_type = models.CharField(max_length=30, default="pdf", db_index=True)
    external_url = models.URLField(blank=True)
    text_excerpt = models.TextField(blank=True)

    access_scope = models.CharField(max_length=20, choices=ACCESS_CHOICES, default="public")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True)
    is_copyright_attested = models.BooleanField(default=False)

    downloads_count = models.PositiveIntegerField(default=0)
    views_count = models.PositiveIntegerField(default=0)
    average_rating = models.FloatField(default=0.0)
    ratings_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "subject_name", "semester_number"])]

    def __str__(self):
        return self.title


class MaterialBookmark(TimeStampedUUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="material_bookmarks")
    material = models.ForeignKey(StudyMaterial, on_delete=models.CASCADE, related_name="bookmarks")

    class Meta:
        unique_together = [("user", "material")]


class MaterialRating(TimeStampedUUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="material_ratings")
    material = models.ForeignKey(StudyMaterial, on_delete=models.CASCADE, related_name="ratings")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    review = models.TextField(blank=True)

    class Meta:
        unique_together = [("user", "material")]


class UserCollection(TimeStampedUUIDModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="library_collections")
    name = models.CharField(max_length=120)
    materials = models.ManyToManyField(StudyMaterial, blank=True, related_name="in_collections")

    class Meta:
        unique_together = [("owner", "name")]


class RecentlyViewedMaterial(TimeStampedUUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="recent_materials")
    material = models.ForeignKey(StudyMaterial, on_delete=models.CASCADE, related_name="recent_views")
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("user", "material")]
        ordering = ["-viewed_at"]
