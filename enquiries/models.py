"""Database models for student enquiries, coordinator responses, and status history."""

import os
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from placements.models import PlacementDrive


def validate_enquiry_attachment(file_obj):
    """Validate uploaded attachment extension and file size (max 5 MB)."""
    allowed_extensions = (".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx")
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in allowed_extensions:
        raise ValidationError(
            "Unsupported file type. Allowed formats: PDF, PNG, JPG, JPEG, DOC, DOCX."
        )
    if file_obj.size > 5 * 1024 * 1024:
        raise ValidationError("Attachment size must not exceed 5 MB.")


class Enquiry(models.Model):
    """Represents a placement-related enquiry submitted by a student."""

    CATEGORY_ELIGIBILITY = "ELIGIBILITY"
    CATEGORY_SCHEDULE = "SCHEDULE"
    CATEGORY_COMPANY_INFO = "COMPANY_INFO"
    CATEGORY_DOCUMENTS = "DOCUMENTS"
    CATEGORY_REGISTRATION = "REGISTRATION"
    CATEGORY_TECHNICAL = "TECHNICAL"
    CATEGORY_OTHER = "OTHER"

    CATEGORY_CHOICES = [
        (CATEGORY_ELIGIBILITY, "Eligibility Related"),
        (CATEGORY_SCHEDULE, "Placement Drive Schedule"),
        (CATEGORY_COMPANY_INFO, "Company Information"),
        (CATEGORY_DOCUMENTS, "Required Documents"),
        (CATEGORY_REGISTRATION, "Registration Problems"),
        (CATEGORY_TECHNICAL, "Technical Issues"),
        (CATEGORY_OTHER, "Other"),
    ]

    STATUS_SUBMITTED = "SUBMITTED"
    STATUS_UNDER_REVIEW = "UNDER_REVIEW"
    STATUS_RESOLVED = "RESOLVED"

    STATUS_CHOICES = [
        (STATUS_SUBMITTED, "Submitted"),
        (STATUS_UNDER_REVIEW, "Under Review"),
        (STATUS_RESOLVED, "Resolved"),
    ]

    enquiry_id = models.CharField(max_length=24, unique=True, editable=False)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="enquiries",
    )
    placement_drive = models.ForeignKey(
        PlacementDrive,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enquiries",
    )
    subject = models.CharField(max_length=200)
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES)
    question = models.TextField()
    attachment = models.FileField(
        upload_to="enquiry_attachments/",
        null=True,
        blank=True,
        validators=[validate_enquiry_attachment],
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_SUBMITTED,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Enquiry"
        verbose_name_plural = "Enquiries"

    def __str__(self):
        return f"{self.enquiry_id} - {self.subject}"

    def save(self, *args, **kwargs):
        if not self.enquiry_id:
            year = timezone.now().year
            prefix = f"ENQ-{year}-"
            last_enquiry = (
                Enquiry.objects.filter(enquiry_id__startswith=prefix)
                .order_by("-enquiry_id")
                .first()
            )
            if last_enquiry:
                try:
                    last_seq = int(last_enquiry.enquiry_id.split("-")[-1])
                except ValueError:
                    last_seq = 0
                next_seq = last_seq + 1
            else:
                next_seq = 1
            self.enquiry_id = f"{prefix}{next_seq:04d}"

        if self.status == self.STATUS_RESOLVED and self.resolved_at is None:
            self.resolved_at = timezone.now()
        elif self.status != self.STATUS_RESOLVED:
            self.resolved_at = None

        super().save(*args, **kwargs)

    @property
    def status_progress_percent(self):
        if self.status == self.STATUS_SUBMITTED:
            return 33
        if self.status == self.STATUS_UNDER_REVIEW:
            return 66
        return 100

    @property
    def latest_response(self):
        return self.responses.order_by("-created_at").first()


class EnquiryResponse(models.Model):
    """Stores a coordinator's reply to a student enquiry."""

    enquiry = models.ForeignKey(
        Enquiry,
        on_delete=models.CASCADE,
        related_name="responses",
    )
    responder = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="enquiry_responses",
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Enquiry Response"
        verbose_name_plural = "Enquiry Responses"

    def __str__(self):
        return f"Response to {self.enquiry.enquiry_id} at {self.created_at:%Y-%m-%d %H:%M}"


class EnquiryStatusHistory(models.Model):
    """Audit trail of status transitions for an enquiry."""

    enquiry = models.ForeignKey(
        Enquiry,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    old_status = models.CharField(
        max_length=20,
        choices=Enquiry.STATUS_CHOICES,
        blank=True,
    )
    new_status = models.CharField(
        max_length=20,
        choices=Enquiry.STATUS_CHOICES,
    )
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
    )
    note = models.CharField(max_length=255, blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at"]
        verbose_name = "Enquiry Status History"
        verbose_name_plural = "Enquiry Status Histories"

    def __str__(self):
        return f"{self.enquiry.enquiry_id}: {self.old_status or 'NEW'} -> {self.new_status}"
