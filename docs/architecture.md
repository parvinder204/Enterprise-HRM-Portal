# Architecture

## System
```mermaid
flowchart LR
  B[Browser] --> N[Nginx: SPA and /api proxy]
  N --> A[FastAPI]
  A --> P[(PostgreSQL)]
  A --> R[(Redis)]
  A --> F[(Upload volume)]
  R --> W[Celery worker and Beat]
  W --> P
  W --> S[SMTP]
```

## Layers
- Backend: routers in `api/v1/endpoints`, business rules in `services`, `models`, `schemas`, cross-cutting code in `core` and `middleware`. Simple queries live in routers.
- Frontend: lazy route `pages`, shared `components`, `hooks` for URL state and mutations, `context` for auth, theme, toasts and the socket.

## Authentication and access
```mermaid
sequenceDiagram
  Browser->>API: POST /auth/login
  API->>DB: verify Argon2 hash, create refresh session
  API-->>Browser: access, refresh and CSRF cookies
  Browser->>API: request with cookie and CSRF header
  API->>DB: session active, user roles and permissions
  API-->>Browser: record-scoped result
```
Permissions gate the endpoint; services and queries then limit records by ownership, reporting line, project or conversation membership. Refresh tokens rotate, and reuse revokes the session.

## Messaging and notifications
A message is saved over REST with a unique `client_id`, then published to each member's Redis channel, which their WebSocket forwards. Offline members get a stored notification. Pub/Sub does not replay, so clients refetch after reconnecting.

## Background work
The worker sends email with exponential backoff. Beat publishes due announcements each minute, sends task reminders daily and purges expired tokens. Deduplication keys prevent repeated notifications.

## Deployment
One Nginx origin serves the frontend and proxies the API, so cookies stay same-site. See `setup.md`.

## Assumptions
- Accounts are invite-only.
- Weekends are non-working days; one shift per day in the configured timezone.
- Role permissions are seeded once and not editable at runtime.
