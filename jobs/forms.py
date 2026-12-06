from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin

from .models import Job


class JobForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Job
        fields = (
            "title",
            "description",
            "requirements",
            "location",
            "remote_type",
            "employment_type",
            "category",
            "salary_min",
            "salary_max",
            "currency",
            "expires_at",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 6}),
            "requirements": forms.Textarea(attrs={"rows": 6}),
            "expires_at": forms.DateTimeInput(
                format="%Y-%m-%dT%H:%M", attrs={"type": "datetime-local"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["expires_at"].input_formats = [
            "%Y-%m-%dT%H:%M",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
        ]

    def clean(self):
        cleaned = super().clean()
        salary_min = cleaned.get("salary_min")
        salary_max = cleaned.get("salary_max")
        if salary_min is not None and salary_max is not None and salary_min > salary_max:
            self.add_error("salary_max", "Maximum salary must be greater than or equal to minimum salary.")
        expires_at = cleaned.get("expires_at")
        if expires_at is not None and expires_at <= timezone.now():
            self.add_error("expires_at", "Expiry must be in the future.")
        return cleaned


class JobSearchForm(BootstrapFormMixin, forms.Form):
    q = forms.CharField(
        required=False,
        label="Search",
        widget=forms.TextInput(attrs={"placeholder": "Job title, company, or keyword"}),
    )
    location = forms.CharField(
        required=False,
        label="Location",
        widget=forms.TextInput(attrs={"placeholder": "City or region"}),
    )
    employment_type = forms.ChoiceField(
        required=False,
        label="Job type",
        choices=[("", "All job types")] + list(Job.EmploymentType.choices),
    )
    remote_type = forms.ChoiceField(
        required=False,
        label="Work mode",
        choices=[("", "All modes")] + list(Job.RemoteType.choices),
    )
    category = forms.ChoiceField(
        required=False,
        label="Category",
        choices=[("", "All categories")] + list(Job.Category.choices),
    )
