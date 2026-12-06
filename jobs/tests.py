from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from jobs.models import Job


def make_user(email, role=User.Role.EMPLOYER, password="testpass123"):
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


class PublicJobTests(TestCase):
    def setUp(self):
        self.employer = make_user("employer@example.com")
        self.company = make_company(self.employer)
        self.job = make_job(self.company)
        self.draft = make_job(self.company, "Draft role", status=Job.Status.DRAFT, published_at=None)
        self.expired = make_job(
            self.company,
            "Expired role",
            expires_at=timezone.now() - timedelta(days=1),
        )

    def test_list_shows_only_open_jobs(self):
        response = self.client.get(reverse("job_list"))
        self.assertContains(response, "Backend Engineer")
        self.assertNotContains(response, "Draft role")
        self.assertNotContains(response, "Expired role")

    def test_draft_detail_returns_404(self):
        response = self.client.get(reverse("job_detail", args=[self.draft.slug]))
        self.assertEqual(response.status_code, 404)

    def test_expired_detail_returns_404(self):
        response = self.client.get(reverse("job_detail", args=[self.expired.slug]))
        self.assertEqual(response.status_code, 404)

    def test_search_matches_title_and_company(self):
        response = self.client.get(reverse("job_list"), {"q": "Northwind"})
        self.assertContains(response, "Backend Engineer")
        response = self.client.get(reverse("job_list"), {"q": "Backend"})
        self.assertContains(response, "Backend Engineer")

    def test_filter_by_type_and_location(self):
        response = self.client.get(
            reverse("job_list"),
            {"employment_type": Job.EmploymentType.FULL_TIME, "location": "Kathmandu"},
        )
        self.assertContains(response, "Backend Engineer")
        response = self.client.get(reverse("job_list"), {"employment_type": Job.EmploymentType.CONTRACT})
        self.assertNotContains(response, "Backend Engineer")

    def test_pagination(self):
        for index in range(10):
            make_job(self.company, f"Role {index}", published_at=timezone.now() - timedelta(minutes=index))
        response = self.client.get(reverse("job_list"), {"page": 2})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["page_obj"].has_previous())


class EmployerJobTests(TestCase):
    def setUp(self):
        self.employer = make_user("employer@example.com")
        self.other = make_user("other@example.com")
        self.company = make_company(self.employer, "Northwind Labs")
        self.other_company = make_company(self.other, "Other Co")
        self.job = make_job(self.company)
        self.client.force_login(self.employer)

    def test_create_job_as_draft(self):
        response = self.client.post(
            reverse("employer_job_create"),
            {
                "title": "Data Analyst",
                "description": "Analyse data.",
                "requirements": "SQL and statistics.",
                "location": "Remote",
                "remote_type": Job.RemoteType.REMOTE,
                "employment_type": Job.EmploymentType.FULL_TIME,
                "category": Job.Category.DATA,
                "salary_min": 60000,
                "salary_max": 90000,
                "currency": Job.Currency.NPR,
                "expires_at": "",
            },
        )
        self.assertRedirects(response, reverse("employer_job_list"))
        job = Job.objects.get(title="Data Analyst")
        self.assertEqual(job.status, Job.Status.DRAFT)
        self.assertEqual(job.company, self.company)

    def test_edit_own_job(self):
        response = self.client.post(
            reverse("employer_job_edit", args=[self.job.slug]),
            {
                "title": "Senior Backend Engineer",
                "description": self.job.description,
                "requirements": self.job.requirements,
                "location": self.job.location,
                "remote_type": self.job.remote_type,
                "employment_type": self.job.employment_type,
                "category": self.job.category,
                "salary_min": self.job.salary_min,
                "salary_max": self.job.salary_max,
                "currency": self.job.currency,
                "expires_at": "",
            },
        )
        self.assertRedirects(response, reverse("employer_job_list"))
        self.job.refresh_from_db()
        self.assertEqual(self.job.title, "Senior Backend Engineer")

    def test_cannot_edit_another_employers_job(self):
        response = self.client.get(reverse("employer_job_edit", args=[self.job.slug]))
        self.assertEqual(response.status_code, 200)
        self.client.force_login(self.other)
        response = self.client.get(reverse("employer_job_edit", args=[self.job.slug]))
        self.assertEqual(response.status_code, 404)
        response = self.client.get(reverse("employer_job_preview", args=[self.job.slug]))
        self.assertEqual(response.status_code, 404)
        response = self.client.post(reverse("employer_job_publish", args=[self.job.slug]))
        self.assertEqual(response.status_code, 404)
        response = self.client.post(reverse("employer_job_close", args=[self.job.slug]))
        self.assertEqual(response.status_code, 404)

    def test_publish_and_close_job(self):
        self.job.status = Job.Status.DRAFT
        self.job.published_at = None
        self.job.save()
        response = self.client.get(reverse("employer_job_preview", args=[self.job.slug]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Preview")
        response = self.client.post(reverse("employer_job_publish", args=[self.job.slug]))
        self.assertRedirects(response, reverse("employer_job_list"))
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.PUBLISHED)
        self.assertIsNotNone(self.job.published_at)

        response = self.client.post(reverse("employer_job_close", args=[self.job.slug]))
        self.assertRedirects(response, reverse("employer_job_list"))
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, Job.Status.CLOSED)
        self.assertIsNotNone(self.job.closed_at)

    def test_company_page_lists_open_jobs(self):
        response = self.client.get(reverse("company_detail", args=[self.company.slug]))
        self.assertContains(response, "Backend Engineer")
