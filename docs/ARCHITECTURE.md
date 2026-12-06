# Architecture

## Apps

| App | Responsibility |
|---|---|
| `accounts` | Custom user model, seeker profiles, registration, login, resume upload; `/me/profile/` and `/me/resume/` URLs |
| `companies` | Company profiles and public company pages |
| `jobs` | Job model, public search, employer job CRUD and publishing |
| `applications` | Applications, status events, saved jobs, dashboards, resume downloads |
| `pages` | Home page and the `seed_demo` management command |

## Data model

| Model | Purpose |
|---|---|
| `User` | Email login, role (`seeker` / `employer`), staff flag for admin |
| `SeekerProfile` | Headline, location, bio, phone, private resume |
| `Company` | Company profile owned by an employer |
| `Job` | Role, description, requirements, location, type, salary, status, dates |
| `Application` | Job + applicant, resume snapshot, cover letter, status, employer notes |
| `ApplicationEvent` | Immutable timeline entry for each status change |
| `SavedJob` | A seeker's saved roles, unique per user/job |

## Status workflow

```text
SUBMITTED → UNDER_REVIEW → SHORTLISTED → INTERVIEW → OFFER → HIRED
          ↘ REJECTED
          ↘ WITHDRAWN
```

`HIRED`, `REJECTED`, and `WITHDRAWN` are terminal. Transitions are validated in `Application.transition()` and every change writes an `ApplicationEvent`.

## Permissions

- Employers only see applications for jobs owned by their company.
- Seekers only see their own applications and resume.
- Objects outside the allowed queryset return **404**, not 403, to avoid ID enumeration.
- Only the owning employer can change an application status.
- Only the applicant can withdraw.
- Admin access is controlled by `is_staff` / `is_superuser`.

## Resume privacy

Resumes are stored in `private_media/`, outside `MEDIA_ROOT`. They are never served through `MEDIA_URL`.

- Upload accepts PDF or DOCX, up to 5 MB.
- The form checks extension, size, and magic bytes.
- The storage filename is generated; the original name is kept only for display.
- Downloads go through a login-protected view that checks the applicant, employer, or staff role.
- The response is `Content-Disposition: attachment` with `X-Content-Type-Options: nosniff`.
- A copy of the resume is saved with each application, so later profile edits do not change what the employer received.

## Search

The public job list uses `icontains` filters plus pagination:

- keyword across title, company, and description
- location
- employment type
- remote type
- category

This is appropriate for the demo dataset. A production search upgrade would use PostgreSQL `SearchVector` or a dedicated search service.

## Deliberate non-goals

No REST API, real-time chat, email delivery, CV parsing, payments, social login, or background workers. The project is a focused portfolio application, not a recruitment platform.
