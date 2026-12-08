import random
from datetime import timedelta
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.permissions import IsTeacher
from apps.notifications.services import notify_user
from .models import (
    ExamAnswer, ExamAttempt, Examination, ExamInvitation,
    ExamOption, ExamQuestion, ExamSection,
)
from .serializers import (
    ExamAttemptSerializer, ExaminationSerializer,
    ExamQuestionDeliverySerializer, ExamQuestionManageSerializer,
    ExamSectionSerializer,
)
from .services import finalize_exam_attempt, recompute_exam_attempt_totals


class ExaminationViewSet(viewsets.ModelViewSet):
    serializer_class = ExaminationSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["subject_name", "access_mode", "is_published"]
    search_fields = ["title", "subject_name", "instructions"]

    def get_permissions(self):
        if self.action in ["create", "update", "partial_update", "destroy", "sections", "questions", "submissions", "invite"]:
            return [IsTeacher()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = Examination.objects.select_related("created_by").prefetch_related("questions")
        if user.role == "super_admin":
            return qs
        if user.role in ("teacher", "institution_admin"):
            if user.institution_id:
                return qs.filter(Q(created_by=user) | Q(institution_id=user.institution_id))
            return qs.filter(created_by=user)
        # Students see published open exams, their institution exams, or invited exams
        return qs.filter(is_published=True).filter(
            Q(access_mode="public")
            | Q(access_mode="institution", institution_id=user.institution_id)
            | Q(invitations__student=user)
        ).distinct()

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, institution=self.request.user.institution)

    def perform_update(self, serializer):
        exam = self.get_object()
        if exam.created_by != self.request.user and self.request.user.role not in ("institution_admin", "super_admin"):
            raise PermissionDenied("Only the exam creator or an admin can modify this examination.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.created_by != self.request.user and self.request.user.role not in ("institution_admin", "super_admin"):
            raise PermissionDenied("Only the exam creator or an admin can delete this examination.")
        instance.delete()

    @action(detail=True, methods=["get", "post"])
    def sections(self, request, pk=None):
        exam = self.get_object()
        if request.method == "GET":
            return Response(ExamSectionSerializer(exam.sections.all(), many=True).data)
        if exam.created_by != request.user and request.user.role != "super_admin":
            raise PermissionDenied("Only the creator can modify sections.")
        ser = ExamSectionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        sec = ser.save(examination=exam)
        return Response(ExamSectionSerializer(sec).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"])
    def questions(self, request, pk=None):
        exam = self.get_object()
        if request.method == "GET":
            return Response(ExamQuestionManageSerializer(exam.questions.prefetch_related("options"), many=True).data)
        if exam.created_by != request.user and request.user.role != "super_admin":
            raise PermissionDenied("Only the creator can add exam questions.")
        ser = ExamQuestionManageSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        options_data = ser.validated_data.pop("options", [])
        with transaction.atomic():
            q = ExamQuestion.objects.create(examination=exam, **ser.validated_data)
            for idx, opt in enumerate(options_data):
                ExamOption.objects.create(
                    question=q,
                    text=opt["text"],
                    is_correct=opt.get("is_correct", False),
                    order_index=opt.get("order_index", idx),
                )
        return Response(ExamQuestionManageSerializer(q).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def invite(self, request, pk=None):
        exam = self.get_object()
        if exam.created_by != request.user and request.user.role not in ("institution_admin", "super_admin"):
            raise PermissionDenied("Only the exam creator or an admin can invite students.")
        student_id = request.data.get("student_id")
        if not student_id:
            return Response({"detail": "student_id is required."}, status=400)
        inv, _ = ExamInvitation.objects.get_or_create(
            examination=exam, student_id=student_id, defaults={"invited_by": request.user}
        )
        notify_user(inv.student, "New Examination Invitation", f"You are invited to take: {exam.title}", category="exam", action_url="/exams")
        return Response({"invited": True, "student_id": str(student_id)})

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        exam = self.get_object()
        now = timezone.now()

        if exam.access_mode == "invite_only":
            code = (request.data.get("invite_code") or "").strip()
            invited = ExamInvitation.objects.filter(examination=exam, student=request.user).exists()
            if not invited and (not exam.invite_code or code != exam.invite_code):
                raise PermissionDenied("Valid invitation or invite code required for this examination.")

        if exam.scheduled_start and now < exam.scheduled_start:
            return Response({"detail": "This examination has not started yet."}, status=400)
        if exam.scheduled_end and now > exam.scheduled_end:
            return Response({"detail": "The scheduled window for this examination has closed."}, status=400)

        questions = list(exam.questions.prefetch_related("options", "section").all())
        if not questions:
            return Response({"detail": "Examination has no questions."}, status=400)

        in_progress = ExamAttempt.objects.filter(examination=exam, student=request.user, status="in_progress").first()
        if in_progress:
            if now > in_progress.expires_at:
                finalize_exam_attempt(in_progress, expired=True)
            else:
                q_map = {str(q.id): q for q in questions}
                ordered = [q_map[qid] for qid in in_progress.question_order if qid in q_map] or questions
                saved = list(in_progress.answers.values("question_id", "selected_option_ids", "descriptive_text"))
                return Response({
                    "attempt": ExamAttemptSerializer(in_progress).data,
                    "questions": ExamQuestionDeliverySerializer(ordered, many=True).data,
                    "saved_answers": saved,
                })

        completed_count = ExamAttempt.objects.filter(examination=exam, student=request.user).count()
        if completed_count >= exam.max_attempts:
            return Response({"detail": f"Maximum attempts ({exam.max_attempts}) reached."}, status=status.HTTP_403_FORBIDDEN)

        q_ids = [str(q.id) for q in questions]
        if exam.randomize_questions:
            random.shuffle(q_ids)

        expires_at = now + timedelta(minutes=exam.duration_minutes)
        if exam.scheduled_end and exam.scheduled_end < expires_at:
            expires_at = exam.scheduled_end

        attempt = ExamAttempt.objects.create(
            examination=exam,
            student=request.user,
            attempt_number=completed_count + 1,
            question_order=q_ids,
            started_at=now,
            expires_at=expires_at,
        )
        q_map = {str(q.id): q for q in questions}
        ordered = [q_map[qid] for qid in q_ids]
        return Response({
            "attempt": ExamAttemptSerializer(attempt).data,
            "questions": ExamQuestionDeliverySerializer(ordered, many=True).data,
            "saved_answers": [],
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def submissions(self, request, pk=None):
        exam = self.get_object()
        if exam.created_by != request.user and request.user.role not in ("institution_admin", "super_admin"):
            raise PermissionDenied("Only the instructor or admin can view all submissions.")
        attempts = ExamAttempt.objects.filter(examination=exam).select_related("student", "examination")
        return Response(ExamAttemptSerializer(attempts, many=True).data)


class ExamAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ExamAttemptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = ExamAttempt.objects.select_related("examination", "student")
        if user.role == "super_admin":
            return qs
        if user.role in ("teacher", "institution_admin"):
            return qs.filter(Q(student=user) | Q(examination__created_by=user))
        return qs.filter(student=user)

    @action(detail=True, methods=["post"])
    def save_answer(self, request, pk=None):
        attempt = self.get_object()
        if attempt.student != request.user:
            raise PermissionDenied("You cannot modify another student's attempt.")
        if attempt.status != "in_progress":
            return Response({"detail": "Attempt is already submitted and immutable."}, status=status.HTTP_409_CONFLICT)
        if timezone.now() > attempt.expires_at:
            finalize_exam_attempt(attempt, expired=True)
            return Response({"detail": "Exam time expired and was auto-submitted."}, status=status.HTTP_409_CONFLICT)

        q_id = request.data.get("question_id")
        question = ExamQuestion.objects.filter(id=q_id, examination=attempt.examination).first()
        if not question:
            return Response({"detail": "Invalid question ID for this examination."}, status=400)

        ExamAnswer.objects.update_or_create(
            attempt=attempt,
            question=question,
            defaults={
                "selected_option_ids": [str(x) for x in request.data.get("selected_option_ids", [])],
                "descriptive_text": request.data.get("descriptive_text", ""),
            },
        )
        return Response({"saved": True, "question_id": str(question.id)})

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        attempt = self.get_object()
        if attempt.student != request.user:
            raise PermissionDenied("You cannot submit another student's attempt.")
        if attempt.status != "in_progress":
            return Response({"detail": "This examination attempt has already been submitted."}, status=status.HTTP_409_CONFLICT)

        expired = timezone.now() > attempt.expires_at
        if not expired and isinstance(request.data.get("answers"), list):
            for item in request.data["answers"]:
                q = ExamQuestion.objects.filter(id=item.get("question_id"), examination=attempt.examination).first()
                if q:
                    ExamAnswer.objects.update_or_create(
                        attempt=attempt,
                        question=q,
                        defaults={
                            "selected_option_ids": [str(x) for x in item.get("selected_option_ids", [])],
                            "descriptive_text": item.get("descriptive_text", ""),
                        },
                    )

        finalized = finalize_exam_attempt(attempt, expired=expired)
        return Response(ExamAttemptSerializer(finalized).data)

    @action(detail=True, methods=["get"])
    def scorecard(self, request, pk=None):
        attempt = self.get_object()
        if attempt.status == "in_progress":
            return Response({"detail": "Scorecard is available after submission."}, status=400)
        answers = list(
            attempt.answers.select_related("question").values(
                "id", "question_id", "question__prompt", "question__question_type",
                "question__marks", "selected_option_ids", "descriptive_text",
                "marks_awarded", "is_graded", "teacher_feedback",
            )
        )
        return Response({
            "attempt": ExamAttemptSerializer(attempt).data,
            "answers": answers,
            "immutable_snapshot": attempt.immutable_snapshot,
        })

    @action(detail=True, methods=["post"], permission_classes=[IsTeacher])
    def grade_descriptive(self, request, pk=None):
        attempt = self.get_object()
        if attempt.examination.created_by != request.user and request.user.role != "super_admin":
            raise PermissionDenied("Only the examination creator can grade descriptive responses.")

        grades = request.data.get("grades", [])
        if not isinstance(grades, list) or not grades:
            return Response({"detail": "Provide a non-empty list of grades."}, status=400)

        for g in grades:
            q_id = g.get("question_id")
            ans = ExamAnswer.objects.filter(attempt=attempt, question_id=q_id).select_related("question").first()
            if not ans:
                continue
            try:
                awarded = float(g.get("marks_awarded", 0))
            except (TypeError, ValueError):
                return Response({"detail": "Invalid marks value."}, status=400)
            if awarded < 0 or awarded > ans.question.marks:
                return Response({"detail": f"Marks must be between 0 and {ans.question.marks}."}, status=400)
            ans.marks_awarded = awarded
            ans.teacher_feedback = g.get("teacher_feedback", "")
            ans.is_graded = True
            ans.save(update_fields=["marks_awarded", "teacher_feedback", "is_graded", "updated_at"])

        updated = recompute_exam_attempt_totals(attempt)
        notify_user(
            updated.student,
            "Examination Evaluated",
            f"Your descriptive responses for {updated.examination.title} have been graded.",
            category="exam",
            action_url="/exams",
        )
        return Response(ExamAttemptSerializer(updated).data)
