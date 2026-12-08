from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedUUIDModel


class FlashcardDeck(TimeStampedUUIDModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="flashcard_decks"
    )
    title = models.CharField(max_length=180)
    subject_name = models.CharField(max_length=120, blank=True, db_index=True)
    topic_name = models.CharField(max_length=120, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.title


class Flashcard(TimeStampedUUIDModel):
    deck = models.ForeignKey(FlashcardDeck, on_delete=models.CASCADE, related_name="cards")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="flashcards"
    )
    source_note = models.ForeignKey(
        "notes.Note", on_delete=models.SET_NULL, null=True, blank=True, related_name="flashcards"
    )
    front_text = models.TextField()
    back_text = models.TextField()
    hint = models.CharField(max_length=255, blank=True)

    # SM-2 Spaced Repetition state
    repetition_count = models.PositiveIntegerField(default=0)
    interval_days = models.PositiveIntegerField(default=0)
    ease_factor = models.FloatField(default=2.5)
    next_review_at = models.DateTimeField(default=timezone.now, db_index=True)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    correct_streak = models.PositiveIntegerField(default=0)
    total_reviews = models.PositiveIntegerField(default=0)
    total_correct = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["next_review_at", "created_at"]


class FlashcardReview(TimeStampedUUIDModel):
    card = models.ForeignKey(Flashcard, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="flashcard_reviews")
    quality = models.PositiveSmallIntegerField()  # 0 (Again) to 5 (Easy)
    was_correct = models.BooleanField()
    interval_after_days = models.PositiveIntegerField()
    ease_factor_after = models.FloatField()

    class Meta:
        ordering = ["-created_at"]
