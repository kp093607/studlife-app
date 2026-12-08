from rest_framework import serializers
from .models import (
    AcademicCalendarEvent, Batch, Course, Department,
    Enrollment, Institution, Semester, Subject, TeacherClassAssignment,
)


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = ["id", "name", "code", "domain", "city", "country", "is_active", "storage_quota_mb", "config", "created_at"]


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "institution", "name", "code", "created_at"]


class CourseSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Course
        fields = ["id", "institution", "department", "department_name", "name", "code", "duration_semesters", "created_at"]


class BatchSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = Batch
        fields = ["id", "institution", "course", "course_name", "name", "start_year", "end_year", "created_at"]


class SemesterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Semester
        fields = ["id", "course", "number", "title", "start_date", "end_date", "is_current"]


class SubjectSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = Subject
        fields = ["id", "institution", "course", "course_name", "semester", "code", "name", "credits", "description"]


class TeacherClassAssignmentSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True)
    teacher_email = serializers.EmailField(source="teacher.email", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    batch_name = serializers.CharField(source="batch.name", read_only=True)

    class Meta:
        model = TeacherClassAssignment
        fields = ["id", "institution", "teacher", "teacher_name", "teacher_email", "subject", "subject_name", "batch", "batch_name", "created_at"]


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = Enrollment
        fields = ["id", "student", "student_name", "institution", "course", "course_name", "batch", "semester", "status", "created_at"]


class AcademicCalendarEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicCalendarEvent
        fields = ["id", "institution", "title", "event_type", "start_date", "end_date", "description", "created_by", "created_at"]
        read_only_fields = ["created_by"]
