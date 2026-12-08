"""Transparent SM-2 spaced repetition algorithm."""
from datetime import timedelta
from django.utils import timezone


def calculate_sm2_schedule(
    quality: int,
    repetition_count: int,
    interval_days: int,
    ease_factor: float,
    now=None,
) -> dict:
    """
    Compute next SM-2 scheduling state.
    quality: 0..5 (0-2 = incorrect/reset, 3 = hard pass, 4 = good, 5 = easy)
    """
    if quality < 0 or quality > 5:
        raise ValueError("Quality must be between 0 and 5.")
    now = now or timezone.now()

    if quality < 3:
        new_reps = 0
        new_interval = 1
        was_correct = False
    else:
        was_correct = True
        if repetition_count == 0:
            new_interval = 1
        elif repetition_count == 1:
            new_interval = 6
        else:
            new_interval = max(1, round(interval_days * ease_factor))
        new_reps = repetition_count + 1

    new_ef = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ef = round(max(1.3, new_ef), 4)

    return {
        "was_correct": was_correct,
        "repetition_count": new_reps,
        "interval_days": new_interval,
        "ease_factor": new_ef,
        "next_review_at": now + timedelta(days=new_interval),
    }
