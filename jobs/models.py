from django.db import models
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from companies.models import Company


class JobQuerySet(models.QuerySet):
    def open(self):
        now = timezone.now()
        return (
            self.filter(status=Job.Status.PUBLISHED)
            .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
            .filter(closed_at__isnull=True)
        )


class Job(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CLOSED = "closed", "Closed"

    class RemoteType(models.TextChoices):
        ONSITE = "onsite", "On-site"
        HYBRID = "hybrid", "Hybrid"
        REMOTE = "remote", "Remote"

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"

    class Category(models.TextChoices):
        SOFTWARE = "software", "Software engineering"
        DATA = "data", "Data & analytics"
        DESIGN = "design", "Design"
        PRODUCT = "product", "Product"
        MARKETING = "marketing", "Marketing"
        OPERATIONS = "operations", "Operations"
        OTHER = "other", "Other"

    class Currency(models.TextChoices):
        NPR = "NPR", "NPR"
        USD = "USD", "USD"
        EUR = "EUR", "EUR"
        GBP = "GBP", "GBP"

    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    description = models.TextField()
    requirements = models.TextField()
    location = models.CharField(max_length=120)
    remote_type = models.CharField(
        max_length=10, choices=RemoteType.choices, default=RemoteType.ONSITE
    )
    employment_type = models.CharField(
        max_length=15, choices=EmploymentType.choices, default=EmploymentType.FULL_TIME
    )
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.SOFTWARE
    )
    salary_min = models.PositiveIntegerField(null=True, blank=True)
    salary_max = models.PositiveIntegerField(null=True, blank=True)
    currency = models.CharField(max_length=3, choices=Currency.choices, default=Currency.NPR)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = JobQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "-published_at"]),
            models.Index(fields=["location"]),
            models.Index(fields=["employment_type"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(salary_min__isnull=True)
                | Q(salary_max__isnull=True)
                | Q(salary_min__lte=models.F("salary_max")),
                name="job_salary_min_lte_max",
            )
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:150] or "job"
            slug = base
            counter = 2
            while Job.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def is_open(self):
        return (
            self.status == self.Status.PUBLISHED
            and self.closed_at is None
            and (self.expires_at is None or self.expires_at > timezone.now())
        )

    @property
    def salary_display(self):
        if self.salary_min is None and self.salary_max is None:
            return "Salary not disclosed"
        if self.salary_min is not None and self.salary_max is not None:
            return f"{self.currency} {self.salary_min:,}–{self.salary_max:,}"
        if self.salary_min is not None:
            return f"{self.currency} {self.salary_min:,}+"
        return f"Up to {self.currency} {self.salary_max:,}"

    def get_absolute_url(self):
        return reverse("job_detail", kwargs={"slug": self.slug})

    def __str__(self):
        return f"{self.title} — {self.company.name}"
