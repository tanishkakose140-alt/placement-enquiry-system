"""Admin configuration for enquiries app."""

from django.contrib import admin
from .models import Enquiry, EnquiryResponse, EnquiryStatusHistory


class EnquiryResponseInline(admin.TabularInline):
    model = EnquiryResponse
    extra = 0


class EnquiryStatusHistoryInline(admin.TabularInline):
    model = EnquiryStatusHistory
    extra = 0
    readonly_fields = ("old_status", "new_status", "changed_by", "note", "changed_at")


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = (
        "enquiry_id",
        "subject",
        "student",
        "category",
        "placement_drive",
        "status",
        "created_at",
    )
    list_filter = ("status", "category", "created_at")
    search_fields = (
        "enquiry_id",
        "subject",
        "question",
        "student__username",
        "student__email",
    )
    inlines = [EnquiryResponseInline, EnquiryStatusHistoryInline]


admin.site.register(EnquiryResponse)
admin.site.register(EnquiryStatusHistory)
