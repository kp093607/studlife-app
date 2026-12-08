import secrets
from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


def generate_invite_code():
    return secrets.token_hex(4).upper()


class StudyGroup(TimeStampedUUIDModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_study_groups")
    name = models.CharField(max_length=160)
    subject_name = models.CharField(max_length=120, blank=True, db_index=True)
    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False, db_index=True)
    invite_code = models.CharField(max_length=16, unique=True, default=generate_invite_code)
    max_members = models.PositiveIntegerField(default=50)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name


class GroupMembership(TimeStampedUUIDModel):
    ROLE_CHOICES = [("owner", "Owner"), ("moderator", "Moderator"), ("member", "Member")]

    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_memberships")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="member")

    class Meta:
        unique_together = [("group", "user")]


class GroupMessage(TimeStampedUUIDModel):
    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_messages")
    message_type = models.CharField(
        max_length=20,
        choices=[("discussion", "Discussion"), ("doubt", "Peer Doubt"), ("announcement", "Announcement")],
        default="discussion",
    )
    content = models.TextField()
    is_resolved = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]


class GroupSharedMaterial(TimeStampedUUIDModel):
    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name="shared_materials")
    shared_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="shared_group_materials")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    resource_url = models.URLField(blank=True)
    linked_material = models.ForeignKey(
        "library.StudyMaterial", on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["-created_at"]


class GroupTask(TimeStampedUUIDModel):
    STATUS_CHOICES = [("todo", "To Do"), ("in_progress", "In Progress"), ("done", "Done")]

    group = models.ForeignKey(StudyGroup, on_delete=models.CASCADE, related_name="tasks")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_group_tasks")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_group_tasks"
    )
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="todo")

    class Meta:
        ordering = ["status", "due_date", "-created_at"]
