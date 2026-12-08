"""Forms for publishing and editing T&P announcements."""

from django import forms
from placements.models import PlacementDrive
from .models import Announcement


class AnnouncementForm(forms.ModelForm):
    """Form for coordinators to create or edit placement announcements."""

    class Meta:
        model = Announcement
        fields = [
            "title",
            "category",
            "related_drive",
            "content",
            "is_important",
            "is_active",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., TCS Pre-Placement Talk Schedule"}
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "related_drive": forms.Select(attrs={"class": "form-select"}),
            "content": forms.Textarea(
                attrs={"class": "form-control", "rows": 5}
            ),
            "is_important": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["related_drive"].queryset = PlacementDrive.objects.filter(
            is_archived=False
        ).order_by("company_name")
        self.fields["related_drive"].required = False
        self.fields["related_drive"].empty_label = "General Notice (No specific drive)"
