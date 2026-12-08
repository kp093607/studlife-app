from collections import defaultdict
from datetime import timedelta
from django.db.models import Sum
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsTeacher
from apps.examinations.models import ExamAttempt
from apps.flashcards.models import Flashcard, FlashcardReview
from apps.notes.models import Note
from apps.planner.models import StudySession
from apps.planner.views import compute_study_streak
from apps.quizzes.models import QuizAnswer, QuizAttempt, SmartRevisionItem


def compute_learning_dna(user) -> dict:
    """Compute real Learning DNA metrics from actual database activity."""
    quiz_attempts = list(
        QuizAttempt.objects.filter(user=user, status__in=["submitted", "expired"]).select_related("quiz")
    )
    exam_attempts = list(
        ExamAttempt.objects.filter(student=user, status__in=["submitted", "expired", "evaluated"]).select_related("examination")
    )
    study_sessions = list(StudySession.objects.filter(owner=user, is_completed=True))
    total_study_minutes = sum(s.duration_minutes for s in study_sessions)

    # Subject-wise quiz accuracy
    subject_stats = defaultdict(lambda: {"correct": 0, "total": 0, "attempts": 0})
    for qa in quiz_attempts:
        subj = qa.quiz.subject_name or "General"
        subject_stats[subj]["correct"] += qa.correct_count
        subject_stats[subj]["total"] += qa.correct_count + qa.wrong_count + qa.unanswered_count
        subject_stats[subj]["attempts"] += 1

    subject_breakdown = []
    strong_topics = []
    weak_topics = []
    for subj, st in subject_stats.items():
        acc = round((st["correct"] / st["total"]) * 100.0, 1) if st["total"] > 0 else 0.0
        subject_breakdown.append({
            "subject": subj,
            "accuracy_percent": acc,
            "questions_answered": st["total"],
            "attempts": st["attempts"],
        })
        # Only label strong/weak when sufficient data exists (>= 3 questions answered)
        if st["total"] >= 3:
            if acc >= 75.0:
                strong_topics.append({"subject": subj, "accuracy_percent": acc})
            elif acc < 60.0:
                weak_topics.append({"subject": subj, "accuracy_percent": acc})

    # 7-day study consistency
    today = timezone.now().date()
    consistency = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        mins = sum(s.duration_minutes for s in study_sessions if s.started_at.date() == day)
        consistency.append({"date": day.isoformat(), "minutes": mins})

    quiz_trend = [
        {
            "title": qa.quiz.title,
            "date": qa.submitted_at.date().isoformat() if qa.submitted_at else qa.started_at.date().isoformat(),
            "score_percent": round((qa.score / qa.max_score) * 100.0, 1) if qa.max_score > 0 else 0.0,
        }
        for qa in reversed(quiz_attempts[:10])
    ]

    exam_performance = [
        {
            "title": ea.examination.title,
            "total_score": ea.total_score,
            "max_score": ea.max_score,
            "is_passed": ea.is_passed,
            "status": ea.status,
        }
        for ea in exam_attempts[:10]
    ]

    total_revisions = SmartRevisionItem.objects.filter(user=user).count()
    mastered_revisions = SmartRevisionItem.objects.filter(user=user, is_mastered=True).count()
    due_flashcards = Flashcard.objects.filter(owner=user, next_review_at__lte=timezone.now()).count()
    reviews_count = FlashcardReview.objects.filter(user=user).count()

    return {
        "has_sufficient_data": len(quiz_attempts) > 0 or len(study_sessions) > 0 or len(exam_attempts) > 0,
        "summary": {
            "total_study_minutes": total_study_minutes,
            "study_streak_days": compute_study_streak(user),
            "quizzes_completed": len(quiz_attempts),
            "exams_taken": len(exam_attempts),
            "notes_count": Note.objects.filter(owner=user, is_archived=False).count(),
            "flashcard_reviews": reviews_count,
            "due_flashcards": due_flashcards,
            "revision_total": total_revisions,
            "revision_mastered": mastered_revisions,
        },
        "subject_breakdown": subject_breakdown,
        "strong_topics": strong_topics,
        "weak_topics": weak_topics,
        "sufficient_topic_threshold": 3,
        "study_consistency_7d": consistency,
        "quiz_trend": quiz_trend,
        "exam_performance": exam_performance,
    }


class LearningDNAView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(compute_learning_dna(request.user))


class TeacherAnalyticsView(APIView):
    """Subject & examination analytics for teachers."""

    permission_classes = [IsTeacher]

    def get(self, request):
        from apps.examinations.models import Examination
        from apps.quizzes.models import Quiz

        my_exams = Examination.objects.filter(created_by=request.user)
        my_quizzes = Quiz.objects.filter(created_by=request.user)
        exam_attempts = ExamAttempt.objects.filter(examination__created_by=request.user)
        pending_grading = exam_attempts.filter(status="submitted", requires_manual_grading=True).count()

        return Response({
            "created_quizzes": my_quizzes.count(),
            "created_examinations": my_exams.count(),
            "total_exam_submissions": exam_attempts.count(),
            "pending_descriptive_grading": pending_grading,
        })
