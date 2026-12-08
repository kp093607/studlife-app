from django.db import IntegrityError, transaction
from django.db.models import Sum
from .models import AchievementBadge, UserAchievement, XPTransaction


def award_xp(user, action_type, source_key, points, description):
    """Award XP atomically once per (user, action_type, source_key). Prevents duplicate claims."""
    if not user or points <= 0:
        return None
    try:
        with transaction.atomic():
            tx = XPTransaction.objects.create(
                user=user,
                action_type=action_type,
                source_key=str(source_key),
                points=points,
                description=description[:255],
            )
            _check_milestone_badges(user)
            return tx
    except IntegrityError:
        return None


def _check_milestone_badges(user):
    total_xp = XPTransaction.objects.filter(user=user).aggregate(total=Sum("points"))["total"] or 0
    defaults = [
        ("first_step", "First Step", "Completed your first learning milestone on STUDLIFE.", 25, "Sparkles", 10),
        ("scholar_100", "Rising Scholar", "Earned 100+ verified XP.", 50, "Award", 100),
        ("master_500", "Academic Explorer", "Earned 500+ verified XP.", 100, "Trophy", 500),
    ]
    for code, name, desc, reward, icon, threshold in defaults:
        if total_xp >= threshold:
            badge, _ = AchievementBadge.objects.get_or_create(
                code=code,
                defaults={"name": name, "description": desc, "xp_reward": reward, "icon_name": icon, "threshold": threshold},
            )
            UserAchievement.objects.get_or_create(user=user, badge=badge)


def calculate_level(total_xp: int) -> dict:
    level = max(1, (total_xp // 150) + 1)
    current_floor = (level - 1) * 150
    next_floor = level * 150
    return {
        "total_xp": total_xp,
        "level": level,
        "xp_in_level": total_xp - current_floor,
        "xp_for_next_level": next_floor - current_floor,
    }
