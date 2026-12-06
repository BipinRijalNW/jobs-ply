from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import SeekerProfile, User

PDF = b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"


def make_user(email, role=User.Role.SEEKER, password="testpass123"):
    user = User.objects.create_user(email=email, password=password, role=role)
    return user


class RegistrationTests(TestCase):
    def test_seeker_registration_creates_profile_and_logs_in(self):
        response = self.client.post(
            reverse("register_seeker"),
            {
                "first_name": "Test",
                "last_name": "Seeker",
                "email": "new-seeker@example.com",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("profile"))
        user = User.objects.get(email="new-seeker@example.com")
        self.assertEqual(user.role, User.Role.SEEKER)
        self.assertTrue(SeekerProfile.objects.filter(user=user).exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_employer_registration_sets_role_and_redirects_to_company(self):
        response = self.client.post(
            reverse("register_employer"),
            {
                "first_name": "Test",
                "last_name": "Employer",
                "email": "new-employer@example.com",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("employer_company"), fetch_redirect_response=False)
        user = User.objects.get(email="new-employer@example.com")
        self.assertEqual(user.role, User.Role.EMPLOYER)
        self.assertFalse(hasattr(user, "company"))

    def test_duplicate_email_rejected(self):
        make_user("duplicate@example.com")
        response = self.client.post(
            reverse("register_seeker"),
            {
                "first_name": "Test",
                "last_name": "Seeker",
                "email": "duplicate@example.com",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already exists")

    def test_registration_ignores_role_and_staff_payload(self):
        response = self.client.post(
            reverse("register_seeker"),
            {
                "first_name": "Test",
                "last_name": "Seeker",
                "email": "tamper@example.com",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
                "role": User.Role.EMPLOYER,
                "is_staff": "True",
            },
        )
        self.assertRedirects(response, reverse("profile"))
        user = User.objects.get(email="tamper@example.com")
        self.assertEqual(user.role, User.Role.SEEKER)
        self.assertFalse(user.is_staff)

    def test_login_uses_email(self):
        user = make_user("login@example.com", password="StrongPass123!")
        response = self.client.post(
            reverse("login"),
            {"username": "login@example.com", "password": "StrongPass123!"},
        )
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)


class RoleAccessTests(TestCase):
    def setUp(self):
        self.seeker = make_user("seeker@example.com", User.Role.SEEKER)
        self.employer = make_user("employer@example.com", User.Role.EMPLOYER)

    def test_seeker_cannot_access_employer_dashboard(self):
        self.client.force_login(self.seeker)
        response = self.client.get(reverse("employer_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_employer_cannot_access_seeker_profile(self):
        self.client.force_login(self.employer)
        response = self.client.get(reverse("profile"))
        self.assertEqual(response.status_code, 403)


class ProfileTests(TestCase):
    def setUp(self):
        self.seeker = make_user("profile@example.com", User.Role.SEEKER)
        self.client.force_login(self.seeker)

    def test_profile_update(self):
        response = self.client.post(
            reverse("profile"),
            {
                "headline": "Backend developer",
                "location": "Kathmandu",
                "phone": "9800000000",
                "bio": "I build small, reliable systems.",
            },
        )
        self.assertRedirects(response, reverse("profile"))
        profile = self.seeker.seeker_profile
        profile.refresh_from_db()
        self.assertEqual(profile.headline, "Backend developer")

    def test_valid_resume_upload(self):
        response = self.client.post(
            reverse("resume"),
            {"resume_file": SimpleUploadedFile("cv.pdf", PDF, content_type="application/pdf")},
        )
        self.assertRedirects(response, reverse("profile"))
        profile = self.seeker.seeker_profile
        profile.refresh_from_db()
        self.assertTrue(profile.resume_file)
        self.assertEqual(profile.resume_original_name, "cv.pdf")

    def test_wrong_extension_rejected(self):
        response = self.client.post(
            reverse("resume"),
            {"resume_file": SimpleUploadedFile("cv.exe", b"MZ", content_type="application/octet-stream")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "PDF or DOCX")

    def test_wrong_magic_bytes_rejected(self):
        response = self.client.post(
            reverse("resume"),
            {"resume_file": SimpleUploadedFile("cv.pdf", b"not a pdf", content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid PDF")

    def test_oversized_resume_rejected(self):
        oversized = b"%PDF-1.4\n" + b"x" * (5 * 1024 * 1024)
        response = self.client.post(
            reverse("resume"),
            {"resume_file": SimpleUploadedFile("big.pdf", oversized, content_type="application/pdf")},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "5 MB")
