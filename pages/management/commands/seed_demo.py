from datetime import timedelta

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import User
from applications.models import Application, ApplicationEvent
from companies.models import Company
from jobs.models import Job

DEMO_PASSWORD = "demo12345"

DEMO_PDF = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>endobj
trailer<</Root 1 0 R>>
%%EOF
"""

EMPLOYERS = [
    {
        "email": "employer1@jobsply.local",
        "first_name": "Aarav",
        "last_name": "Shrestha",
        "company": {
            "name": "Northwind Labs",
            "location": "Kathmandu",
            "industry": "Software",
            "size": Company.Size.SMALL,
            "description": "A product engineering studio building tools for small businesses.",
            "website": "https://example.com/northwind",
        },
    },
    {
        "email": "employer2@jobsply.local",
        "first_name": "Maya",
        "last_name": "Karki",
        "company": {
            "name": "Harbor & Co",
            "location": "Lalitpur",
            "industry": "Design",
            "size": Company.Size.STARTUP,
            "description": "A design-led team creating clear digital experiences.",
            "website": "https://example.com/harbor",
        },
    },
    {
        "email": "employer3@jobsply.local",
        "first_name": "Rohan",
        "last_name": "Bista",
        "company": {
            "name": "Orbit Systems",
            "location": "Remote",
            "industry": "Data & AI",
            "size": Company.Size.MEDIUM,
            "description": "A distributed data team helping organisations make better decisions.",
            "website": "https://example.com/orbit",
        },
    },
    {
        "email": "employer4@jobsply.local",
        "first_name": "Sneha",
        "last_name": "Gurung",
        "company": {
            "name": "Lumen Works",
            "location": "Pokhara",
            "industry": "Operations",
            "size": Company.Size.SMALL,
            "description": "Operations and customer experience for growing teams.",
            "website": "https://example.com/lumen",
        },
    },
]

SEEKERS = [
    ("seeker1@jobsply.local", "Bipin", "Rijal", "Kathmandu", "Backend and data-focused developer"),
    ("seeker2@jobsply.local", "Sarthak", "Rasaily", "Lalitpur", "Product-minded software engineer"),
    ("seeker3@jobsply.local", "Nisha", "Adhikari", "Bhaktapur", "Data analyst and visual storyteller"),
    ("seeker4@jobsply.local", "Kritika", "Sharma", "Pokhara", "Frontend developer and designer"),
    ("seeker5@jobsply.local", "Aayush", "Thapa", "Biratnagar", "QA engineer with a systems mindset"),
    ("seeker6@jobsply.local", "Prakriti", "Joshi", "Kathmandu", "Operations and customer success"),
]

JOBS = [
    ("Backend Engineer", "Northwind Labs", "software", "Kathmandu", Job.RemoteType.HYBRID, Job.EmploymentType.FULL_TIME, 90000, 140000, Job.Status.PUBLISHED),
    ("Data Analyst", "Orbit Systems", "data", "Remote", Job.RemoteType.REMOTE, Job.EmploymentType.FULL_TIME, 70000, 110000, Job.Status.PUBLISHED),
    ("Product Designer", "Harbor & Co", "design", "Lalitpur", Job.RemoteType.HYBRID, Job.EmploymentType.FULL_TIME, 65000, 100000, Job.Status.PUBLISHED),
    ("Frontend Developer", "Northwind Labs", "software", "Kathmandu", Job.RemoteType.ONSITE, Job.EmploymentType.FULL_TIME, 80000, 120000, Job.Status.PUBLISHED),
    ("DevOps Engineer", "Orbit Systems", "software", "Remote", Job.RemoteType.REMOTE, Job.EmploymentType.CONTRACT, 100000, 150000, Job.Status.PUBLISHED),
    ("Machine Learning Engineer", "Orbit Systems", "data", "Remote", Job.RemoteType.REMOTE, Job.EmploymentType.FULL_TIME, 120000, 180000, Job.Status.PUBLISHED),
    ("Marketing Manager", "Lumen Works", "marketing", "Pokhara", Job.RemoteType.HYBRID, Job.EmploymentType.FULL_TIME, 60000, 90000, Job.Status.PUBLISHED),
    ("Operations Associate", "Lumen Works", "operations", "Pokhara", Job.RemoteType.ONSITE, Job.EmploymentType.FULL_TIME, 45000, 65000, Job.Status.PUBLISHED),
    ("QA Engineer", "Northwind Labs", "software", "Kathmandu", Job.RemoteType.HYBRID, Job.EmploymentType.FULL_TIME, 60000, 90000, Job.Status.PUBLISHED),
    ("Business Analyst Intern", "Orbit Systems", "data", "Remote", Job.RemoteType.REMOTE, Job.EmploymentType.INTERNSHIP, 25000, 35000, Job.Status.PUBLISHED),
    ("Platform Engineer", "Northwind Labs", "software", "Kathmandu", Job.RemoteType.HYBRID, Job.EmploymentType.FULL_TIME, 110000, 160000, Job.Status.DRAFT),
    ("Content Strategist", "Harbor & Co", "marketing", "Lalitpur", Job.RemoteType.REMOTE, Job.EmploymentType.PART_TIME, 40000, 60000, Job.Status.CLOSED),
]

APPLICATIONS = [
    (0, 0, Application.Status.SHORTLISTED),
    (0, 1, Application.Status.UNDER_REVIEW),
    (1, 2, Application.Status.INTERVIEW),
    (1, 3, Application.Status.SUBMITTED),
    (2, 4, Application.Status.REJECTED),
    (3, 0, Application.Status.SUBMITTED),
    (3, 5, Application.Status.UNDER_REVIEW),
    (4, 1, Application.Status.OFFER),
    (5, 2, Application.Status.SHORTLISTED),
    (6, 5, Application.Status.SUBMITTED),
    (7, 0, Application.Status.WITHDRAWN),
    (7, 3, Application.Status.UNDER_REVIEW),
    (8, 4, Application.Status.HIRED),
    (8, 1, Application.Status.REJECTED),
    (9, 2, Application.Status.SUBMITTED),
    (9, 5, Application.Status.UNDER_REVIEW),
    (0, 3, Application.Status.INTERVIEW),
    (1, 4, Application.Status.SUBMITTED),
    (5, 5, Application.Status.OFFER),
    (3, 2, Application.Status.SHORTLISTED),
]


class Command(BaseCommand):
    help = "Create deterministic demo data for JobsPly."

    def add_arguments(self, parser):
        parser.add_argument(
            "--fresh",
            action="store_true",
            help="Delete seeded users and their cascading demo data first.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Allow seeding when DEBUG=False. Use only on a trusted local demo.",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError(
                "seed_demo is for local development. Set DJANGO_DEBUG=True or pass --force."
            )
        if options["fresh"]:
            self._fresh()

        employers = {}
        for spec in EMPLOYERS:
            user = self._user(
                spec["email"],
                spec["first_name"],
                spec["last_name"],
                User.Role.EMPLOYER,
            )
            company, _ = Company.objects.get_or_create(
                user=user,
                defaults=spec["company"],
            )
            employers[company.name] = company

        seekers = []
        for email, first_name, last_name, location, headline in SEEKERS:
            user = self._user(email, first_name, last_name, User.Role.SEEKER)
            profile = user.seeker_profile
            profile.headline = headline
            profile.location = location
            profile.bio = (
                f"{first_name} is a {headline.lower()} based in {location}. "
                "This is demo profile text for the JobsPly portfolio project."
            )
            if not profile.resume_file:
                profile.resume_file.save(
                    "demo_resume.pdf", ContentFile(DEMO_PDF), save=False
                )
                profile.resume_original_name = "demo_resume.pdf"
                profile.resume_updated_at = timezone.now()
            profile.save()
            seekers.append(user)

        jobs = []
        now = timezone.now()
        for index, (title, company_name, category, location, remote, employment, salary_min, salary_max, status) in enumerate(JOBS):
            company = employers[company_name]
            defaults = {
                "description": (
                    f"{company.name} is looking for a {title} to join the team. "
                    "You will work with a small, practical group and own real outcomes."
                ),
                "requirements": (
                    "Relevant coursework or hands-on experience, clear communication, "
                    "and the ability to learn quickly. This is demo content."
                ),
                "location": location,
                "remote_type": remote,
                "employment_type": employment,
                "category": category,
                "salary_min": salary_min,
                "salary_max": salary_max,
                "currency": Job.Currency.NPR,
                "status": status,
                "published_at": now - timedelta(days=index + 2) if status == Job.Status.PUBLISHED else None,
                "expires_at": now + timedelta(days=30) if status == Job.Status.PUBLISHED else None,
                "closed_at": now - timedelta(days=1) if status == Job.Status.CLOSED else None,
            }
            job, created = Job.objects.get_or_create(
                title=title, company=company, defaults=defaults
            )
            if created:
                job.save()
            jobs.append(job)

        for job_index, seeker_index, target_status in APPLICATIONS:
            job = jobs[job_index]
            seeker = seekers[seeker_index]
            application, created = Application.objects.get_or_create(
                job=job,
                applicant=seeker,
                defaults={
                    "cover_letter": (
                        f"I am interested in the {job.title} role at {job.company.name}. "
                        "This is demo cover-letter text for the portfolio project."
                    ),
                    "resume_original_name": "demo_resume.pdf",
                },
            )
            if not created:
                continue
            application.resume_file.save(
                "demo_resume.pdf", ContentFile(DEMO_PDF), save=False
            )
            application.save()
            ApplicationEvent.objects.create(
                application=application,
                from_status="",
                to_status=Application.Status.SUBMITTED,
                note="Application submitted.",
                actor=seeker,
            )
            self._advance(application, target_status, job.company.user)

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data ready. "
                "Employer: employer1@jobsply.local / demo12345 · "
                "Seeker: seeker1@jobsply.local / demo12345"
            )
        )

    def _user(self, email, first_name, last_name, role, **extra):
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "first_name": first_name,
                "last_name": last_name,
                "role": role,
                **extra,
            },
        )
        if created:
            user.set_password(DEMO_PASSWORD)
            user.save()
        else:
            changed = False
            if user.role != role:
                user.role = role
                changed = True
            for key, value in extra.items():
                if getattr(user, key) != value:
                    setattr(user, key, value)
                    changed = True
            if changed:
                user.save()
        return user

    def _advance(self, application, target_status, employer_user):
        if target_status == Application.Status.SUBMITTED:
            return
        paths = {
            Application.Status.UNDER_REVIEW: [Application.Status.UNDER_REVIEW],
            Application.Status.SHORTLISTED: [
                Application.Status.UNDER_REVIEW,
                Application.Status.SHORTLISTED,
            ],
            Application.Status.INTERVIEW: [
                Application.Status.UNDER_REVIEW,
                Application.Status.SHORTLISTED,
                Application.Status.INTERVIEW,
            ],
            Application.Status.OFFER: [
                Application.Status.UNDER_REVIEW,
                Application.Status.SHORTLISTED,
                Application.Status.INTERVIEW,
                Application.Status.OFFER,
            ],
            Application.Status.HIRED: [
                Application.Status.UNDER_REVIEW,
                Application.Status.SHORTLISTED,
                Application.Status.INTERVIEW,
                Application.Status.OFFER,
                Application.Status.HIRED,
            ],
            Application.Status.REJECTED: [Application.Status.REJECTED],
            Application.Status.WITHDRAWN: [Application.Status.WITHDRAWN],
        }
        actor = application.applicant if target_status == Application.Status.WITHDRAWN else employer_user
        for status in paths[target_status]:
            application.transition(status, actor=actor, note=f"Demo transition to {status}.")

    def _fresh(self):
        emails = [spec["email"] for spec in EMPLOYERS] + [spec[0] for spec in SEEKERS]
        emails.append("admin@jobsply.local")
        User.objects.filter(email__in=emails).delete()
