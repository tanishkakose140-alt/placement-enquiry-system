"""Admin configuration for accounts app."""

from django.contrib import admin
from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        "enrollment_number",
        "user",
        "branch",
        "semester",
        "cgpa",
        "active_backlogs",
        "contact_number",
    )
    list_filter = ("branch", "semester")
    search_fields = (
        "enrollment_number",
        "user__first_name",
        "user__last_name",
        "user__email",
    )
