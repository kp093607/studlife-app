from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class ResumeProfile(TimeStampedUUIDModel):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resumes")
    title = models.CharField(max_length=160)
    template_name = models.CharField(
        max_length=40,
        choices=[("academic_navy", "Academic Navy"), ("modern_teal", "Modern Teal"), ("classic_minimal", "Classic Minimal")],
        default="academic_navy",
    )
    contact_details = models.JSONField(default=dict)  # full_name, email, phone, location, linkedin, github
    summary = models.TextField(blank=True)
    education = models.JSONField(default=list)
    skills = models.JSONField(default=list)
    projects = models.JSONField(default=list)
    experience = models.JSONField(default=list)
    certifications = models.JSONField(default=list)

    class Meta:
        ordering = ["-updated_at"]


class InterviewQuestion(TimeStampedUUIDModel):
    CATEGORY_CHOICES = [("technical", "Technical"), ("hr", "HR"), ("subject", "Subject Core")]
    DIFFICULTY_CHOICES = [("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")]

    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="technical", db_index=True)
    subject_name = models.CharField(max_length=120, blank=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="medium")
    question = models.TextField()
    sample_answer = models.TextField()
    explanation = models.TextField(blank=True)


class InterviewProgress(TimeStampedUUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="interview_progress")
    question = models.ForeignKey(InterviewQuestion, on_delete=models.CASCADE, related_name="user_progress")
    is_bookmarked = models.BooleanField(default=False)
    is_practiced = models.BooleanField(default=False)
    personal_notes = models.TextField(blank=True)

    class Meta:
        unique_together = [("user", "question")]


class AptitudeQuestion(TimeStampedUUIDModel):
    AREA_CHOICES = [("quantitative", "Quantitative"), ("logical", "Logical Reasoning"), ("verbal", "Verbal Ability")]

    area = models.CharField(max_length=30, choices=AREA_CHOICES, db_index=True)
    topic = models.CharField(max_length=120, blank=True)
    prompt = models.TextField()
    options = models.JSONField(default=list)  # list of strings
    correct_index = models.PositiveSmallIntegerField()
    solution = models.TextField()


class AptitudeAttempt(TimeStampedUUIDModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="aptitude_attempts")
    area = models.CharField(max_length=30)
    total_questions = models.PositiveIntegerField()
    correct_count = models.PositiveIntegerField()
    score_percent = models.FloatField()
    duration_seconds = models.PositiveIntegerField(default=0)
    answers_snapshot = models.JSONField(default=list)

    class Meta:
        ordering = ["-created_at"]


class CodingChallenge(TimeStampedUUIDModel):
    DIFFICULTY_CHOICES = [("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")]

    title = models.CharField(max_length=180)
    topic = models.CharField(max_length=100, db_index=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="easy")
    problem_statement = models.TextField()
    constraints = models.TextField(blank=True)
    sample_test_cases = models.JSONField(default=list)  # [{"input": "...", "output": "..."}]
    reference_approach = models.TextField()
    reference_solution = models.TextField(blank=True)


class CodingPracticeSubmission(TimeStampedUUIDModel):
    """Structured Q&A & algorithm walkthrough practice (no unsafe arbitrary execution on main server)."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coding_submissions")
    challenge = models.ForeignKey(CodingChallenge, on_delete=models.CASCADE, related_name="submissions")
    language = models.CharField(max_length=30, default="python")
    submitted_solution = models.TextField()
    complexity_notes = models.CharField(max_length=180, blank=True)
    self_status = models.CharField(
        max_length=30,
        choices=[("reviewed", "Reviewed Solution"), ("completed", "Completed")],
        default="completed",
    )

    class Meta:
        ordering = ["-created_at"]


class JobOpportunity(TimeStampedUUIDModel):
    SOURCE_CHOICES = [
        ("external", "External Listing"),
        ("verified_partner", "Verified Employer Partnership"),
    ]

    company_name = models.CharField(max_length=160)
    role_title = models.CharField(max_length=160)
    opportunity_type = models.CharField(max_length=30, choices=[("internship", "Internship"), ("full_time", "Full-Time")], default="internship")
    location = models.CharField(max_length=120, blank=True)
    source_type = models.CharField(max_length=30, choices=SOURCE_CHOICES, default="external")
    external_url = models.URLField(blank=True)
    description = models.TextField(blank=True)
    deadline = models.DateField(null=True, blank=True)


class JobApplication(TimeStampedUUIDModel):
    STATUS_CHOICES = [
        ("saved", "Saved"),
        ("applied", "Applied"),
        ("interview", "Interview Scheduled"),
        ("offer", "Offer Received"),
        ("rejected", "Rejected"),
    ]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="job_applications")
    opportunity = models.ForeignKey(
        JobOpportunity, on_delete=models.SET_NULL, null=True, blank=True, related_name="applications"
    )
    company_name = models.CharField(max_length=160)
    role_title = models.CharField(max_length=160)
    source_type = models.CharField(max_length=30, default="external")
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="saved")
    applied_date = models.DateField(null=True, blank=True)
    interview_date = models.DateTimeField(null=True, blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-updated_at"]
