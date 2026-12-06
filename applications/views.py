from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import employer_required, seeker_required
from accounts.models import User
from jobs.models import Job

from .forms import ApplicationForm, EmployerNotesForm, StatusUpdateForm
from .models import Application, ApplicationEvent, SavedJob


@login_required
def dashboard(request):
    if request.user.role == User.Role.EMPLOYER:
        return redirect("employer_dashboard")
    return redirect("seeker_dashboard")


@seeker_required
def seeker_dashboard(request):
    applications = Application.objects.filter(applicant=request.user)
    counts = {
        "total": applications.count(),
        "active": applications.exclude(
            status__in=Application.TERMINAL_STATUSES
        ).count(),
        "interviews": applications.filter(status=Application.Status.INTERVIEW).count(),
        "offers": applications.filter(status=Application.Status.OFFER).count(),
    }
    profile = request.user.seeker_profile
    completeness = sum(
        bool(value)
        for value in (profile.headline, profile.location, profile.bio, profile.resume_file)
    )
    recent = applications.select_related("job__company")[:5]
    recommended = (
        Job.objects.open()
        .exclude(applications__applicant=request.user)
        .select_related("company")[:3]
    )
    return render(
        request,
        "applications/seeker_dashboard.html",
        {
            "counts": counts,
            "profile": profile,
            "completeness": int(completeness / 4 * 100),
            "recent": recent,
            "recommended": recommended,
        },
    )


@seeker_required
def my_applications(request):
    applications = Application.objects.filter(applicant=request.user).select_related(
        "job__company"
    )
    status = request.GET.get("status", "")
    if status in Application.Status.values:
        applications = applications.filter(status=status)
    return render(
        request,
        "applications/my_applications.html",
        {
            "applications": applications,
            "status": status,
            "statuses": Application.Status.choices,
        },
    )


@seeker_required
def application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.filter(applicant=request.user).select_related("job__company"),
        pk=pk,
    )
    events = application.events.select_related("actor")
    return render(
        request,
        "applications/application_detail.html",
        {"application": application, "events": events},
    )


@seeker_required
@require_POST
def withdraw_application(request, pk):
    application = get_object_or_404(
        Application.objects.filter(applicant=request.user), pk=pk
    )
    if application.is_terminal:
        messages.info(request, "This application is already closed.")
    else:
        application.transition(
            Application.Status.WITHDRAWN,
            actor=request.user,
            note="Withdrawn by the applicant.",
        )
        messages.success(request, "Application withdrawn.")
    return redirect("application_detail", pk=application.pk)


@seeker_required
def saved_jobs(request):
    saved = SavedJob.objects.filter(user=request.user).select_related("job__company")
    return render(request, "applications/saved.html", {"saved": saved})


@seeker_required
@require_POST
def remove_saved_job(request, pk):
    saved = get_object_or_404(SavedJob.objects.filter(user=request.user), pk=pk)
    saved.delete()
    messages.success(request, "Job removed from saved jobs.")
    return redirect("saved_jobs")


@employer_required
def employer_dashboard(request):
    company = getattr(request.user, "company", None)
    if company is None:
        messages.info(request, "Add your company profile before posting a job.")
        return redirect("employer_company")

    jobs = company.jobs.annotate(
        applicant_count=Count("applications"),
        new_count=Count(
            "applications",
            filter=Q(applications__status=Application.Status.SUBMITTED),
        ),
    ).order_by("-created_at")
    applications = Application.objects.filter(job__company=company)
    counts = {
        "jobs": jobs.count(),
        "active_jobs": jobs.filter(status=Job.Status.PUBLISHED).count(),
        "applicants": applications.count(),
        "interviews": applications.filter(status=Application.Status.INTERVIEW).count(),
    }
    recent = applications.select_related("applicant", "job")[:6]
    return render(
        request,
        "applications/employer_dashboard.html",
        {
            "company": company,
            "jobs": jobs,
            "counts": counts,
            "recent": recent,
        },
    )


@employer_required
def applicants(request, slug):
    job = get_object_or_404(
        Job.objects.filter(company__user=request.user).select_related("company"),
        slug=slug,
    )
    applications = job.applications.select_related("applicant")
    status = request.GET.get("status", "")
    if status in Application.Status.values:
        applications = applications.filter(status=status)
    return render(
        request,
        "applications/applicants.html",
        {
            "job": job,
            "applications": applications,
            "status": status,
            "statuses": Application.Status.choices,
        },
    )


@employer_required
def employer_application_detail(request, pk):
    application = get_object_or_404(
        Application.objects.filter(job__company__user=request.user).select_related(
            "applicant", "job__company"
        ),
        pk=pk,
    )
    status_form = StatusUpdateForm(current_status=application.status)
    notes_form = EmployerNotesForm(instance=application)
    events = application.events.select_related("actor")
    return render(
        request,
        "applications/employer_application_detail.html",
        {
            "application": application,
            "status_form": status_form,
            "notes_form": notes_form,
            "events": events,
        },
    )


@employer_required
@require_POST
def update_status(request, pk):
    application = get_object_or_404(
        Application.objects.filter(job__company__user=request.user),
        pk=pk,
    )
    form = StatusUpdateForm(request.POST, current_status=application.status)
    if form.is_valid():
        try:
            application.transition(
                form.cleaned_data["status"],
                actor=request.user,
                note=form.cleaned_data["note"],
            )
            messages.success(request, "Application status updated.")
        except ValueError as error:
            messages.error(request, str(error))
    else:
        messages.error(request, "Choose a valid next status.")
    return redirect("employer_application_detail", pk=application.pk)


@employer_required
@require_POST
def update_notes(request, pk):
    application = get_object_or_404(
        Application.objects.filter(job__company__user=request.user),
        pk=pk,
    )
    form = EmployerNotesForm(request.POST, instance=application)
    if form.is_valid():
        form.save()
        messages.success(request, "Notes saved.")
    else:
        messages.error(request, "Could not save notes.")
    return redirect("employer_application_detail", pk=application.pk)


@login_required
def download_resume(request, pk):
    application = get_object_or_404(
        Application.objects.select_related("job__company"), pk=pk
    )
    is_owner = application.applicant_id == request.user.id
    is_employer = application.job.company.user_id == request.user.id
    if not (is_owner or is_employer or request.user.is_staff):
        raise Http404

    if not application.resume_file:
        raise Http404

    filename = application.resume_original_name or Path(application.resume_file.name).name
    response = FileResponse(
        application.resume_file.open("rb"),
        as_attachment=True,
        filename=filename,
        content_type="application/octet-stream",
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response
