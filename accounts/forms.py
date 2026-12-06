from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import SeekerProfile, User
from .validators import validate_resume_file


class BootstrapFormMixin:
    """Apply Bootstrap classes without repeating widget config in every form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.Select, forms.SelectMultiple)):
                widget.attrs.setdefault("class", "form-select")
            elif isinstance(widget, forms.CheckboxInput):
                widget.attrs.setdefault("class", "form-check-input")
            else:
                widget.attrs.setdefault("class", "form-control")


class BaseRegistrationForm(BootstrapFormMixin, forms.ModelForm):
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get("password1")
        password2 = self.cleaned_data.get("password2")
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords do not match.")
        return password2

    def _post_clean(self):
        super()._post_clean()
        password = self.cleaned_data.get("password2")
        if password:
            try:
                validate_password(password, self.instance)
            except ValidationError as error:
                self.add_error("password2", error)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.set_password(self.cleaned_data["password2"])
        if commit:
            user.save()
        return user


class SeekerRegistrationForm(BaseRegistrationForm):
    pass


class EmployerRegistrationForm(BaseRegistrationForm):
    pass


class EmailAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    username = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"autofocus": True, "autocomplete": "email"}),
    )


class SeekerProfileForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SeekerProfile
        fields = ("headline", "location", "phone", "bio")
        widgets = {"bio": forms.Textarea(attrs={"rows": 5})}


class ResumeUploadForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = SeekerProfile
        fields = ("resume_file",)

    def clean_resume_file(self):
        resume = self.cleaned_data["resume_file"]
        validate_resume_file(resume)
        return resume

    def save(self, commit=True):
        profile = super().save(commit=False)
        uploaded = self.cleaned_data.get("resume_file")
        if uploaded:
            profile.resume_original_name = uploaded.name
            profile.resume_updated_at = timezone.now()
        if commit:
            profile.save()
        return profile
