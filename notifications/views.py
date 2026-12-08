"""Views for viewing and marking notifications as read."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.permissions import get_safe_redirect_url
from .models import Notification


@login_required
def notification_list_view(request):
    """Display all notifications for the logged-in user."""
    status_filter = request.GET.get("filter", "all")
    notifications = Notification.objects.filter(recipient=request.user)
    if status_filter == "unread":
        notifications = notifications.filter(is_read=False)

    paginator = Paginator(notifications, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "notifications/notification_list.html",
        {
            "page_obj": page_obj,
            "status_filter": status_filter,
        },
    )


@login_required
@require_POST
def mark_notification_read_view(request, pk):
    """Mark a single notification belonging to the current user as read."""
    notification = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])

    open_link = request.POST.get("open_link") == "1"
    safe_link = get_safe_redirect_url(request, notification.link)
    if open_link and safe_link:
        return redirect(safe_link)
    return redirect("notifications:notification_list")


@login_required
@require_POST
def mark_all_read_view(request):
    """Mark all unread notifications for the logged-in user as read."""
    updated = Notification.objects.filter(
        recipient=request.user, is_read=False
    ).update(is_read=True)
    if updated:
        messages.success(request, f"Marked {updated} notification(s) as read.")
    else:
        messages.info(request, "All notifications are already read.")
    return redirect("notifications:notification_list")
