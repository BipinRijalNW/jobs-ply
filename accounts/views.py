from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from accounts.decorators import seeker_required
from accounts.forms import (
    EmailAuthenticationForm,
    EmployerRegistrationForm,
    ResumeUploadForm,
    SeekerProfileForm,
    SeekerRegistrationForm,
)
from accounts.models import User


class EmailLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True


def register_seeker(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = SeekerRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role = User.Role.SEEKER
        user.save()
        login(request, user)
        messages.success(request, "Your seeker account is ready. Add your resume to start applying.")
        return redirect("profile")
    return render(
        request,
        "accounts/register.html",
        {"form": form, "role": "seeker", "title": "Create a job seeker account"},
    )


def register_employer(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = EmployerRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.role = User.Role.EMPLOYER
        user.save()
        login(request, user)
        messages.success(request, "Your employer account is ready. Add your company profile next.")
        return redirect("employer_company")
    return render(
        request,
        "accounts/register.html",
        {"form": form, "role": "employer", "title": "Create an employer account"},
    )


@seeker_required
def profile(request):
    profile_obj = request.user.seeker_profile
    form = SeekerProfileForm(request.POST or None, instance=profile_obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile")
    return render(request, "accounts/profile.html", {"form": form, "profile": profile_obj})


@seeker_required
def resume(request):
    profile_obj = request.user.seeker_profile
    form = ResumeUploadForm(request.POST or None, request.FILES or None, instance=profile_obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Resume uploaded. It will be attached to future applications.")
        return redirect("profile")
    return render(request, "accounts/resume.html", {"form": form, "profile": profile_obj})
