from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedUUIDModel


class Examination(TimeStampedUUIDModel):
    ACCESS_CHOICES = [("institution", "Institution"), ("public", "Open"), ("invite_only", "Invite Only")]

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_examinations"
    )
    institution = models.ForeignKey(
        "institutions.Institution", on_delete=models.SET_NULL, null=True, blank=True, related_name="examinations"
    )
    title = models.CharField(max_length=200)
    subject_name = models.CharField(max_length=120, db_index=True)
    instructions = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    scheduled_start = models.DateTimeField(null=True, blank=True)
    scheduled_end = models.DateTimeField(null=True, blank=True)

    negative_marking_enabled = models.BooleanField(default=False)
    randomize_questions = models.BooleanField(default=True)
    max_attempts = models.PositiveSmallIntegerField(default=1)
    passing_percentage = models.FloatField(default=40.0)
    access_mode = models.CharField(max_length=20, choices=ACCESS_CHOICES, default="public")
    invite_code = models.CharField(max_length=32, blank=True)
    is_published = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-scheduled_start", "-created_at"]

    def __str__(self):
        return self.title


class ExamSection(TimeStampedUUIDModel):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="sections")
    title = models.CharField(max_length=150)
    instructions = models.TextField(blank=True)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order_index", "created_at"]


class ExamQuestion(TimeStampedUUIDModel):
    TYPES = [
        ("single_choice", "Single Choice"),
        ("multiple_select", "Multiple Select"),
        ("true_false", "True / False"),
        ("descriptive", "Descriptive"),
    ]

    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="questions")
    section = models.ForeignKey(
        ExamSection, on_delete=models.SET_NULL, null=True, blank=True, related_name="questions"
    )
    question_type = models.CharField(max_length=20, choices=TYPES, default="single_choice")
    prompt = models.TextField()
    marks = models.FloatField(default=2.0)
    negative_marks = models.FloatField(default=0.5)
    order_index = models.PositiveIntegerField(default=0)
    rubric = models.TextField(blank=True)

    class Meta:
        ordering = ["order_index", "created_at"]


class ExamOption(TimeStampedUUIDModel):
    question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE, related_name="options")
    text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order_index = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order_index", "created_at"]


class ExamInvitation(TimeStampedUUIDModel):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="invitations")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exam_invitations")
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="sent_exam_invitations"
    )

    class Meta:
        unique_together = [("examination", "student")]


class ExamAttempt(TimeStampedUUIDModel):
    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("submitted", "Submitted"),
        ("expired", "Expired Auto-Submitted"),
        ("evaluated", "Fully Evaluated"),
    ]

    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="attempts")
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exam_attempts")
    attempt_number = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_progress", db_index=True)

    question_order = models.JSONField(default=list, blank=True)
    started_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    submitted_at = models.DateTimeField(null=True, blank=True)

    objective_score = models.FloatField(default=0.0)
    descriptive_score = models.FloatField(default=0.0)
    total_score = models.FloatField(default=0.0)
    max_score = models.FloatField(default=0.0)
    is_passed = models.BooleanField(default=False)
    requires_manual_grading = models.BooleanField(default=False)

    # Immutable snapshot of submitted answers & question prompts at submission time
    immutable_snapshot = models.JSONField(default=dict, blank=True)

    class Meta:
        unique_together = [("examination", "student", "attempt_number")]
        ordering = ["-started_at"]


class ExamAnswer(TimeStampedUUIDModel):
    attempt = models.ForeignKey(ExamAttempt, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(ExamQuestion, on_delete=models.CASCADE, related_name="attempt_answers")
    selected_option_ids = models.JSONField(default=list, blank=True)
    descriptive_text = models.TextField(blank=True)
    marks_awarded = models.FloatField(default=0.0)
    is_graded = models.BooleanField(default=False)
    teacher_feedback = models.TextField(blank=True)

    class Meta:
        unique_together = [("attempt", "question")]
