"""Forms for creating and updating placement drives."""

from django import forms
from accounts.models import BRANCH_CHOICES
from .models import PlacementDrive


class PlacementDriveForm(forms.ModelForm):
    """Coordinator form for adding and editing placement drives."""

    branches_select = forms.MultipleChoiceField(
        choices=BRANCH_CHOICES,
        required=False,
        label="Eligible Branches",
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
    )

    class Meta:
        model = PlacementDrive
        fields = [
            "company_name",
            "company_logo",
            "job_role",
            "job_location",
            "package_ctc",
            "package_display",
            "all_branches",
            "min_cgpa",
            "max_backlogs_allowed",
            "application_start_date",
            "application_deadline",
            "status",
            "job_description",
            "required_skills",
            "required_documents",
            "recruitment_process",
            "selection_stages",
            "additional_instructions",
        ]
        widgets = {
            "company_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Infosys Ltd."}
            ),
            "company_logo": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
            "job_role": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Systems Engineer"}
            ),
            "job_location": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Bengaluru / Pune"}
            ),
            "package_ctc": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0"}
            ),
            "package_display": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Optional, e.g. 6.5 - 8.0 LPA"}
            ),
            "all_branches": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "min_cgpa": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0", "max": "10"}
            ),
            "max_backlogs_allowed": forms.NumberInput(
                attrs={"class": "form-control", "min": "0"}
            ),
            "application_start_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "application_deadline": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "status": forms.Select(attrs={"class": "form-select"}),
            "job_description": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "required_skills": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Comma-separated, e.g. Python, SQL, Problem Solving",
                }
            ),
            "required_documents": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "One document per line",
                }
            ),
            "recruitment_process": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "selection_stages": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "One stage per line (e.g. Online Aptitude Test)",
                }
            ),
            "additional_instructions": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["branches_select"].initial = self.instance.get_eligible_branches_list()

    def clean(self):
        cleaned = super().clean()
        all_branches = cleaned.get("all_branches")
        branches = cleaned.get("branches_select") or []
        if not all_branches and not branches:
            self.add_error(
                "branches_select",
                "Select at least one branch or check 'All Branches'.",
            )
        start = cleaned.get("application_start_date")
        deadline = cleaned.get("application_deadline")
        if start and deadline and deadline < start:
            self.add_error(
                "application_deadline",
                "Application deadline cannot be earlier than start date.",
            )
        self.instance.eligible_branches = "" if all_branches else ",".join(branches)
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        all_branches = self.cleaned_data.get("all_branches")
        branches = self.cleaned_data.get("branches_select") or []
        instance.eligible_branches = "" if all_branches else ",".join(branches)
        if commit:
            instance.save()
        return instance
