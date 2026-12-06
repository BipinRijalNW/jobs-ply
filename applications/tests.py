from datetime import timedelta

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from applications.models import Application, ApplicationEvent, SavedJob
from companies.models import Company
from jobs.models import Job

PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def make_user(email, role=User.Role.SEEKER, password="testpass123"):
    return User.objects.create_user(email=email, password=password, role=role)


def make_company(user, name="Northwind Labs"):
    return Company.objects.create(user=user, name=name, location="Kathmandu")


def make_job(company, title="Backend Engineer", **kwargs):
    defaults = {
        "company": company,
        "title": title,
        "description": "Build reliable services.",
        "requirements": "Python and SQL.",
        "location": "Kathmandu",
        "employment_type": Job.EmploymentType.FULL_TIME,
        "remote_type": Job.RemoteType.HYBRID,
        "category": Job.Category.SOFTWARE,
        "salary_min": 50000,
        "salary_max": 80000,
        "status": Job.Status.PUBLISHED,
        "published_at": timezone.now(),
    }
    defaults.update(kwargs)
    return Job.objects.create(**defaults)


def add_resume(profile):
    profile.resume_file = SimpleUploadedFile("resume.pdf", PDF, content_type="application/pdf")
    profile.resume_original_name = "resume.pdf"
    profile.resume_updated_at = timezone.now()
    profile.save()
    return profile


class ApplicationFlowTests(TestCase):
    def setUp(self):
        self.employer = make_user("employer@example.com", User.Role.EMPLOYER)
        self.company = make_company(self.employer)
        self.job = make_job(self.company)
        self.seeker = make_user("seeker@example.com", User.Role.SEEKER)
        add_resume(self.seeker.seeker_profile)
        self.client.force_login(self.seeker)

    def test_apply_creates_application_event_and_resume_snapshot(self):
        response = self.client.post(
            reverse("apply", args=[self.job.slug]),
            {"cover_letter": "I would like to join."},
        )
        application = Application.objects.get(job=self.job, applicant=self.seeker)
        self.assertRedirects(response, reverse("application_detail", args=[application.pk]))
        self.assertEqual(application.status, Application.Status.SUBMITTED)
        self.assertEqual(application.resume_original_name, "resume.pdf")
        self.assertEqual(application.events.count(), 1)
        self.assertEqual(application.events.first().to_status, Application.Status.SUBMITTED)
        self.assertTrue(application.resume_file)

    def test_resume_snapshot_survives_profile_replacement(self):
        self.client.post(reverse("apply", args=[self.job.slug]), {"cover_letter": "First."})
        application = Application.objects.get(job=self.job, applicant=self.seeker)
        application.resume_file.open("rb")
        original = application.resume_file.read()
        application.resume_file.close()

        profile = self.seeker.seeker_profile
        profile.resume_file = SimpleUploadedFile(
            "new-resume.pdf",
            b"%PDF-1.4 new resume",
            content_type="application/pdf",
        )
        profile.save()

        application.resume_file.open("rb")
        current = application.resume_file.read()
        application.resume_file.close()
        self.assertEqual(original, current)

    def test_duplicate_application_blocked(self):
        self.client.post(reverse("apply", args=[self.job.slug]), {"cover_letter": "First."})
        response = self.client.post(reverse("apply", args=[self.job.slug]), {"cover_letter": "Second."})
        self.assertEqual(Application.objects.filter(job=self.job, applicant=self.seeker).count(), 1)
        self.assertEqual(response.status_code, 302)

    def test_apply_without_resume_redirects(self):
        self.seeker.seeker_profile.resume_file.delete()
        self.seeker.seeker_profile.resume_original_name = ""
        self.seeker.seeker_profile.save()
        response = self.client.get(reverse("apply", args=[self.job.slug]))
        self.assertRedirects(response, reverse("resume"))

    def test_cannot_apply_to_draft_or_closed_job(self):
        draft = make_job(self.company, "Draft", status=Job.Status.DRAFT, published_at=None)
        response = self.client.get(reverse("apply", args=[draft.slug]))
        self.assertEqual(response.status_code, 404)
        closed = make_job(self.company, "Closed", status=Job.Status.CLOSED, closed_at=timezone.now())
        response = self.client.get(reverse("apply", args=[closed.slug]))
        self.assertEqual(response.status_code, 404)

    def test_withdraw_sets_status_and_event(self):
        self.client.post(reverse("apply", args=[self.job.slug]), {"cover_letter": "Hello."})
        application = Application.objects.get(job=self.job, applicant=self.seeker)
        response = self.client.post(reverse("withdraw_application", args=[application.pk]))
        self.assertRedirects(response, reverse("application_detail", args=[application.pk]))
        application.refresh_from_db()
        self.assertEqual(application.status, Application.Status.WITHDRAWN)
        self.assertIsNotNone(application.withdrawn_at)
        self.assertEqual(application.events.last().to_status, Application.Status.WITHDRAWN)

    def test_another_seeker_cannot_view_application(self):
        self.client.post(reverse("apply", args=[self.job.slug]), {"cover_letter": "Hello."})
        application = Application.objects.get(job=self.job, applicant=self.seeker)
        other = make_user("other-seeker@example.com", User.Role.SEEKER)
        self.client.force_login(other)
        response = self.client.get(reverse("application_detail", args=[application.pk]))
        self.assertEqual(response.status_code, 404)
        response = self.client.post(reverse("withdraw_application", args=[application.pk]))
        self.assertEqual(response.status_code, 404)

    def test_saved_job_toggle_is_idempotent(self):
        response = self.client.post(reverse("toggle_save", args=[self.job.slug]))
        self.assertRedirects(response, self.job.get_absolute_url())
        self.assertTrue(SavedJob.objects.filter(user=self.seeker, job=self.job).exists())
        self.client.post(reverse("toggle_save", args=[self.job.slug]))
        self.assertFalse(SavedJob.objects.filter(user=self.seeker, job=self.job).exists())

    def test_saved_closed_job_can_be_removed(self):
        saved = SavedJob.objects.create(user=self.seeker, job=self.job)
        self.job.status = Job.Status.CLOSED
        self.job.closed_at = timezone.now()
        self.job.save()
        response = self.client.get(reverse("saved_jobs"))
        self.assertContains(response, "No longer open")
        response = self.client.post(reverse("remove_saved_job", args=[saved.pk]))
        self.assertRedirects(response, reverse("saved_jobs"))
        self.assertFalse(SavedJob.objects.filter(pk=saved.pk).exists())

    def test_post_without_csrf_is_rejected(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.seeker)
        response = csrf_client.post(
            reverse("apply", args=[self.job.slug]),
            {"cover_letter": "No token."},
        )
        self.assertEqual(response.status_code, 403)

    def test_resume_is_stored_in_private_media(self):
        profile = self.seeker.seeker_profile
        self.assertTrue(profile.resume_file.name.startswith("resumes/"))
        self.assertEqual(str(profile.resume_file.storage.location), str(settings.PRIVATE_MEDIA_ROOT))


class EmployerApplicationTests(TestCase):
    def setUp(self):
        self.employer = make_user("employer@example.com", User.Role.EMPLOYER)
        self.other_employer = make_user("other-employer@example.com", User.Role.EMPLOYER)
        self.company = make_company(self.employer)
        self.other_company = make_company(self.other_employer, "Other Co")
        self.job = make_job(self.company)
        self.seeker = make_user("seeker@example.com", User.Role.SEEKER)
        add_resume(self.seeker.seeker_profile)
        self.application = Application.objects.create(
            job=self.job,
            applicant=self.seeker,
            resume_file=SimpleUploadedFile("resume.pdf", PDF, content_type="application/pdf"),
            resume_original_name="resume.pdf",
            cover_letter="Hello.",
        )
        ApplicationEvent.objects.create(
            application=self.application,
            from_status="",
            to_status=Application.Status.SUBMITTED,
            note="Submitted.",
            actor=self.seeker,
        )
        self.client.force_login(self.employer)

    def test_employer_sees_only_own_applicants(self):
        response = self.client.get(reverse("applicants", args=[self.job.slug]))
        self.assertContains(response, "seeker@example.com")
        self.client.force_login(self.other_employer)
        response = self.client.get(reverse("applicants", args=[self.job.slug]))
        self.assertEqual(response.status_code, 404)

    def test_other_employer_cannot_update_status(self):
        self.client.force_login(self.other_employer)
        response = self.client.post(
            reverse("update_status", args=[self.application.pk]),
            {"status": Application.Status.UNDER_REVIEW, "note": "Not mine."},
        )
        self.assertEqual(response.status_code, 404)
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.SUBMITTED)

    def test_other_employer_cannot_view_or_note_application(self):
        self.client.force_login(self.other_employer)
        response = self.client.get(
            reverse("employer_application_detail", args=[self.application.pk])
        )
        self.assertEqual(response.status_code, 404)
        response = self.client.post(
            reverse("update_notes", args=[self.application.pk]),
            {"employer_notes": "Not mine."},
        )
        self.assertEqual(response.status_code, 404)
        self.application.refresh_from_db()
        self.assertEqual(self.application.employer_notes, "")

    def test_employer_can_update_status_and_event_is_logged(self):
        response = self.client.post(
            reverse("update_status", args=[self.application.pk]),
            {"status": Application.Status.UNDER_REVIEW, "note": "Strong profile."},
        )
        self.assertRedirects(response, reverse("employer_application_detail", args=[self.application.pk]))
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.UNDER_REVIEW)
        self.assertEqual(self.application.events.last().to_status, Application.Status.UNDER_REVIEW)
        self.assertEqual(self.application.events.last().note, "Strong profile.")

    def test_illegal_transition_is_rejected(self):
        response = self.client.post(
            reverse("update_status", args=[self.application.pk]),
            {"status": Application.Status.HIRED, "note": "Skip steps."},
        )
        self.assertRedirects(response, reverse("employer_application_detail", args=[self.application.pk]))
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, Application.Status.SUBMITTED)
        self.assertEqual(self.application.events.count(), 1)

    def test_employer_can_save_notes(self):
        response = self.client.post(
            reverse("update_notes", args=[self.application.pk]),
            {"employer_notes": "Call next week."},
        )
        self.assertRedirects(response, reverse("employer_application_detail", args=[self.application.pk]))
        self.application.refresh_from_db()
        self.assertEqual(self.application.employer_notes, "Call next week.")

    def test_resume_download_permissions(self):
        response = self.client.get(reverse("download_resume", args=[self.application.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.client.force_login(self.seeker)
        response = self.client.get(reverse("download_resume", args=[self.application.pk]))
        self.assertEqual(response.status_code, 200)
        unrelated = make_user("unrelated@example.com", User.Role.SEEKER)
        self.client.force_login(unrelated)
        response = self.client.get(reverse("download_resume", args=[self.application.pk]))
        self.assertEqual(response.status_code, 404)

    def test_anonymous_resume_download_redirects(self):
        self.client.logout()
        response = self.client.get(reverse("download_resume", args=[self.application.pk]))
        self.assertEqual(response.status_code, 302)
