# HRMS

## Run
1. `cp .env.example .env`, then set `SECRET_KEY` (32+ chars), `POSTGRES_PASSWORD` (letters and digits) and `SEED_ADMIN_PASSWORD` (12+ chars).
2. `docker compose up --build`
3. App: http://localhost:5173. API docs: http://localhost:8000/docs, dev mail: http://localhost:8025

## Progress
- [x] Phase 1: structure and RBAC seed
- [x] Phase 2: FastAPI, PostgreSQL, Alembic, Redis, Celery worker, Compose
- [x] Phase 3: cookie auth, CSRF, rotation, lockout, rate limits, password reset, user admin, audit log
- [ ] Phase 4: employees, departments, designations, attendance, leave (done); documents, CSV import/export (pending)
- [ ] Phase 5: projects, tasks, teams, groups, analytics (done); attachments, project comments (pending)
- [x] Phase 6: messaging, notifications, Celery Beat (message attachments pending)
- [x] Phase 7: performance reviews, goals, HR and performance analytics, CSV reports
- [ ] Phase 8: shell, sign-in, themes, overview, employee directory, attendance, leave, projects, tasks, Kanban, messaging, notifications, administration, performance, analytics, documents, announcements, calendar, role dashboards, CSV import/export, teams, settings, Nginx (done); other screens (pending)
- [ ] Phases 9-10: tests, production Compose, full docs
