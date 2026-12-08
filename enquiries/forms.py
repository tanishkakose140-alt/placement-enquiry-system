"""Forms for submitting enquiries and coordinator responses."""

from django import forms
from placements.models import PlacementDrive
from .models import Enquiry


class EnquiryCreateForm(forms.ModelForm):
    """Form used by students to submit a new placement enquiry."""

    class Meta:
        model = Enquiry
        fields = ["subject", "category", "placement_drive", "question", "attachment"]
        widgets = {
            "subject": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Brief summary of your question",
                }
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "placement_drive": forms.Select(attrs={"class": "form-select"}),
            "question": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                    "placeholder": "Describe your question clearly with any relevant details...",
                }
            ),
            "attachment": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["placement_drive"].queryset = PlacementDrive.objects.filter(
            is_archived=False
        ).order_by("company_name")
        self.fields["placement_drive"].required = False
        self.fields["placement_drive"].empty_label = "General / Not specific to a drive"
        self.fields["category"].choices = [
            ("", "Select Enquiry Category")
        ] + list(Enquiry.CATEGORY_CHOICES)


class CoordinatorResponseForm(forms.Form):
    """Form used by a coordinator to reply to a student enquiry."""

    message = forms.CharField(
        label="Coordinator Response",
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Write a clear, helpful response for the student...",
            }
        ),
    )
    status = forms.ChoiceField(
        label="Update Status To",
        choices=[
            (Enquiry.STATUS_RESOLVED, "Resolved"),
            (Enquiry.STATUS_UNDER_REVIEW, "Under Review"),
        ],
        initial=Enquiry.STATUS_RESOLVED,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
