"""Database models for student notifications."""

from django.contrib.auth.models import User
from django.db import models

from announcements.models import Announcement
from enquiries.models import Enquiry


class Notification(models.Model):
    """Tracks read/unread notifications for students."""

    TYPE_ENQUIRY_RESPONSE = "ENQUIRY_RESPONSE"
    TYPE_STATUS_CHANGE = "STATUS_CHANGE"
    TYPE_ANNOUNCEMENT = "ANNOUNCEMENT"

    TYPE_CHOICES = [
        (TYPE_ENQUIRY_RESPONSE, "Enquiry Response"),
        (TYPE_STATUS_CHANGE, "Enquiry Status Change"),
        (TYPE_ANNOUNCEMENT, "Important Announcement"),
    ]

    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=30,
        choices=TYPE_CHOICES,
        default=TYPE_ANNOUNCEMENT,
    )
    link = models.CharField(max_length=255, blank=True)
    related_enquiry = models.ForeignKey(
        Enquiry,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    related_announcement = models.ForeignKey(
        Announcement,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notifications",
    )
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"

    def __str__(self):
        return f"To {self.recipient.username}: {self.title}"
