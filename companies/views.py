from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import employer_required
from jobs.models import Job

from .forms import CompanyForm
from .models import Company


def company_list(request):
    now = timezone.now()
    companies = Company.objects.annotate(
        open_jobs=Count(
            "jobs",
            filter=Q(jobs__status=Job.Status.PUBLISHED, jobs__closed_at__isnull=True)
            & (Q(jobs__expires_at__isnull=True) | Q(jobs__expires_at__gt=now)),
        )
    ).order_by("name")
    return render(request, "companies/list.html", {"companies": companies})


def company_detail(request, slug):
    company = get_object_or_404(Company, slug=slug)
    jobs = company.jobs.open()
    return render(request, "companies/detail.html", {"company": company, "jobs": jobs})


@employer_required
def company_edit(request):
    company = getattr(request.user, "company", None)
    if company is None:
        company = Company(
            user=request.user,
            name=request.user.get_full_name() or "My company",
        )
    form = CompanyForm(
        request.POST or None,
        request.FILES or None,
        instance=company,
    )
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Company profile saved.")
        return redirect("employer_dashboard")
    return render(request, "companies/form.html", {"form": form, "company": company})
