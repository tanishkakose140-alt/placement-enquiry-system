"""Admin configuration for placements app."""

from django.contrib import admin
from .models import PlacementDrive


@admin.register(PlacementDrive)
class PlacementDriveAdmin(admin.ModelAdmin):
    list_display = (
        "company_name",
        "job_role",
        "package_ctc",
        "min_cgpa",
        "application_deadline",
        "status",
        "is_archived",
    )
    list_filter = ("status", "is_archived", "all_branches")
    search_fields = ("company_name", "job_role", "job_location", "required_skills")
