from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from companies.models import Company


def make_user(email, role=User.Role.EMPLOYER):
    return User.objects.create_user(email=email, password="testpass123", role=role)


class CompanyTests(TestCase):
    def setUp(self):
        self.employer = make_user("employer@example.com")
        self.company = Company.objects.create(
            user=self.employer,
            name="Northwind Labs",
            location="Kathmandu",
            industry="Software",
            description="A product engineering studio.",
        )

    def test_company_list_and_detail(self):
        response = self.client.get(reverse("company_list"))
        self.assertContains(response, "Northwind Labs")
        response = self.client.get(reverse("company_detail", args=[self.company.slug]))
        self.assertContains(response, "Northwind Labs")

    def test_employer_can_update_company(self):
        self.client.force_login(self.employer)
        response = self.client.post(
            reverse("employer_company"),
            {
                "name": "Northwind Labs",
                "website": "https://example.com",
                "location": "Kathmandu",
                "industry": "Software",
                "size": Company.Size.SMALL,
                "description": "Updated description.",
            },
        )
        self.assertRedirects(response, reverse("employer_dashboard"))
        self.company.refresh_from_db()
        self.assertEqual(self.company.description, "Updated description.")

    def test_seeker_cannot_edit_company(self):
        seeker = make_user("seeker@example.com", User.Role.SEEKER)
        self.client.force_login(seeker)
        response = self.client.get(reverse("employer_company"))
        self.assertEqual(response.status_code, 403)

    def test_company_page_does_not_create_company_on_get(self):
        new_employer = make_user("new-employer@example.com", User.Role.EMPLOYER)
        self.client.force_login(new_employer)
        response = self.client.get(reverse("employer_company"))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Company.objects.filter(user=new_employer).exists())
