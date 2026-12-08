"""Forms for student registration, login, profile updates, and coordinator student management."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .models import BRANCH_CHOICES, StudentProfile


class StudentRegistrationForm(forms.Form):
    """Registration form for college students with full server-side validation."""

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "e.g., Aarav Sharma"}
        ),
    )
    enrollment_number = forms.CharField(
        max_length=30,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "e.g., 0101CS231001"}
        ),
    )
    email = forms.EmailField(
        label="College Email",
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "name@college.edu"}
        ),
    )
    branch = forms.ChoiceField(
        choices=[("", "Select Branch")] + BRANCH_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    semester = forms.IntegerField(
        min_value=1,
        max_value=8,
        label="Current Semester",
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 1, "max": 8, "placeholder": "1 - 8"}
        ),
    )
    cgpa = forms.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=0,
        max_value=10,
        label="CGPA",
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "step": "0.01",
                "min": "0",
                "max": "10",
                "placeholder": "e.g., 8.45",
            }
        ),
    )
    active_backlogs = forms.IntegerField(
        min_value=0,
        max_value=20,
        initial=0,
        required=False,
        label="Active Backlogs",
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": 0, "max": 20, "value": 0}
        ),
    )
    contact_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "e.g., 9876543210"}
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Create a strong password"}
        )
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Re-enter your password"}
        )
    )

    def clean_enrollment_number(self):
        enrollment = self.cleaned_data["enrollment_number"].strip().upper()
        if not enrollment:
            raise ValidationError("Enrollment number is required.")
        if StudentProfile.objects.filter(enrollment_number__iexact=enrollment).exists():
            raise ValidationError("This enrollment number is already registered.")
        if User.objects.filter(username__iexact=enrollment).exists():
            raise ValidationError("An account with this enrollment number already exists.")
        return enrollment

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean_contact_number(self):
        phone = self.cleaned_data["contact_number"].strip()
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) < 10 or len(digits) > 15:
            raise ValidationError("Please enter a valid 10 to 15 digit contact number.")
        return phone

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        confirm_password = cleaned.get("confirm_password")
        if password and confirm_password:
            if password != confirm_password:
                self.add_error("confirm_password", "Passwords do not match.")
            else:
                try:
                    validate_password(password)
                except ValidationError as exc:
                    self.add_error("password", exc)
        return cleaned


class PortalLoginForm(AuthenticationForm):
    """Styled authentication form accepting email or username."""

    username = forms.CharField(
        label="College Email or Username",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter college email or username",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(
            attrs={"class": "form-control", "placeholder": "Enter your password"}
        ),
    )


class StudentProfileUpdateForm(forms.Form):
    """Allows students to update permitted academic & contact details only."""

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    email = forms.EmailField(
        label="College Email",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    branch = forms.ChoiceField(
        choices=[("", "Select Branch")] + BRANCH_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    semester = forms.IntegerField(
        min_value=1,
        max_value=8,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 8}),
    )
    cgpa = forms.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=0,
        max_value=10,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "step": "0.01", "min": "0", "max": "10"}
        ),
    )
    active_backlogs = forms.IntegerField(
        min_value=0,
        max_value=20,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 20}),
    )
    contact_number = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.user is not None:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise ValidationError("Another account already uses this email address.")
        return email

    def clean_contact_number(self):
        phone = self.cleaned_data["contact_number"].strip()
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) < 10 or len(digits) > 15:
            raise ValidationError("Please enter a valid 10 to 15 digit contact number.")
        return phone


class CoordinatorStudentEditForm(forms.Form):
    """Allows a T&P Coordinator to manage a student's record."""

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    enrollment_number = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    branch = forms.ChoiceField(
        choices=[("", "Select Branch")] + BRANCH_CHOICES,
        required=False,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    semester = forms.IntegerField(
        min_value=1,
        max_value=8,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 8}),
    )
    cgpa = forms.DecimalField(
        max_digits=4,
        decimal_places=2,
        min_value=0,
        max_value=10,
        required=False,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "step": "0.01", "min": "0", "max": "10"}
        ),
    )
    active_backlogs = forms.IntegerField(
        min_value=0,
        max_value=20,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 20}),
    )
    contact_number = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    is_active = forms.BooleanField(
        required=False,
        label="Account Active",
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, *args, student_profile=None, **kwargs):
        self.student_profile = student_profile
        super().__init__(*args, **kwargs)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.student_profile is not None:
            qs = qs.exclude(pk=self.student_profile.user.pk)
        if qs.exists():
            raise ValidationError("Another account already uses this email.")
        return email

    def clean_enrollment_number(self):
        enrollment = self.cleaned_data["enrollment_number"].strip().upper()
        qs = StudentProfile.objects.filter(enrollment_number__iexact=enrollment)
        if self.student_profile is not None:
            qs = qs.exclude(pk=self.student_profile.pk)
        if qs.exists():
            raise ValidationError("Another student already has this enrollment number.")
        return enrollment

    def clean_contact_number(self):
        phone = (self.cleaned_data.get("contact_number") or "").strip()
        if not phone:
            return ""
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) < 10 or len(digits) > 15:
            raise ValidationError("Please enter a valid 10 to 15 digit contact number.")
        return phone
