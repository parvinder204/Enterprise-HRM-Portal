# Technology stack
| Technology | Use | Why |
|---|---|---|
| FastAPI, Pydantic 2 | API and validation | Async, typed, generates OpenAPI |
| SQLAlchemy 2 (asyncpg), Alembic | Persistence and migrations | Typed async ORM with versioned schema |
| PostgreSQL 16 | Database | Constraints, row locks and indexing |
| Redis 7 | Rate limits, presence, Pub/Sub, broker | One fast store for short-lived data |
| Celery and Beat | Email and scheduled jobs | Retries and backoff outside requests |
| WebSockets | Live messages and notifications | Server push over one connection |
| PyJWT, Argon2 | Tokens and password hashing | Short-lived sessions, memory-hard hashes |
| React 18, TypeScript, Vite | Frontend | Typed components, fast builds |
| React Router, TanStack Query | Navigation and server state | URL-driven lists, caching |
| React Hook Form, Zod | Forms | Small, schema-based validation |
| Tailwind CSS, Lucide, Recharts | Styling, icons, charts | Theme tokens and responsive layout |
| Docker Compose, Nginx | Deployment | Repeatable services, one origin |

Exact versions: `backend/requirements.txt` and `frontend/package.json`.
