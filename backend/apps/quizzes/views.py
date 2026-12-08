import random
from datetime import timedelta
from django.db import transaction
from django.db.models import Avg, Count, Max
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.permissions import IsTeacher
from .models import (
    QuestionOption, Quiz, QuizAnswer, QuizAttempt,
    QuizQuestion, SmartRevisionItem,
)
from .serializers import (
    QuizAnswerSaveSerializer, QuizAttemptSerializer,
    QuizQuestionDeliverySerializer, QuizQuestionManageSerializer,
    QuizSerializer, SmartRevisionItemSerializer,
)
from .services import finalize_quiz_attempt, review_smart_revision_item


class QuizViewSet(viewsets.ModelViewSet):
    serializer_class = QuizSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["subject_name", "topic_name", "difficulty", "is_daily_challenge", "is_published"]
    search_fields = ["title", "subject_name", "topic_name", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = Quiz.objects.select_related("created_by").prefetch_related("questions")
        if user.role in ("teacher", "institution_admin", "super_admin"):
            return qs
        return qs.filter(is_published=True)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, institution=self.request.user.institution)

    def perform_update(self, serializer):
        instance = self.get_object()
        if instance.created_by != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the creator can modify this quiz.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.created_by != self.request.user and self.request.user.role != "super_admin":
            raise PermissionDenied("Only the creator can delete this quiz.")
        instance.delete()

    @action(detail=True, methods=["get", "post"])
    def questions(self, request, pk=None):
        quiz = self.get_object()
        if request.method == "GET":
            if quiz.created_by == request.user or request.user.role in ("teacher", "institution_admin", "super_admin"):
                return Response(QuizQuestionManageSerializer(quiz.questions.prefetch_related("options"), many=True).data)
            return Response(QuizQuestionDeliverySerializer(quiz.questions.prefetch_related("options"), many=True).data)

        if quiz.created_by != request.user and request.user.role != "super_admin":
            raise PermissionDenied("Only the quiz creator can add questions.")

        serializer = QuizQuestionManageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        options_data = serializer.validated_data.pop("options", [])
        with transaction.atomic():
            q = QuizQuestion.objects.create(quiz=quiz, **serializer.validated_data)
            for idx, opt in enumerate(options_data):
                QuestionOption.objects.create(
                    question=q,
                    text=opt["text"],
                    is_correct=opt.get("is_correct", False),
                    order_index=opt.get("order_index", idx),
                )
        return Response(QuizQuestionManageSerializer(q).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        quiz = self.get_object()
        questions = list(quiz.questions.prefetch_related("options").all())
        if not questions:
            return Response({"detail": "This quiz has no questions yet."}, status=status.HTTP_400_BAD_REQUEST)

        # Resume in-progress attempt if not expired
        existing = QuizAttempt.objects.filter(quiz=quiz, user=request.user, status="in_progress").first()
        if existing:
            if existing.expires_at and timezone.now() > existing.expires_at:
                finalize_quiz_attempt(existing, expired=True)
            else:
                q_map = {str(q.id): q for q in questions}
                ordered = [q_map[qid] for qid in existing.question_order if qid in q_map] or questions
                saved = list(existing.answers.values("question_id", "selected_option_ids", "text_response", "matching_response", "is_marked_for_review"))
                return Response({
                    "attempt": QuizAttemptSerializer(existing).data,
                    "questions": QuizQuestionDeliverySerializer(ordered, many=True).data,
                    "saved_answers": saved,
                })

        q_ids = [str(q.id) for q in questions]
        if quiz.randomize_questions:
            random.shuffle(q_ids)

        now = timezone.now()
        expires_at = now + timedelta(minutes=quiz.time_limit_minutes) if quiz.time_limit_minutes else None
        attempt = QuizAttempt.objects.create(
            quiz=quiz,
            user=request.user,
            question_order=q_ids,
            started_at=now,
            expires_at=expires_at,
        )
        q_map = {str(q.id): q for q in questions}
        ordered = [q_map[qid] for qid in q_ids]
        return Response({
            "attempt": QuizAttemptSerializer(attempt).data,
            "questions": QuizQuestionDeliverySerializer(ordered, many=True).data,
            "saved_answers": [],
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def leaderboard(self, request):
        rows = (
            QuizAttempt.objects.filter(status__in=["submitted", "expired"])
            .values("user__id", "user__full_name")
            .annotate(
                attempts_count=Count("id"),
                best_score=Max("score"),
                avg_score=Avg("score"),
            )
            .order_by("-best_score", "-avg_score")[:20]
        )
        return Response(list(rows))


class QuizAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = QuizAttemptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return QuizAttempt.objects.filter(user=self.request.user).select_related("quiz")

    @action(detail=True, methods=["post"])
    def save_answer(self, request, pk=None):
        attempt = self.get_object()
        if attempt.status != "in_progress":
            return Response({"detail": "Attempt is already closed."}, status=status.HTTP_409_CONFLICT)
        if attempt.expires_at and timezone.now() > attempt.expires_at:
            finalize_quiz_attempt(attempt, expired=True)
            return Response({"detail": "Quiz attempt time has expired and was auto-submitted."}, status=status.HTTP_409_CONFLICT)

        serializer = QuizAnswerSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        question = QuizQuestion.objects.filter(id=data["question_id"], quiz=attempt.quiz).first()
        if not question:
            return Response({"detail": "Question does not belong to this quiz."}, status=status.HTTP_400_BAD_REQUEST)

        ans, _ = QuizAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={
                "selected_option_ids": [str(x) for x in data["selected_option_ids"]],
                "text_response": data["text_response"],
                "matching_response": data["matching_response"],
                "is_marked_for_review": data["is_marked_for_review"],
            },
        )
        return Response({"saved": True, "question_id": str(question.id), "marked": ans.is_marked_for_review})

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        attempt = self.get_object()
        if attempt.status != "in_progress":
            return Response({"detail": "This attempt has already been submitted."}, status=status.HTTP_409_CONFLICT)

        # Optional batch answers on submit
        batch_answers = request.data.get("answers")
        expired = bool(attempt.expires_at and timezone.now() > attempt.expires_at)

        if not expired and isinstance(batch_answers, list):
            for raw in batch_answers:
                ser = QuizAnswerSaveSerializer(data=raw)
                if ser.is_valid():
                    d = ser.validated_data
                    q = QuizQuestion.objects.filter(id=d["question_id"], quiz=attempt.quiz).first()
                    if q:
                        QuizAnswer.objects.update_or_create(
                            attempt=attempt,
                            question=q,
                            defaults={
                                "selected_option_ids": [str(x) for x in d["selected_option_ids"]],
                                "text_response": d["text_response"],
                                "matching_response": d["matching_response"],
                                "is_marked_for_review": d["is_marked_for_review"],
                            },
                        )

        finalized = finalize_quiz_attempt(attempt, expired=expired)
        return self.results(request, pk=finalized.id)

    @action(detail=True, methods=["get"])
    def results(self, request, pk=None):
        attempt = self.get_object()
        if attempt.status == "in_progress":
            return Response({"detail": "Submit the attempt before viewing answers and explanations."}, status=400)

        questions = attempt.quiz.questions.prefetch_related("options").all()
        ans_map = {str(a.question_id): a for a in attempt.answers.all()}
        breakdown = []
        for q in questions:
            ans = ans_map.get(str(q.id))
            correct_opts = [str(o.id) for o in q.options.all() if o.is_correct]
            breakdown.append({
                "question_id": str(q.id),
                "prompt": q.prompt,
                "question_type": q.question_type,
                "marks": q.marks,
                "marks_awarded": ans.marks_awarded if ans else 0.0,
                "is_correct": ans.is_correct if ans else False,
                "selected_option_ids": ans.selected_option_ids if ans else [],
                "text_response": ans.text_response if ans else "",
                "correct_option_ids": correct_opts,
                "expected_answer": q.expected_answer,
                "matching_pairs": q.matching_pairs,
                "options": [{"id": str(o.id), "text": o.text, "is_correct": o.is_correct} for o in q.options.all()],
                "explanation": q.explanation,
            })

        return Response({
            "attempt": QuizAttemptSerializer(attempt).data,
            "breakdown": breakdown,
        })


class SmartRevisionViewSet(viewsets.ModelViewSet):
    serializer_class = SmartRevisionItemSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return SmartRevisionItem.objects.filter(user=self.request.user).select_related("question").prefetch_related("question__options")

    @action(detail=False, methods=["get"])
    def due(self, request):
        qs = self.get_queryset().filter(next_review_at__lte=timezone.now(), is_mastered=False)
        return Response(SmartRevisionItemSerializer(qs, many=True).data)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        item = self.get_object()
        try:
            quality = int(request.data.get("quality", 4))
            if not 0 <= quality <= 5:
                raise ValueError()
        except (TypeError, ValueError):
            return Response({"detail": "Quality must be 0..5."}, status=400)
        updated = review_smart_revision_item(item, quality)
        return Response(SmartRevisionItemSerializer(updated).data)
