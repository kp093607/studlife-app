from .models import Notification


def notify_user(recipient, title, message, category="system", action_url=""):
    return Notification.objects.create(
        recipient=recipient,
        title=title[:180],
        message=message,
        category=category,
        action_url=action_url[:255],
    )
