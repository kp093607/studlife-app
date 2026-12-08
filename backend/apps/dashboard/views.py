from django.db.models import Sum
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import UserSerializer
from apps.analytics.views import compute_learning_dna
from apps.docstudio.models import PresentationDeck, SpreadsheetWorkbook, WordDocument
from apps.examinations.models import Examination
from apps.flashcards.models import Flashcard
from apps.gamification.models import XPTransaction
from apps.gamification.services import calculate_level
from apps.library.models import StudyMaterial
from apps.notes.models import Note
from apps.notifications.models import Notification
from apps.planner.models import StudySession, StudyTask, TimetableSlot
from apps.quizzes.models import QuizAttempt, SmartRevisionItem
from .models import DEFAULT_WIDGETS, DashboardPreference


class DashboardOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        now = timezone.now()
        today = now.date()
        weekday = today.weekday()

        pref, _ = DashboardPreference.objects.get_or_create(
            user=user, defaults={"widgets": DEFAULT_WIDGETS}
        )

        # Today's schedule
        today_schedule = list(
            TimetableSlot.objects.filter(owner=user, day_of_week=weekday).values(
                "id", "subject_name", "title", "start_time", "end_time", "location", "color_hex"
            )
        )

        # Upcoming deadlines & pending assignments
        pending_tasks = list(
            StudyTask.objects.filter(owner=user, status__in=["todo", "in_progress"])
            .order_by("due_date")[:8]
            .values("id", "title", "subject_name", "task_type", "priority", "status", "due_date")
        )
        pending_assignments = [t for t in pending_tasks if t["task_type"] == "assignment"]

        # Upcoming exams
        upcoming_exams = list(
            Examination.objects.filter(is_published=True)
            .filter(scheduled_end__gte=now)
            .order_by("scheduled_start")[:5]
            .values("id", "title", "subject_name", "duration_minutes", "scheduled_start", "scheduled_end")
        )

        # Today's study time & daily goal
        today_minutes = (
            StudySession.objects.filter(owner=user, is_completed=True, started_at__date=today)
            .aggregate(total=Sum("duration_minutes"))["total"]
            or 0
        )

        # Recent documents & notes
        recent_notes = list(
            Note.objects.filter(owner=user, is_archived=False)[:5].values(
                "id", "title", "subject_name", "updated_at", "is_pinned"
            )
        )
        recent_word = [
            {"id": str(d.id), "title": d.title, "kind": "Word", "updated_at": d.updated_at}
            for d in WordDocument.objects.filter(owner=user)[:3]
        ]
        recent_excel = [
            {"id": str(d.id), "title": d.title, "kind": "Excel", "updated_at": d.updated_at}
            for d in SpreadsheetWorkbook.objects.filter(owner=user)[:3]
        ]
        recent_ppt = [
            {"id": str(d.id), "title": d.title, "kind": "PPT", "updated_at": d.updated_at}
            for d in PresentationDeck.objects.filter(owner=user)[:3]
        ]
        recent_documents = sorted(
            recent_word + recent_excel + recent_ppt, key=lambda x: x["updated_at"], reverse=True
        )[:6]

        recent_materials = list(
            StudyMaterial.objects.filter(status="approved")[:5].values(
                "id", "title", "subject_name", "file_type", "average_rating", "created_at"
            )
        )

        recent_quiz_results = [
            {
                "id": str(qa.id),
                "quiz_id": str(qa.quiz_id),
                "quiz_title": qa.quiz.title,
                "subject_name": qa.quiz.subject_name,
                "score": qa.score,
                "max_score": qa.max_score,
                "submitted_at": qa.submitted_at,
            }
            for qa in QuizAttempt.objects.filter(user=user, status__in=["submitted", "expired"]).select_related("quiz")[:5]
        ]

        dna = compute_learning_dna(user)
        total_xp = XPTransaction.objects.filter(user=user).aggregate(total=Sum("points"))["total"] or 0
        level_info = calculate_level(total_xp)

        notifications = list(
            Notification.objects.filter(recipient=user)[:5].values(
                "id", "title", "message", "category", "is_read", "action_url", "created_at"
            )
        )
        unread_notifications = Notification.objects.filter(recipient=user, is_read=False).count()

        # Real recommended next activities
        due_cards = Flashcard.objects.filter(owner=user, next_review_at__lte=now).count()
        due_revisions = SmartRevisionItem.objects.filter(user=user, next_review_at__lte=now, is_mastered=False).count()
        recommendations = []
        if due_cards > 0:
            recommendations.append({
                "title": f"Review {due_cards} due flashcard(s)",
                "description": "Strengthen long-term recall with spaced repetition.",
                "route": "/flashcards",
                "action_label": "Start Review",
            })
        if due_revisions > 0:
            recommendations.append({
                "title": f"Complete {due_revisions} smart revision item(s)",
                "description": "Revisit missed quiz questions scheduled for today.",
                "route": "/quizzes",
                "action_label": "Revise Now",
            })
        if pending_tasks:
            recommendations.append({
                "title": f"Focus on '{pending_tasks[0]['title']}'",
                "description": "Launch a Pomodoro session in your Study Planner.",
                "route": "/planner",
                "action_label": "Open Planner",
            })
        if not recommendations:
            recommendations.append({
                "title": "Create your first Smart Note or Flashcard Deck",
                "description": "Build your personal study workspace and start tracking progress.",
                "route": "/notes",
                "action_label": "Create Note",
            })

        return Response({
            "user": UserSerializer(user).data,
            "today_schedule": today_schedule,
            "upcoming_deadlines": pending_tasks,
            "pending_assignments": pending_assignments,
            "upcoming_exams": upcoming_exams,
            "daily_goal": {
                "target_minutes": user.daily_study_goal_minutes,
                "completed_minutes": today_minutes,
                "progress_percent": min(100, round((today_minutes / max(1, user.daily_study_goal_minutes)) * 100)),
            },
            "metrics": {
                "study_streak_days": dna["summary"]["study_streak_days"],
                "total_learning_minutes": dna["summary"]["total_study_minutes"],
                "quizzes_completed": dna["summary"]["quizzes_completed"],
                "notes_count": dna["summary"]["notes_count"],
                "due_flashcards": due_cards,
                "xp": level_info,
            },
            "recent_documents": recent_documents,
            "recent_notes": recent_notes,
            "recent_materials": recent_materials,
            "recent_quiz_results": recent_quiz_results,
            "weak_topics": dna["weak_topics"],
            "strong_topics": dna["strong_topics"],
            "notifications": notifications,
            "unread_notifications": unread_notifications,
            "recommended_activities": recommendations,
            "widgets": pref.widgets or DEFAULT_WIDGETS,
        })


class DashboardWidgetPreferenceView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        widgets = request.data.get("widgets")
        if not isinstance(widgets, list):
            return Response({"detail": "widgets must be a list."}, status=400)
        pref, _ = DashboardPreference.objects.get_or_create(
            user=request.user, defaults={"widgets": DEFAULT_WIDGETS}
        )
        pref.widgets = widgets
        pref.save(update_fields=["widgets", "updated_at"])
        return Response({"widgets": pref.widgets})
