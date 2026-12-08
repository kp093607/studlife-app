from datetime import timedelta
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.examinations.models import ExamAttempt, Examination, ExamOption, ExamQuestion
from apps.quizzes.models import QuestionOption, Quiz, QuizAttempt, QuizQuestion, SmartRevisionItem


@pytest.mark.django_db
class TestQuizAndExamEngines:
    def test_quiz_scoring_negative_marking_partial_credit_and_security(self):
        teacher = User.objects.create_user(email="t1@studlife.edu", password="StrongPassword!123", full_name="Prof T", role="teacher")
        student = User.objects.create_user(email="st1@studlife.edu", password="StrongPassword!123", full_name="Stud S", role="student")

        quiz = Quiz.objects.create(
            created_by=teacher,
            title="OS Fundamentals",
            subject_name="Operating Systems",
            time_limit_minutes=15,
            negative_marking_enabled=True,
            allow_partial_credit=True,
        )
        q1 = QuizQuestion.objects.create(quiz=quiz, question_type="single_choice", prompt="What is a mutex?", marks=2.0, negative_marks=0.5)
        o1a = QuestionOption.objects.create(question=q1, text="Mutual exclusion lock", is_correct=True)
        o1b = QuestionOption.objects.create(question=q1, text="CPU cache", is_correct=False)

        q2 = QuizQuestion.objects.create(quiz=quiz, question_type="multiple_select", prompt="Select scheduling algorithms", marks=2.0, negative_marks=0.5)
        o2a = QuestionOption.objects.create(question=q2, text="Round Robin", is_correct=True)
        o2b = QuestionOption.objects.create(question=q2, text="SJF", is_correct=True)
        o2c = QuestionOption.objects.create(question=q2, text="HTML", is_correct=False)

        q3 = QuizQuestion.objects.create(quiz=quiz, question_type="fill_blank", prompt="Queue order is ___", marks=1.0, negative_marks=0.25, expected_answer="FIFO|First In First Out")
        q4 = QuizQuestion.objects.create(quiz=quiz, question_type="true_false", prompt="Thrashing degrades throughput", marks=1.0, negative_marks=0.25)
        o4a = QuestionOption.objects.create(question=q4, text="True", is_correct=True)
        o4b = QuestionOption.objects.create(question=q4, text="False", is_correct=False)

        client = APIClient()
        client.force_authenticate(user=student)

        start_resp = client.post(f"/api/v1/quizzes/quizzes/{quiz.id}/start/")
        assert start_resp.status_code == 201
        attempt_id = start_resp.data["attempt"]["id"]

        # Verify answer keys are NOT leaked in delivery payload
        for q_payload in start_resp.data["questions"]:
            assert "expected_answer" not in q_payload
            for opt in q_payload["options"]:
                assert "is_correct" not in opt

        # Submit: q1 correct (+2), q2 partial 1/2 (+1), q3 wrong (-0.25), q4 unanswered (0)
        submit_resp = client.post(
            f"/api/v1/quizzes/attempts/{attempt_id}/submit/",
            {
                "answers": [
                    {"question_id": str(q1.id), "selected_option_ids": [str(o1a.id)]},
                    {"question_id": str(q2.id), "selected_option_ids": [str(o2a.id)]},
                    {"question_id": str(q3.id), "text_response": "LIFO"},
                    # q4 omitted -> unanswered -> 0
                ]
            },
            format="json",
        )
        assert submit_resp.status_code == 200
        assert submit_resp.data["attempt"]["score"] == 2.75
        assert submit_resp.data["attempt"]["max_score"] == 6.0
        assert submit_resp.data["attempt"]["correct_count"] == 1
        assert submit_resp.data["attempt"]["wrong_count"] == 2
        assert submit_resp.data["attempt"]["unanswered_count"] == 1

        # Duplicate submission must be rejected with 409
        dup_resp = client.post(f"/api/v1/quizzes/attempts/{attempt_id}/submit/", {}, format="json")
        assert dup_resp.status_code == 409

        # Missed questions added to Smart Revision queue
        assert SmartRevisionItem.objects.filter(user=student, question=q3).exists()

    def test_quiz_expired_attempt_auto_finalizes(self):
        teacher = User.objects.create_user(email="t2@studlife.edu", password="StrongPassword!123", full_name="Prof", role="teacher")
        student = User.objects.create_user(email="s2q@studlife.edu", password="StrongPassword!123", full_name="Stud", role="student")
        quiz = Quiz.objects.create(created_by=teacher, title="Timed Quiz", subject_name="Math", time_limit_minutes=5)
        q = QuizQuestion.objects.create(quiz=quiz, question_type="true_false", prompt="2+2=4", marks=1.0)
        QuestionOption.objects.create(question=q, text="True", is_correct=True)

        attempt = QuizAttempt.objects.create(
            quiz=quiz, user=student,
            started_at=timezone.now() - timedelta(minutes=10),
            expires_at=timezone.now() - timedelta(minutes=5),
        )
        client = APIClient()
        client.force_authenticate(user=student)
        save_resp = client.post(f"/api/v1/quizzes/attempts/{attempt.id}/save_answer/", {"question_id": str(q.id)}, format="json")
        assert save_resp.status_code == 409
        attempt.refresh_from_db()
        assert attempt.status == "expired"

    def test_examination_objective_and_descriptive_grading(self):
        teacher = User.objects.create_user(email="prof@studlife.edu", password="StrongPassword!123", full_name="Prof Exam", role="teacher")
        student = User.objects.create_user(email="studex@studlife.edu", password="StrongPassword!123", full_name="Stud Exam", role="student")

        exam = Examination.objects.create(
            created_by=teacher,
            title="Midterm DBMS",
            subject_name="DBMS",
            duration_minutes=60,
            max_attempts=1,
            passing_percentage=50.0,
        )
        eq1 = ExamQuestion.objects.create(examination=exam, question_type="single_choice", prompt="ACID stands for?", marks=5.0)
        eo1 = ExamOption.objects.create(question=eq1, text="Atomicity Consistency Isolation Durability", is_correct=True)
        ExamOption.objects.create(question=eq1, text="None", is_correct=False)
        eq2 = ExamQuestion.objects.create(examination=exam, question_type="descriptive", prompt="Explain BCNF.", marks=5.0)

        sc = APIClient()
        sc.force_authenticate(user=student)
        start = sc.post(f"/api/v1/examinations/exams/{exam.id}/start/")
        assert start.status_code == 201
        att_id = start.data["attempt"]["id"]

        sub = sc.post(
            f"/api/v1/examinations/attempts/{att_id}/submit/",
            {
                "answers": [
                    {"question_id": str(eq1.id), "selected_option_ids": [str(eo1.id)]},
                    {"question_id": str(eq2.id), "descriptive_text": "Every determinant is a candidate key."},
                ]
            },
            format="json",
        )
        assert sub.status_code == 200
        assert sub.data["objective_score"] == 5.0
        assert sub.data["requires_manual_grading"] is True

        # Max attempts enforced
        retry = sc.post(f"/api/v1/examinations/exams/{exam.id}/start/")
        assert retry.status_code == 403

        # Teacher grades descriptive response
        tc = APIClient()
        tc.force_authenticate(user=teacher)
        graded = tc.post(
            f"/api/v1/examinations/attempts/{att_id}/grade_descriptive/",
            {"grades": [{"question_id": str(eq2.id), "marks_awarded": 4.5, "teacher_feedback": "Clear definition."}]},
            format="json",
        )
        assert graded.status_code == 200
        assert graded.data["descriptive_score"] == 4.5
        assert graded.data["total_score"] == 9.5
        assert graded.data["is_passed"] is True
        assert graded.data["status"] == "evaluated"
