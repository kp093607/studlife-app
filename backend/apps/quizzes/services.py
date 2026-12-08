from django.db import transaction
from django.utils import timezone
from apps.flashcards.services import calculate_sm2_schedule
from apps.gamification.services import award_xp
from .models import QuizAnswer, QuizAttempt, QuizQuestion, SmartRevisionItem


def evaluate_question_answer(question: QuizQuestion, answer_obj: QuizAnswer | None, quiz) -> tuple[bool, float, bool]:
    """
    Evaluate a single question response on the backend.
    Returns (is_correct, marks_awarded, is_unanswered).
    """
    q_type = question.question_type
    marks = float(question.marks)
    neg = float(question.negative_marks) if quiz.negative_marking_enabled else 0.0

    if answer_obj is None:
        return False, 0.0, True

    if q_type in ("single_choice", "true_false"):
        selected = [str(x) for x in (answer_obj.selected_option_ids or [])]
        if not selected:
            return False, 0.0, True
        correct_ids = {str(o.id) for o in question.options.all() if o.is_correct}
        if len(selected) == 1 and selected[0] in correct_ids:
            return True, marks, False
        return False, -neg, False

    if q_type == "multiple_select":
        selected = {str(x) for x in (answer_obj.selected_option_ids or [])}
        if not selected:
            return False, 0.0, True
        correct_ids = {str(o.id) for o in question.options.all() if o.is_correct}
        if not correct_ids:
            return False, 0.0, False
        if selected == correct_ids:
            return True, marks, False
        wrong_selected = selected - correct_ids
        if quiz.allow_partial_credit and not wrong_selected and selected.issubset(correct_ids):
            ratio = len(selected) / len(correct_ids)
            return False, round(marks * ratio, 2), False
        return False, -neg, False

    if q_type in ("fill_blank", "short_answer"):
        resp = (answer_obj.text_response or "").strip().lower()
        if not resp:
            return False, 0.0, True
        expected = (question.expected_answer or "").strip().lower()
        # Support pipe-separated acceptable answers e.g. "fifo|first in first out"
        acceptable = [a.strip() for a in expected.split("|") if a.strip()]
        if resp in acceptable:
            return True, marks, False
        return False, -neg, False

    if q_type == "matching":
        resp_map = answer_obj.matching_response or {}
        if not resp_map:
            return False, 0.0, True
        expected_pairs = question.matching_pairs or []
        if not expected_pairs:
            return False, 0.0, False
        total_pairs = len(expected_pairs)
        correct_pairs = sum(
            1
            for pair in expected_pairs
            if str(resp_map.get(pair.get("left", ""), "")).strip().lower()
            == str(pair.get("right", "")).strip().lower()
        )
        if correct_pairs == total_pairs:
            return True, marks, False
        if quiz.allow_partial_credit and correct_pairs > 0:
            return False, round(marks * (correct_pairs / total_pairs), 2), False
        return False, -neg, False

    return False, 0.0, True


@transaction.atomic
def finalize_quiz_attempt(attempt: QuizAttempt, expired: bool = False) -> QuizAttempt:
    """Grade all questions in an attempt atomically and update Smart Revision & XP."""
    if attempt.status != "in_progress":
        return attempt

    quiz = attempt.quiz
    questions = list(quiz.questions.prefetch_related("options").all())
    answers_by_qid = {
        str(a.question_id): a
        for a in attempt.answers.select_related("question").all()
    }

    total_score = 0.0
    max_score = 0.0
    correct_count = 0
    wrong_count = 0
    unanswered_count = 0

    for q in questions:
        max_score += float(q.marks)
        ans = answers_by_qid.get(str(q.id))
        is_correct, awarded, is_unanswered = evaluate_question_answer(q, ans, quiz)

        total_score += awarded
        if is_unanswered:
            unanswered_count += 1
        elif is_correct:
            correct_count += 1
        else:
            wrong_count += 1
            # Add to Smart Revision queue for missed questions
            SmartRevisionItem.objects.get_or_create(
                user=attempt.user,
                question=q,
                defaults={"subject_name": quiz.subject_name},
            )

        if ans:
            ans.is_correct = is_correct
            ans.marks_awarded = awarded
            ans.save(update_fields=["is_correct", "marks_awarded", "updated_at"])

    attempt.score = round(total_score, 2)
    attempt.max_score = round(max_score, 2)
    attempt.correct_count = correct_count
    attempt.wrong_count = wrong_count
    attempt.unanswered_count = unanswered_count
    attempt.submitted_at = timezone.now()
    attempt.status = "expired" if expired else "submitted"
    attempt.save()

    xp = max(10, int(max(0, attempt.score) * 5))
    award_xp(
        attempt.user,
        "quiz_completed",
        str(attempt.id),
        xp,
        f"Completed quiz: {quiz.title} ({attempt.score}/{attempt.max_score})",
    )
    return attempt


def review_smart_revision_item(item: SmartRevisionItem, quality: int) -> SmartRevisionItem:
    now = timezone.now()
    sched = calculate_sm2_schedule(
        quality=quality,
        repetition_count=item.repetition_count,
        interval_days=item.interval_days,
        ease_factor=item.ease_factor,
        now=now,
    )
    item.repetition_count = sched["repetition_count"]
    item.interval_days = sched["interval_days"]
    item.ease_factor = sched["ease_factor"]
    item.next_review_at = sched["next_review_at"]
    item.last_reviewed_at = now
    item.is_mastered = sched["repetition_count"] >= 3 and quality >= 4
    item.save()
    return item
