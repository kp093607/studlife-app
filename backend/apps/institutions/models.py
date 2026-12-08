from django.conf import settings
from django.db import models
from apps.common.models import TimeStampedUUIDModel


class Institution(TimeStampedUUIDModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=40, unique=True)
    domain = models.CharField(max_length=120, blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default="India")
    is_active = models.BooleanField(default=True)
    storage_quota_mb = models.PositiveIntegerField(default=5120)
    config = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Department(TimeStampedUUIDModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="departments")
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=30)

    class Meta:
        unique_together = [("institution", "code")]
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.institution.code})"


class Course(TimeStampedUUIDModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="courses")
    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name="courses")
    name = models.CharField(max_length=160)
    code = models.CharField(max_length=30)
    duration_semesters = models.PositiveSmallIntegerField(default=8)

    class Meta:
        unique_together = [("institution", "code")]
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Batch(TimeStampedUUIDModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="batches")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="batches")
    name = models.CharField(max_length=80)
    start_year = models.PositiveSmallIntegerField()
    end_year = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = [("institution", "course", "name")]
        ordering = ["-start_year", "name"]

    def __str__(self):
        return f"{self.course.code} - {self.name}"


class Semester(TimeStampedUUIDModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="semesters")
    number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=80)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)

    class Meta:
        unique_together = [("course", "number")]
        ordering = ["number"]

    def __str__(self):
        return f"{self.course.code} Sem {self.number}"


class Subject(TimeStampedUUIDModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="subjects")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="subjects")
    semester = models.ForeignKey(
        Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name="subjects"
    )
    code = models.CharField(max_length=30)
    name = models.CharField(max_length=160)
    credits = models.PositiveSmallIntegerField(default=3)
    description = models.TextField(blank=True)

    class Meta:
        unique_together = [("institution", "code")]
        ordering = ["code", "name"]

    def __str__(self):
        return f"{self.code}: {self.name}"


class TeacherClassAssignment(TimeStampedUUIDModel):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="teacher_assignments")
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teaching_assignments"
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_assignments")
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="teacher_assignments")

    class Meta:
        unique_together = [("teacher", "subject", "batch")]


class Enrollment(TimeStampedUUIDModel):
    STATUS_CHOICES = [("active", "Active"), ("completed", "Completed"), ("dropped", "Dropped")]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments"
    )
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name="enrollments")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    batch = models.ForeignKey(Batch, on_delete=models.SET_NULL, null=True, blank=True, related_name="enrollments")
    semester = models.ForeignKey(Semester, on_delete=models.SET_NULL, null=True, blank=True, related_name="enrollments")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")

    class Meta:
        unique_together = [("student", "course")]


class AcademicCalendarEvent(TimeStampedUUIDModel):
    EVENT_TYPES = [
        ("holiday", "Holiday"),
        ("exam", "Examination"),
        ("semester", "Semester Milestone"),
        ("workshop", "Workshop / Seminar"),
        ("deadline", "Academic Deadline"),
    ]

    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, null=True, blank=True, related_name="calendar_events"
    )
    title = models.CharField(max_length=180)
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES, default="semester")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_calendar_events"
    )

    class Meta:
        ordering = ["start_date"]
