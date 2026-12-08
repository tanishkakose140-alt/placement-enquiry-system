"""Template context processor for unread notifications."""

from .models import Notification


def notification_context(request):
    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        unread_qs = Notification.objects.filter(recipient=user, is_read=False)
        return {
            "unread_notification_count": unread_qs.count(),
            "recent_unread_notifications": unread_qs[:5],
        }
    return {
        "unread_notification_count": 0,
        "recent_unread_notifications": [],
    }
