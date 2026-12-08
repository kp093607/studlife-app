from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedUUIDModel


class Quiz(TimeStampedUUIDModel):
    DIFFICULTY_CHOICES = [("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_quizzes"
    )
    institution = models.ForeignKey(
        "institutions.Institution", on_delete=models.SET_NULL, null=True, blank=True, related_name="quizzes"
    )
    title = models.CharField(max_length=200)
    subject_name = models.CharField(max_length=120, db_index=True)
    topic_name = models.CharField(max_length=120, blank=True, db_index=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="medium")
    description = models.TextField(blank=True)

    time_limit_minutes = models.PositiveIntegerField(default=15)
    negative_marking_enabled = models.BooleanField(default=False)
    allow_partial_credit = models.BooleanField(default=True)
    randomize_questions = models.BooleanField(default=False)
    is_daily_challenge = models.BooleanField(default=False, db_index=True)
    is_published = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class QuizQuestion(TimeStampedUUIDModel):
    QUESTION_TYPES = [
        ("single_choice", "Single Choice MCQ"),
        ("multiple_select", "Multiple Select"),
        ("true_false", "True / False"),
        ("fill_blank", "Fill in the Blank"),
        ("matching", "Matching"),
        ("short_answer", "Short Answer"),
    ]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="questions")
    question_type = models.CharField(max_length=30, choices=QUESTION_TYPES, default="single_choice")
    prompt = models.TextField()
    marks = models.FloatField(default=1.0)
    negative_marks = models.FloatField(default=0.25)
    order_index = models.PositiveIntegerField(default=0)
    # Used for fill_blank / short_answer / matching
    expected_answer = models.TextField(blank=True)
    matching_pairs = models.JSONField(default=list, blank=True)  # [{"left": "...", "right": "..."}]
    explanation = models.TextField(blank=True)

    class Meta:
        ordering = ["order_index", "created_at"]


class QuestionOption(TimeStampedUUIDModel):
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order_index", "created_at"]


class QuizAttempt(TimeStampedUUIDModel):
    STATUS_CHOICES = [("in_progress", "In Progress"), ("submitted", "Submitted"), ("expired", "Expired")]

    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name="attempts")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="quiz_attempts")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress", db_index=True)
    question_order = models.JSONField(default=list, blank=True)

    started_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    score = models.FloatField(default=0.0)
    max_score = models.FloatField(default=0.0)
    correct_count = models.PositiveIntegerField(default=0)
    wrong_count = models.PositiveIntegerField(default=0)
    unanswered_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-started_at"]


class QuizAnswer(TimeStampedUUIDModel):
    attempt = models.ForeignKey(QuizAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name="attempt_answers")
    selected_option_ids = models.JSONField(default=list, blank=True)
    text_response = models.TextField(blank=True)
    matching_response = models.JSONField(default=dict, blank=True)
    is_marked_for_review = models.BooleanField(default=False)
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.FloatField(default=0.0)

    class Meta:
        unique_together = [("attempt", "question")]


class SmartRevisionItem(TimeStampedUUIDModel):
    """Spaced-repetition revision item created from missed quiz questions."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="smart_revisions")
    question = models.ForeignKey(QuizQuestion, on_delete=models.CASCADE, related_name="revision_items")
    subject_name = models.CharField(max_length=120, blank=True)
    repetition_count = models.PositiveIntegerField(default=0)
    interval_days = models.PositiveIntegerField(default=1)
    ease_factor = models.FloatField(default=2.5)
    next_review_at = models.DateTimeField(default=timezone.now, db_index=True)
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    is_mastered = models.BooleanField(default=False)

    class Meta:
        unique_together = [("user", "question")]
        ordering = ["next_review_at"]
