# Development notes

## Design decisions

- **Custom user model from the first migration.** Roles live on the user, so seeker and employer accounts share one authentication path without a later migration.
- **Application events instead of status-only tracking.** `Application.status` is the current state; `ApplicationEvent` is the history. The seeker timeline and the employer record read from the same source.
- **Resume snapshot on apply.** The profile holds the current resume; each application keeps a copy of the file that was actually submitted.
- **Private resume storage.** Resumes live outside `MEDIA_ROOT` and are served through a permission-checked attachment view.
- **Server-rendered Django templates.** No separate API or JavaScript framework; the project stays small and easy to review.
- **SQLite for local development.** The schema is portable; a production deployment can switch to PostgreSQL.

## Trade-offs

- No email delivery, CV parsing, real-time chat, or background workers.
- Search uses `icontains`; a larger dataset would use PostgreSQL full-text search.
- The seed command is for local demos and refuses to run with `DEBUG=False` unless `--force` is passed.

## Implementation note

JobsPly was built with Django 5.2. Drafting, code review, and documentation were assisted by AI tools; the authors reviewed and tested the final code.
