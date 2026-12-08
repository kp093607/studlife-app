from django.db import transaction
from django.utils import timezone
from apps.gamification.services import award_xp
from .models import ExamAnswer, ExamAttempt


@transaction.atomic
def finalize_exam_attempt(attempt: ExamAttempt, expired: bool = False) -> ExamAttempt:
    """
    Server-side exam grading & immutable submission snapshot.
    Never trusts client-side scores or timers.
    """
    if attempt.status != "in_progress":
        return attempt

    exam = attempt.examination
    questions = list(exam.questions.prefetch_related("options").all())
    ans_map = {str(a.question_id): a for a in attempt.answers.all()}

    obj_score = 0.0
    max_score = 0.0
    has_descriptive = False
    snapshot_items = []

    for q in questions:
        max_score += float(q.marks)
        ans = ans_map.get(str(q.id))
        awarded = 0.0
        is_graded = True

        if q.question_type == "descriptive":
            has_descriptive = True
            is_graded = False
        else:
            selected = {str(x) for x in (ans.selected_option_ids if ans else [])}
            correct = {str(o.id) for o in q.options.all() if o.is_correct}
            neg = float(q.negative_marks) if exam.negative_marking_enabled else 0.0
            if selected:
                if selected == correct:
                    awarded = float(q.marks)
                else:
                    awarded = -neg
            obj_score += awarded

        if ans:
            ans.marks_awarded = awarded
            ans.is_graded = is_graded
            ans.save(update_fields=["marks_awarded", "is_graded", "updated_at"])

        snapshot_items.append({
            "question_id": str(q.id),
            "question_type": q.question_type,
            "prompt": q.prompt,
            "max_marks": q.marks,
            "selected_option_ids": ans.selected_option_ids if ans else [],
            "descriptive_text": ans.descriptive_text if ans else "",
            "objective_marks_awarded": awarded if is_graded else None,
        })

    attempt.objective_score = round(obj_score, 2)
    attempt.total_score = round(obj_score + attempt.descriptive_score, 2)
    attempt.max_score = round(max_score, 2)
    attempt.requires_manual_grading = has_descriptive
    pct = (attempt.total_score / max_score * 100.0) if max_score > 0 else 0.0
    attempt.is_passed = pct >= exam.passing_percentage
    attempt.submitted_at = timezone.now()
    attempt.status = "expired" if expired else ("submitted" if has_descriptive else "evaluated")
    attempt.immutable_snapshot = {
        "submitted_at": attempt.submitted_at.isoformat(),
        "items": snapshot_items,
    }
    attempt.save()

    award_xp(
        attempt.student,
        "exam_submitted",
        str(attempt.id),
        25,
        f"Completed examination: {exam.title}",
    )
    return attempt


@transaction.atomic
def recompute_exam_attempt_totals(attempt: ExamAttempt) -> ExamAttempt:
    answers = attempt.answers.select_related("question").all()
    obj_score = 0.0
    desc_score = 0.0
    all_graded = True
    for a in answers:
        if a.question.question_type == "descriptive":
            if not a.is_graded:
                all_graded = False
            else:
                desc_score += float(a.marks_awarded)
        else:
            obj_score += float(a.marks_awarded)

    attempt.objective_score = round(obj_score, 2)
    attempt.descriptive_score = round(desc_score, 2)
    attempt.total_score = round(obj_score + desc_score, 2)
    pct = (attempt.total_score / attempt.max_score * 100.0) if attempt.max_score > 0 else 0.0
    attempt.is_passed = pct >= attempt.examination.passing_percentage
    if all_graded:
        attempt.status = "evaluated"
    attempt.save()
    return attempt
