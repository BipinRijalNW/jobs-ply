from django import forms

from accounts.forms import BootstrapFormMixin
from applications.models import Application


class ApplicationForm(BootstrapFormMixin, forms.Form):
    cover_letter = forms.CharField(
        label="Cover letter",
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 7,
                "placeholder": "Tell the employer why you are a good fit. Keep it short and specific.",
            }
        ),
    )


class StatusUpdateForm(BootstrapFormMixin, forms.Form):
    status = forms.ChoiceField(label="New status")
    note = forms.CharField(
        label="Note to the applicant",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def __init__(self, *args, current_status=None, **kwargs):
        super().__init__(*args, **kwargs)
        transitions = [
            status
            for status in Application.TRANSITIONS.get(current_status, [])
            if status != Application.Status.WITHDRAWN
        ]
        self.fields["status"].choices = [
            (status, Application.Status(status).label) for status in transitions
        ]
        if not transitions:
            self.fields["status"].disabled = True


class EmployerNotesForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Application
        fields = ("employer_notes",)
        widgets = {"employer_notes": forms.Textarea(attrs={"rows": 4})}
