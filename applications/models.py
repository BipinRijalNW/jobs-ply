from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models, transaction
from django.urls import reverse
from django.utils import timezone

from accounts.storage import PrivateMediaStorage
from accounts.validators import resume_upload_to
from jobs.models import Job

private_storage = PrivateMediaStorage()


class Application(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        UNDER_REVIEW = "under_review", "Under review"
        SHORTLISTED = "shortlisted", "Shortlisted"
        INTERVIEW = "interview", "Interview"
        OFFER = "offer", "Offer"
        HIRED = "hired", "Hired"
        REJECTED = "rejected", "Rejected"
        WITHDRAWN = "withdrawn", "Withdrawn"

    TRANSITIONS = {
        Status.SUBMITTED: [Status.UNDER_REVIEW, Status.REJECTED, Status.WITHDRAWN],
        Status.UNDER_REVIEW: [Status.SHORTLISTED, Status.REJECTED, Status.WITHDRAWN],
        Status.SHORTLISTED: [Status.INTERVIEW, Status.REJECTED, Status.WITHDRAWN],
        Status.INTERVIEW: [Status.OFFER, Status.REJECTED, Status.WITHDRAWN],
        Status.OFFER: [Status.HIRED, Status.REJECTED, Status.WITHDRAWN],
        Status.HIRED: [],
        Status.REJECTED: [],
        Status.WITHDRAWN: [],
    }

    TERMINAL_STATUSES = {Status.HIRED, Status.REJECTED, Status.WITHDRAWN}

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    applicant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    resume_file = models.FileField(
        upload_to=resume_upload_to,
        storage=private_storage,
        validators=[FileExtensionValidator(["pdf", "docx"])],
    )
    resume_original_name = models.CharField(max_length=255, blank=True)
    cover_letter = models.TextField(blank=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SUBMITTED
    )
    employer_notes = models.TextField(blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "applicant"], name="unique_application_per_job"
            )
        ]
        indexes = [
            models.Index(fields=["job", "status"]),
            models.Index(fields=["applicant", "-applied_at"]),
        ]

    @property
    def is_terminal(self):
        return self.status in self.TERMINAL_STATUSES

    @property
    def allowed_transitions(self):
        return self.TRANSITIONS.get(self.status, [])

    def transition(self, to_status, actor=None, note=""):
        with transaction.atomic():
            locked = type(self).objects.select_for_update().get(pk=self.pk)
            allowed = locked.TRANSITIONS.get(locked.status, [])
            if to_status not in allowed:
                raise ValueError(
                    f"Cannot move application from {locked.status} to {to_status}."
                )
            from_status = locked.status
            locked.status = to_status
            if to_status == self.Status.WITHDRAWN:
                locked.withdrawn_at = timezone.now()
            locked.save(update_fields=["status", "withdrawn_at", "updated_at"])
            ApplicationEvent.objects.create(
                application=locked,
                from_status=from_status,
                to_status=to_status,
                note=note,
                actor=actor,
            )
            self.status = locked.status
            self.withdrawn_at = locked.withdrawn_at
            self.updated_at = locked.updated_at
        return self

    def get_absolute_url(self):
        return reverse("application_detail", kwargs={"pk": self.pk})

    def __str__(self):
        return f"{self.applicant} → {self.job.title}"


class ApplicationEvent(models.Model):
    application = models.ForeignKey(
        Application, on_delete=models.CASCADE, related_name="events"
    )
    from_status = models.CharField(max_length=20, choices=Application.Status.choices, blank=True)
    to_status = models.CharField(max_length=20, choices=Application.Status.choices)
    note = models.TextField(blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="application_events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.application_id}: {self.from_status or 'new'} → {self.to_status}"


class SavedJob(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_jobs"
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "job"], name="unique_saved_job")
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} saved {self.job}"
