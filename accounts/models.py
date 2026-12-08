"""Database models for student profiles and academic records."""

from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models


BRANCH_CHOICES = [
    ("CSE", "Computer Science & Engineering (CSE)"),
    ("IT", "Information Technology (IT)"),
    ("AI_DS", "Artificial Intelligence & Data Science (AI & DS)"),
    ("ECE", "Electronics & Communication Engineering (ECE)"),
    ("EE", "Electrical Engineering (EE)"),
    ("ME", "Mechanical Engineering (ME)"),
    ("CE", "Civil Engineering (CE)"),
    ("MCA", "Master of Computer Applications (MCA)"),
]


class StudentProfile(models.Model):
    """Stores academic and contact details for a registered student."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    enrollment_number = models.CharField(
        max_length=30,
        unique=True,
        help_text="Unique college enrollment or roll number (cannot be changed after registration).",
    )
    branch = models.CharField(
        max_length=20,
        choices=BRANCH_CHOICES,
        blank=True,
    )
    semester = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(8)],
        null=True,
        blank=True,
    )
    cgpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        validators=[MinValueValidator(0.0), MaxValueValidator(10.0)],
        null=True,
        blank=True,
    )
    active_backlogs = models.PositiveSmallIntegerField(
        default=0,
        validators=[MaxValueValidator(20)],
    )
    contact_number = models.CharField(
        max_length=15,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^[0-9+\-\s]{10,15}$",
                message="Enter a valid 10 to 15 digit contact number.",
            )
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["enrollment_number"]
        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"

    def __str__(self):
        full_name = self.user.get_full_name() or self.user.username
        return f"{full_name} ({self.enrollment_number})"

    @property
    def is_eligibility_profile_complete(self):
        """Returns True only when branch and CGPA are populated."""
        return bool(self.branch) and self.cgpa is not None
