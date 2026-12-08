"""Database models for T&P Cell placement announcements."""

from django.contrib.auth.models import User
from django.db import models

from placements.models import PlacementDrive


class Announcement(models.Model):
    """Official notice or announcement published by the T&P Coordinator."""

    CATEGORY_DRIVE = "DRIVE"
    CATEGORY_DEADLINE = "DEADLINE"
    CATEGORY_INTERVIEW = "INTERVIEW"
    CATEGORY_DOCUMENTS = "DOCUMENTS"
    CATEGORY_GENERAL = "GENERAL"

    CATEGORY_CHOICES = [
        (CATEGORY_DRIVE, "Upcoming Placement Drive"),
        (CATEGORY_DEADLINE, "Registration Deadline"),
        (CATEGORY_INTERVIEW, "Interview Schedule"),
        (CATEGORY_DOCUMENTS, "Required Documents"),
        (CATEGORY_GENERAL, "Important Instruction"),
    ]

    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(
        max_length=30,
        choices=CATEGORY_CHOICES,
        default=CATEGORY_GENERAL,
    )
    related_drive = models.ForeignKey(
        PlacementDrive,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="announcements",
    )
    is_important = models.BooleanField(
        default=True,
        help_text="Important announcements also send notifications to registered students.",
    )
    is_active = models.BooleanField(default=True)
    published_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="published_announcements",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_important", "-created_at"]
        verbose_name = "Announcement"
        verbose_name_plural = "Announcements"

    def __str__(self):
        return self.title
