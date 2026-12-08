from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class AIConversation(TimeStampedUUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_conversations")
    title = models.CharField(max_length=200)
    subject_name = models.CharField(max_length=120, blank=True)
    language = models.CharField(
        max_length=20, choices=[("en", "English"), ("ta", "Tamil"), ("tanglish", "Tanglish")], default="en"
    )
    difficulty_mode = models.CharField(
        max_length=20, choices=[("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")], default="intermediate"
    )
    is_saved = models.BooleanField(default=True)

    class Meta:
        ordering = ["-updated_at"]


class AIMessage(TimeStampedUUIDModel):
    conversation = models.ForeignKey(AIConversation, on_delete=models.CASCADE, related_name="messages")
    role = models.CharField(max_length=20, choices=[("user", "User"), ("assistant", "Assistant")])
    action_mode = models.CharField(max_length=40, default="ask")
    content = models.TextField()
    sources = models.JSONField(default=list, blank=True)  # [{"title": "...", "excerpt": "...", "verified": True}]
    generated_payload = models.JSONField(default=dict, blank=True)  # validated MCQs/flashcards if any
    provider_used = models.CharField(max_length=40, default="local_study_assistant")
    is_reported = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
