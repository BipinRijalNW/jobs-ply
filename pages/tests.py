from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from companies.models import Company
from jobs.models import Job


class HomeTests(TestCase):
    def test_home_renders_latest_jobs(self):
        employer = User.objects.create_user(
            email="employer@example.com", password="testpass123", role=User.Role.EMPLOYER
        )
        company = Company.objects.create(user=employer, name="Northwind Labs")
        Job.objects.create(
            company=company,
            title="Backend Engineer",
            description="Build things.",
            requirements="Python.",
            location="Kathmandu",
            status=Job.Status.PUBLISHED,
            published_at=timezone.now(),
        )
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Backend Engineer")
        self.assertContains(response, "Northwind Labs")
