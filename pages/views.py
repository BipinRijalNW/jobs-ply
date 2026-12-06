from django.db.models import Count, Q
from django.shortcuts import render
from django.utils import timezone

from companies.models import Company
from jobs.models import Job


def home(request):
    now = timezone.now()
    jobs = Job.objects.open().select_related("company")[:6]
    companies = Company.objects.annotate(
        open_jobs=Count(
            "jobs",
            filter=Q(jobs__status=Job.Status.PUBLISHED, jobs__closed_at__isnull=True)
            & (Q(jobs__expires_at__isnull=True) | Q(jobs__expires_at__gt=now)),
        )
    ).order_by("name")[:4]
    return render(request, "pages/home.html", {"jobs": jobs, "companies": companies})
