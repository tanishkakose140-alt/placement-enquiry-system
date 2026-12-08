"""Helper functions for creating student notifications."""

from django.contrib.auth.models import User
from django.urls import reverse

from .models import Notification


def notify_enquiry_status_change(enquiry, new_status_label):
    """Create a notification when an enquiry's status is updated."""
    Notification.objects.create(
        recipient=enquiry.student,
        title=f"Enquiry {enquiry.enquiry_id} Status Updated",
        message=(
            f"Your enquiry '{enquiry.subject}' is now marked as {new_status_label}."
        ),
        notification_type=Notification.TYPE_STATUS_CHANGE,
        link=reverse("enquiries:student_enquiry_detail", args=[enquiry.enquiry_id]),
        related_enquiry=enquiry,
    )


def notify_enquiry_response(enquiry, responder_name):
    """Create a notification when a coordinator posts a response."""
    Notification.objects.create(
        recipient=enquiry.student,
        title=f"New Response on {enquiry.enquiry_id}",
        message=(
            f"{responder_name} responded to your enquiry '{enquiry.subject}'."
        ),
        notification_type=Notification.TYPE_ENQUIRY_RESPONSE,
        link=reverse("enquiries:student_enquiry_detail", args=[enquiry.enquiry_id]),
        related_enquiry=enquiry,
    )


def notify_students_of_announcement(announcement):
    """Broadcast notifications to all active students for an important announcement."""
    if not announcement.is_important or not announcement.is_active:
        return
    students = User.objects.filter(
        is_active=True,
        student_profile__isnull=False,
    ).distinct()
    link = reverse("announcements:announcement_list")
    notifications = [
        Notification(
            recipient=student,
            title=f"Important Notice: {announcement.title}",
            message=announcement.content[:220],
            notification_type=Notification.TYPE_ANNOUNCEMENT,
            link=link,
            related_announcement=announcement,
        )
        for student in students
    ]
    if notifications:
        Notification.objects.bulk_create(notifications)
