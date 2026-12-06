from pathlib import Path

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.files import File
from django.core.paginator import Paginator
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import employer_required, seeker_required
from applications.forms import ApplicationForm
from applications.models import Application, ApplicationEvent, SavedJob

from .forms import JobForm, JobSearchForm
from .models import Job


def job_list(request):
    form = JobSearchForm(request.GET or None)
    jobs = Job.objects.open().select_related("company")

    if form.is_valid():
        data = form.cleaned_data
        if data.get("q"):
            query = data["q"]
            jobs = jobs.filter(
                Q(title__icontains=query)
                | Q(company__name__icontains=query)
                | Q(description__icontains=query)
            )
        if data.get("location"):
            jobs = jobs.filter(location__icontains=data["location"])
        if data.get("employment_type"):
            jobs = jobs.filter(employment_type=data["employment_type"])
        if data.get("remote_type"):
            jobs = jobs.filter(remote_type=data["remote_type"])
        if data.get("category"):
            jobs = jobs.filter(category=data["category"])

    jobs = jobs.order_by("-published_at", "-created_at")
    paginator = Paginator(jobs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    query = request.GET.copy()
    query.pop("page", None)
    querystring = query.urlencode()

    return render(
        request,
        "jobs/list.html",
        {
            "form": form,
            "page_obj": page_obj,
            "jobs": page_obj.object_list,
            "querystring": querystring,
            "total": paginator.count,
        },
    )


def job_detail(request, slug):
    job = get_object_or_404(
        Job.objects.open().select_related("company"), slug=slug
    )
    has_applied = False
    is_saved = False
    if request.user.is_authenticated and request.user.is_seeker:
        has_applied = Application.objects.filter(
            job=job, applicant=request.user
        ).exists()
        is_saved = SavedJob.objects.filter(user=request.user, job=job).exists()
    return render(
        request,
        "jobs/detail.html",
        {"job": job, "has_applied": has_applied, "is_saved": is_saved},
    )


@seeker_required
@require_POST
def toggle_save(request, slug):
    job = get_object_or_404(Job.objects.open(), slug=slug)
    saved, created = SavedJob.objects.get_or_create(user=request.user, job=job)
    if not created:
        saved.delete()
        messages.info(request, "Job removed from saved jobs.")
    else:
        messages.success(request, "Job saved.")
    return redirect(job.get_absolute_url())


@seeker_required
def apply_to_job(request, slug):
    job = get_object_or_404(Job.objects.open().select_related("company"), slug=slug)
    if job.company.user_id == request.user.id:
        raise PermissionDenied("You cannot apply to your own company's job.")

    existing = Application.objects.filter(job=job, applicant=request.user).first()
    if existing:
        messages.info(request, "You have already applied to this job.")
        return redirect("application_detail", pk=existing.pk)

    profile = request.user.seeker_profile
    if not profile.resume_file:
        messages.warning(request, "Upload a resume before applying.")
        return redirect("resume")

    form = ApplicationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        application = Application(
            job=job,
            applicant=request.user,
            cover_letter=form.cleaned_data["cover_letter"],
            resume_original_name=profile.resume_original_name
            or Path(profile.resume_file.name).name,
        )
        profile.resume_file.open("rb")
        application.resume_file.save(
            Path(profile.resume_file.name).name,
            File(profile.resume_file.file),
            save=False,
        )
        profile.resume_file.close()
        try:
            application.save()
        except IntegrityError:
            application.resume_file.delete(save=False)
            existing = Application.objects.filter(
                job=job, applicant=request.user
            ).first()
            messages.info(request, "You have already applied to this job.")
            if existing:
                return redirect("application_detail", pk=existing.pk)
            return redirect(job.get_absolute_url())
        ApplicationEvent.objects.create(
            application=application,
            from_status="",
            to_status=Application.Status.SUBMITTED,
            note="Application submitted.",
            actor=request.user,
        )
        messages.success(request, "Application submitted.")
        return redirect("application_detail", pk=application.pk)

    return render(request, "applications/apply.html", {"job": job, "form": form})


def _employer_company(request):
    return getattr(request.user, "company", None)


@employer_required
def employer_job_list(request):
    company = _employer_company(request)
    if company is None:
        messages.info(request, "Add your company profile before posting a job.")
        return redirect("employer_company")
    jobs = company.jobs.annotate(applicant_count=Count("applications")).order_by("-created_at")
    return render(request, "jobs/employer_list.html", {"company": company, "jobs": jobs})


@employer_required
def employer_job_create(request):
    company = _employer_company(request)
    if company is None:
        messages.info(request, "Add your company profile before posting a job.")
        return redirect("employer_company")
    form = JobForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        job = form.save(commit=False)
        job.company = company
        job.status = Job.Status.DRAFT
        job.save()
        messages.success(request, "Job saved as a draft. Publish it when you are ready.")
        return redirect("employer_job_list")
    return render(request, "jobs/form.html", {"form": form, "title": "Post a job"})


@employer_required
def employer_job_edit(request, slug):
    job = get_object_or_404(
        Job.objects.filter(company__user=request.user), slug=slug
    )
    form = JobForm(request.POST or None, instance=job)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Job updated.")
        return redirect("employer_job_list")
    return render(request, "jobs/form.html", {"form": form, "title": "Edit job", "job": job})


@employer_required
def employer_job_preview(request, slug):
    job = get_object_or_404(
        Job.objects.filter(company__user=request.user).select_related("company"),
        slug=slug,
    )
    return render(
        request,
        "jobs/detail.html",
        {"job": job, "preview": True, "has_applied": False, "is_saved": False},
    )


@employer_required
@require_POST
def employer_job_publish(request, slug):
    job = get_object_or_404(
        Job.objects.filter(company__user=request.user), slug=slug
    )
    job.status = Job.Status.PUBLISHED
    job.published_at = job.published_at or timezone.now()
    job.closed_at = None
    job.save(update_fields=["status", "published_at", "closed_at", "updated_at"])
    messages.success(request, "Job published.")
    return redirect("employer_job_list")


@employer_required
@require_POST
def employer_job_close(request, slug):
    job = get_object_or_404(
        Job.objects.filter(company__user=request.user), slug=slug
    )
    job.status = Job.Status.CLOSED
    job.closed_at = timezone.now()
    job.save(update_fields=["status", "closed_at", "updated_at"])
    messages.success(request, "Job closed.")
    return redirect("employer_job_list")
