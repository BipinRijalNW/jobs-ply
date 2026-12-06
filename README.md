# JobsPly

**A job application management system built with Django.**

JobsPly helps job seekers discover roles, apply with a resume, and follow every status change. Employers create a company profile, publish roles, and manage applicants through a clear workflow — without spreadsheets or lost email threads.

**Live demo:** [jobs-ply.onrender.com](https://jobs-ply.onrender.com) — a free instance, so the first load may take up to a minute.

![JobsPly home](docs/screenshots/home.png)

## Features

### For job seekers

- Create a profile and upload one resume (PDF or DOCX, max 5 MB)
- Search and filter roles by keyword, location, job type, work mode, and category
- Apply with a short cover letter; the submitted resume is snapshotted with the application
- Track every application through a status timeline
- Save roles for later and withdraw an application when needed

### For employers

- Create a company profile
- Post a role as a draft, publish it when ready, and close it when filled
- See applicants only for your own roles
- Review cover letters and download submitted resumes
- Move applicants through a clear status workflow and keep private notes

### Admin

Django admin is available for managing users, companies, jobs, applications, and application events.

## Screens

| Job search | Job detail |
|---|---|
| ![Job search](docs/screenshots/jobs.png) | ![Job detail](docs/screenshots/job-detail.png) |

| Job seeker dashboard | Employer dashboard |
|---|---|
| ![Seeker dashboard](docs/screenshots/seeker-dashboard.png) | ![Employer dashboard](docs/screenshots/employer-dashboard.png) |

## Stack

- **Django 5.2 LTS** with Django templates
- **Bootstrap 5** for layout and components
- **SQLite** for local development
- **Pillow** for company logos
- Plain CSS for the small custom design layer

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
set -a; source .env; set +a
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open <http://127.0.0.1:8000>.

For a production-style run, set `DJANGO_DEBUG=False`, a strong `DJANGO_SECRET_KEY`, the real `DJANGO_ALLOWED_HOSTS`, and `DJANGO_CSRF_TRUSTED_ORIGINS`. The settings enable secure cookies, HTTPS redirect, and HSTS when `DEBUG=False`.

## Demo accounts

The seed command creates fictional companies, jobs, and applications.

| Role | Email | Password |
|---|---|---|
| Job seeker | `seeker1@jobsply.local` | `demo12345` |
| Employer | `employer1@jobsply.local` | `demo12345` |

These accounts are for local demonstration only. The seed data is fictional. To create an admin account, run `python manage.py createsuperuser`.

## How it works

Applications move through a defined workflow:

```text
Submitted → Under review → Shortlisted → Interview → Offer → Hired
                         ↘ Rejected
                         ↘ Withdrawn
```

Every change creates an application event, so the seeker sees a timeline and the employer keeps a record of what changed.

## Architecture

```text
config/          settings and root URLs
accounts/        custom user, seeker profile, auth
companies/       company profiles
jobs/            jobs, search, employer job management
applications/    applications, events, saved jobs, dashboards
pages/           home page and seed command
templates/       shared templates and partials
static/          custom CSS
docs/            architecture notes and screenshots
```

Key models: `User`, `SeekerProfile`, `Company`, `Job`, `Application`, `ApplicationEvent`, `SavedJob`. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the data model and permission rules.

## Tests

```bash
python manage.py test
```

The suite contains **47 tests** covering registration and role access, public job visibility, search and filtering, employer job permissions, the application flow, resume snapshots, status transitions, protected resume downloads, saved jobs, CSRF rejection, and cross-account access.

## Security notes

- Custom user model with seeker and employer roles; roles are assigned server-side.
- Querysets are scoped to the current user; other users' objects return 404.
- Resumes are validated by extension, size, and magic bytes.
- Resumes are stored outside `MEDIA_ROOT` and served only through a protected download view.
- CSRF protection is enabled on every POST form.
- Templates rely on Django autoescaping; user content is not marked safe.
- Secrets and debug settings come from environment variables; `.env` is ignored.

## Project

**Team Nexus** — Bipin Rijal and Sarthak Rasaily.

JobsPly started as a BIT404 group project. This repository is the maintained portfolio version of that work.

## License

MIT — see [LICENSE](LICENSE).

## Development notes

See [docs/DEVELOPMENT_NOTES.md](docs/DEVELOPMENT_NOTES.md).
