"""Database models for placement drives and eligibility checks."""

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from accounts.models import BRANCH_CHOICES


BRANCH_DICT = dict(BRANCH_CHOICES)


def validate_company_logo(file_obj):
    """Validate uploaded company logo size and extension."""
    allowed_extensions = (".png", ".jpg", ".jpeg", ".webp")
    name = file_obj.name.lower()
    if not name.endswith(allowed_extensions):
        raise ValidationError("Only PNG, JPG, JPEG, or WEBP images are allowed.")
    if file_obj.size > 2 * 1024 * 1024:
        raise ValidationError("Company logo file size must not exceed 2 MB.")


class PlacementDrive(models.Model):
    """Represents a campus placement opportunity published by the T&P Cell."""

    STATUS_UPCOMING = "UPCOMING"
    STATUS_OPEN = "OPEN"
    STATUS_CLOSED = "CLOSED"
    STATUS_CHOICES = [
        (STATUS_UPCOMING, "Upcoming"),
        (STATUS_OPEN, "Open"),
        (STATUS_CLOSED, "Closed"),
    ]

    company_name = models.CharField(max_length=150)
    company_logo = models.ImageField(
        upload_to="company_logos/",
        blank=True,
        null=True,
        validators=[validate_company_logo],
    )
    job_role = models.CharField(max_length=150)
    job_description = models.TextField()
    job_location = models.CharField(max_length=150)
    package_ctc = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.0)],
        help_text="Package in LPA (e.g., 6.50 for 6.50 LPA).",
    )
    package_display = models.CharField(
        max_length=80,
        blank=True,
        help_text="Optional display string such as '6.5 - 8.0 LPA'. Leave blank to auto-format from CTC.",
    )
    all_branches = models.BooleanField(
        default=False,
        help_text="Check if open to students from all academic branches.",
    )
    eligible_branches = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated branch codes (e.g. CSE,IT,ECE).",
    )
    min_cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
    )
    max_backlogs_allowed = models.PositiveSmallIntegerField(default=0)
    required_skills = models.TextField(blank=True)
    required_documents = models.TextField(blank=True)
    application_start_date = models.DateField()
    application_deadline = models.DateField()
    recruitment_process = models.TextField()
    selection_stages = models.TextField(
        help_text="List each selection stage on a new line.",
    )
    additional_instructions = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_OPEN,
    )
    is_archived = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_drives",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["application_deadline", "-created_at"]
        verbose_name = "Placement Drive"
        verbose_name_plural = "Placement Drives"

    def __str__(self):
        return f"{self.company_name} - {self.job_role}"

    def clean(self):
        if (
            self.application_start_date
            and self.application_deadline
            and self.application_deadline < self.application_start_date
        ):
            raise ValidationError(
                {"application_deadline": "Application deadline cannot be before the start date."}
            )
        if not self.all_branches and not self.eligible_branches:
            raise ValidationError(
                {"eligible_branches": "Select at least one eligible branch or check 'All Branches'."}
            )

    @property
    def formatted_package(self):
        if self.package_display:
            return self.package_display
        return f"{self.package_ctc:.2f} LPA"

    def get_eligible_branches_list(self):
        if self.all_branches:
            return [code for code, _ in BRANCH_CHOICES]
        return [b.strip() for b in self.eligible_branches.split(",") if b.strip()]

    def get_eligible_branches_display(self):
        if self.all_branches:
            return ["All Branches"]
        return [BRANCH_DICT.get(code, code) for code in self.get_eligible_branches_list()]

    def get_selection_stages_list(self):
        return [stage.strip() for stage in self.selection_stages.splitlines() if stage.strip()]

    def get_required_skills_list(self):
        raw = self.required_skills.replace("\n", ",")
        return [s.strip() for s in raw.split(",") if s.strip()]

    def get_required_documents_list(self):
        return [d.strip() for d in self.required_documents.splitlines() if d.strip()]

    def check_student_eligibility(self, student_profile):
        """
        Compare a StudentProfile against this drive's eligibility criteria.
        Returns a tuple: (status_code, status_label, details_list)
        status_code in {'ELIGIBLE', 'NOT_ELIGIBLE', 'INCOMPLETE'}.
        """
        if student_profile is None or not student_profile.is_eligibility_profile_complete:
            missing = []
            if student_profile is None:
                missing.append("Student academic profile not found.")
            else:
                if not student_profile.branch:
                    missing.append("Branch is missing in your profile.")
                if student_profile.cgpa is None:
                    missing.append("CGPA is missing in your profile.")
            return (
                "INCOMPLETE",
                "Eligibility Information Incomplete",
                missing,
            )

        reasons = []
        allowed_branches = self.get_eligible_branches_list()
        if not self.all_branches and student_profile.branch not in allowed_branches:
            reasons.append(
                f"Your branch ({student_profile.get_branch_display()}) is not in the eligible branches."
            )

        if student_profile.cgpa < self.min_cgpa:
            reasons.append(
                f"Minimum required CGPA is {self.min_cgpa:.2f} (your CGPA: {student_profile.cgpa:.2f})."
            )

        if student_profile.active_backlogs > self.max_backlogs_allowed:
            reasons.append(
                f"Maximum allowed active backlogs: {self.max_backlogs_allowed} (yours: {student_profile.active_backlogs})."
            )

        if reasons:
            return ("NOT_ELIGIBLE", "Not Eligible", reasons)

        return (
            "ELIGIBLE",
            "Eligible",
            ["You meet the branch, CGPA, and backlog criteria for this drive."],
        )
