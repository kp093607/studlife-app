from rest_framework import serializers
from .models import (
    ExamAnswer, ExamAttempt, Examination,
    ExamOption, ExamQuestion, ExamSection,
)


class ExamOptionDeliverySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamOption
        fields = ["id", "text", "order_index"]


class ExamOptionManageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamOption
        fields = ["id", "text", "is_correct", "order_index"]


class ExamSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamSection
        fields = ["id", "examination", "title", "instructions", "order_index"]
        read_only_fields = ["examination"]


class ExamQuestionDeliverySerializer(serializers.ModelSerializer):
    options = ExamOptionDeliverySerializer(many=True, read_only=True)
    section_title = serializers.CharField(source="section.title", read_only=True, default=None)

    class Meta:
        model = ExamQuestion
        fields = [
            "id", "section", "section_title", "question_type",
            "prompt", "marks", "negative_marks", "order_index", "options",
        ]


class ExamQuestionManageSerializer(serializers.ModelSerializer):
    options = ExamOptionManageSerializer(many=True, required=False)

    class Meta:
        model = ExamQuestion
        fields = [
            "id", "examination", "section", "question_type", "prompt",
            "marks", "negative_marks", "order_index", "rubric", "options",
        ]
        read_only_fields = ["examination"]


class ExaminationSerializer(serializers.ModelSerializer):
    creator_name = serializers.CharField(source="created_by.full_name", read_only=True)
    question_count = serializers.IntegerField(source="questions.count", read_only=True)

    class Meta:
        model = Examination
        fields = [
            "id", "created_by", "creator_name", "institution", "title",
            "subject_name", "instructions", "duration_minutes",
            "scheduled_start", "scheduled_end",
            "negative_marking_enabled", "randomize_questions", "max_attempts",
            "passing_percentage", "access_mode", "invite_code", "is_published",
            "question_count", "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        req = self.context.get("request")
        if req and req.user.is_authenticated:
            if instance.created_by_id != req.user.id and req.user.role not in ("teacher", "institution_admin", "super_admin"):
                data.pop("invite_code", None)
        else:
            data.pop("invite_code", None)
        return data


class ExamAttemptSerializer(serializers.ModelSerializer):
    exam_title = serializers.CharField(source="examination.title", read_only=True)
    subject_name = serializers.CharField(source="examination.subject_name", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    student_email = serializers.EmailField(source="student.email", read_only=True)

    class Meta:
        model = ExamAttempt
        fields = [
            "id", "examination", "exam_title", "subject_name", "student",
            "student_name", "student_email", "attempt_number", "status",
            "started_at", "expires_at", "submitted_at",
            "objective_score", "descriptive_score", "total_score", "max_score",
            "is_passed", "requires_manual_grading",
        ]
        read_only_fields = fields
