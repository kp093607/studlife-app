from rest_framework import serializers
from .models import (
    QuestionOption, Quiz, QuizAnswer, QuizAttempt,
    QuizQuestion, SmartRevisionItem,
)


class QuestionOptionDeliverySerializer(serializers.ModelSerializer):
    """Never exposes is_correct during active quiz delivery."""

    class Meta:
        model = QuestionOption
        fields = ["id", "text", "order_index"]


class QuestionOptionManageSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionOption
        fields = ["id", "text", "is_correct", "order_index"]


class QuizQuestionDeliverySerializer(serializers.ModelSerializer):
    options = QuestionOptionDeliverySerializer(many=True, read_only=True)
    matching_lefts = serializers.SerializerMethodField()
    matching_rights = serializers.SerializerMethodField()

    class Meta:
        model = QuizQuestion
        fields = [
            "id", "question_type", "prompt", "marks", "negative_marks",
            "order_index", "options", "matching_lefts", "matching_rights",
        ]

    def get_matching_lefts(self, obj):
        return [p.get("left", "") for p in (obj.matching_pairs or [])]

    def get_matching_rights(self, obj):
        rights = [p.get("right", "") for p in (obj.matching_pairs or [])]
        return sorted(rights)


class QuizQuestionManageSerializer(serializers.ModelSerializer):
    options = QuestionOptionManageSerializer(many=True, required=False)

    class Meta:
        model = QuizQuestion
        fields = [
            "id", "quiz", "question_type", "prompt", "marks", "negative_marks",
            "order_index", "expected_answer", "matching_pairs", "explanation", "options",
        ]
        read_only_fields = ["quiz"]


class QuizSerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField(source="questions.count", read_only=True)
    creator_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = Quiz
        fields = [
            "id", "created_by", "creator_name", "institution", "title",
            "subject_name", "topic_name", "difficulty", "description",
            "time_limit_minutes", "negative_marking_enabled", "allow_partial_credit",
            "randomize_questions", "is_daily_challenge", "is_published",
            "question_count", "created_at",
        ]
        read_only_fields = ["id", "created_by", "created_at"]


class QuizAnswerSaveSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    selected_option_ids = serializers.ListField(child=serializers.UUIDField(), required=False, default=list)
    text_response = serializers.CharField(required=False, allow_blank=True, default="")
    matching_response = serializers.DictField(required=False, default=dict)
    is_marked_for_review = serializers.BooleanField(required=False, default=False)


class QuizAttemptSerializer(serializers.ModelSerializer):
    quiz_title = serializers.CharField(source="quiz.title", read_only=True)
    subject_name = serializers.CharField(source="quiz.subject_name", read_only=True)

    class Meta:
        model = QuizAttempt
        fields = [
            "id", "quiz", "quiz_title", "subject_name", "status",
            "question_order", "started_at", "expires_at", "submitted_at",
            "score", "max_score", "correct_count", "wrong_count", "unanswered_count",
        ]


class SmartRevisionItemSerializer(serializers.ModelSerializer):
    prompt = serializers.CharField(source="question.prompt", read_only=True)
    explanation = serializers.CharField(source="question.explanation", read_only=True)
    question_type = serializers.CharField(source="question.question_type", read_only=True)
    correct_answer_summary = serializers.SerializerMethodField()

    class Meta:
        model = SmartRevisionItem
        fields = [
            "id", "question", "subject_name", "prompt", "explanation",
            "question_type", "correct_answer_summary",
            "repetition_count", "interval_days", "ease_factor",
            "next_review_at", "last_reviewed_at", "is_mastered",
        ]

    def get_correct_answer_summary(self, obj):
        q = obj.question
        if q.expected_answer:
            return q.expected_answer
        correct = [o.text for o in q.options.filter(is_correct=True)]
        if correct:
            return ", ".join(correct)
        if q.matching_pairs:
            return "; ".join(f"{p.get('left')} -> {p.get('right')}" for p in q.matching_pairs)
        return ""
