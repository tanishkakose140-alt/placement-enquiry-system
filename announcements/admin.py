"""Admin configuration for announcements app."""

from django.contrib import admin
from .models import Announcement


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "related_drive",
        "is_important",
        "is_active",
        "created_at",
    )
    list_filter = ("category", "is_important", "is_active")
    search_fields = ("title", "content")
