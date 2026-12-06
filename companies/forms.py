from django import forms

from accounts.forms import BootstrapFormMixin

from .models import Company


class CompanyForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Company
        fields = ("name", "logo", "website", "location", "industry", "size", "description")
        widgets = {"description": forms.Textarea(attrs={"rows": 5})}
