import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.flashcards.services import calculate_sm2_schedule
from apps.quizzes.models import QuestionOption, Quiz, QuizQuestion


class TestSpacedRepetitionSM2:
    def test_sm2_intervals_and_reset(self):
        now = timezone.now()
        s1 = calculate_sm2_schedule(quality=4, repetition_count=0, interval_days=0, ease_factor=2.5, now=now)
        assert s1["was_correct"] is True
        assert s1["repetition_count"] == 1
        assert s1["interval_days"] == 1

        s2 = calculate_sm2_schedule(quality=4, repetition_count=1, interval_days=1, ease_factor=s1["ease_factor"], now=now)
        assert s2["repetition_count"] == 2
        assert s2["interval_days"] == 6

        s3 = calculate_sm2_schedule(quality=5, repetition_count=2, interval_days=6, ease_factor=s2["ease_factor"], now=now)
        assert s3["repetition_count"] == 3
        assert s3["interval_days"] >= 14

        fail = calculate_sm2_schedule(quality=1, repetition_count=3, interval_days=15, ease_factor=1.3, now=now)
        assert fail["was_correct"] is False
        assert fail["repetition_count"] == 0
        assert fail["interval_days"] == 1
        assert fail["ease_factor"] >= 1.3


@pytest.mark.django_db
class TestFullStudentJourneyIntegration:
    def test_end_to_end_student_workflow(self):
        client = APIClient()

        # 1. Register & 2. Log in
        reg = client.post(
            "/api/v1/auth/register/",
            {"email": "journey@studlife.edu", "full_name": "Journey Student", "password": "StrongPassword!123"},
            format="json",
        )
        assert reg.status_code == 201
        token = reg.data["tokens"]["access"]
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        # 3. Complete profile
        prof = client.patch(
            "/api/v1/auth/profile/",
            {"department_name": "AI & Data Science", "course_name": "B.Tech AIDS", "semester_number": 5},
            format="json",
        )
        assert prof.status_code == 200
        assert prof.data["is_profile_completed"] is True

        # 4. Upload study material
        mat = client.post(
            "/api/v1/library/materials/",
            {"title": "Graph Algorithms Cheat Sheet", "subject_name": "Algorithms", "text_excerpt": "BFS explores level by level."},
            format="json",
        )
        assert mat.status_code == 201

        # 5. Create Smart Note
        note = client.post(
            "/api/v1/notes/items/",
            {"title": "BFS vs DFS", "subject_name": "Algorithms", "content_html": "<p>BFS: Uses a queue for shortest unweighted paths.</p>"},
            format="json",
        )
        assert note.status_code == 201

        # 6. Create Flashcard deck & generate from note
        deck = client.post("/api/v1/flashcards/decks/", {"title": "Algorithms Deck", "subject_name": "Algorithms"}, format="json")
        assert deck.status_code == 201
        gen = client.post(f"/api/v1/flashcards/decks/{deck.data['id']}/generate_from_note/", {"note_id": note.data["id"]}, format="json")
        assert gen.status_code == 201
        assert len(gen.data) >= 1

        # 7. Take a quiz & 8. Review results & 9. Smart revision
        teacher = User.objects.create_user(email="inst_t@studlife.edu", password="StrongPassword!123", full_name="Mentor", role="teacher")
        qz = Quiz.objects.create(created_by=teacher, title="Algo Quick Check", subject_name="Algorithms")
        qq = QuizQuestion.objects.create(quiz=qz, question_type="single_choice", prompt="Which structure does BFS use?", marks=1.0)
        QuestionOption.objects.create(question=qq, text="Queue", is_correct=True)
        wrong_opt = QuestionOption.objects.create(question=qq, text="Stack", is_correct=False)

        start = client.post(f"/api/v1/quizzes/quizzes/{qz.id}/start/")
        att_id = start.data["attempt"]["id"]
        res = client.post(
            f"/api/v1/quizzes/attempts/{att_id}/submit/",
            {"answers": [{"question_id": str(qq.id), "selected_option_ids": [str(wrong_opt.id)]}]},
            format="json",
        )
        assert res.status_code == 200
        rev = client.get("/api/v1/quizzes/smart-revision/due/")
        assert rev.status_code == 200
        assert len(rev.data) == 1

        # 10. Create Word document & 11. Export PDF
        wdoc = client.post("/api/v1/docstudio/word/", {"title": "Seminar Doc", "content_html": "<p>Final report</p>"}, format="json")
        assert wdoc.status_code == 201
        wpdf = client.get(f"/api/v1/docstudio/word/{wdoc.data['id']}/export_pdf/")
        assert wpdf.status_code == 200

        # 12. Create study group
        grp = client.post("/api/v1/groups/", {"name": "Algo Study Circle", "subject_name": "Algorithms"}, format="json")
        assert grp.status_code == 201

        # 13. Create project
        proj = client.post("/api/v1/projects/", {"title": "Route Optimizer", "subject_name": "Algorithms"}, format="json")
        assert proj.status_code == 201

        # 14. Track career application & check Dashboard + Learning DNA + AI Assistant
        app_resp = client.post(
            "/api/v1/career/applications/",
            {"company_name": "OpenTech Labs", "role_title": "SWE Intern", "status": "applied"},
            format="json",
        )
        assert app_resp.status_code == 201

        conv = client.post("/api/v1/ai/conversations/", {"title": "BFS Help", "language": "en"}, format="json")
        assert conv.status_code == 201
        ask = client.post(f"/api/v1/ai/conversations/{conv.data['id']}/ask/", {"prompt": "Explain BFS queue"}, format="json")
        assert ask.status_code == 201

        dash = client.get("/api/v1/dashboard/overview/")
        assert dash.status_code == 200
        assert dash.data["metrics"]["quizzes_completed"] == 1
        assert dash.data["metrics"]["xp"]["total_xp"] > 0
