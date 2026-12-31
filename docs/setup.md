# Setup

## Docker (Windows and Linux)
Needs Docker Desktop (Windows, WSL 2 backend) or Docker Engine with Compose v2.

```bash
cp .env.example .env          # PowerShell: Copy-Item .env.example .env
docker compose up --build
```
Set `SECRET_KEY` (32+ characters), `POSTGRES_PASSWORD` (letters and digits) and `SEED_ADMIN_PASSWORD` (12+) first. App: http://localhost:5173. Mail: http://localhost:8025.

```bash
docker compose logs -f backend
docker compose down            # add -v to delete all data
```

## Local development
Needs Python 3.12, Node 22, PostgreSQL 16 and Redis 7 (on Windows run Redis through Docker or WSL). Create a PostgreSQL user and database named `hrms`.

Add to `.env`, and point `SMTP_HOST` at a reachable server (`localhost` with Mailpit):
```
DATABASE_URL=postgresql+asyncpg://hrms:PASSWORD@localhost/hrms
REDIS_URL=redis://localhost:6379/0
UPLOAD_DIR=./uploads
```
The backend reads environment variables, not the file, so load it in each terminal.

```bash
# Linux
set -a; source .env; set +a
# Windows PowerShell
Get-Content .env | Where-Object {$_ -match '^\w+='} | ForEach-Object { $k,$v = $_ -split '=',2; Set-Item "env:$k" $v }
```
```bash
cd backend
python -m venv .venv          # activate: source .venv/bin/activate or .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
celery -A app.core.celery.celery_app worker -l info     # Windows: add --pool=solo
celery -A app.core.celery.celery_app beat -l info
```
```bash
cd frontend
npm install
npm run dev
```

## Production
1. In `.env` set `FRONTEND_URL=https://your.domain`, real SMTP values and `SMTP_TLS=true`.
2. `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`
3. Put a TLS reverse proxy on the same host in front of `127.0.0.1:8080`, forwarding WebSocket upgrades, `Host` and `X-Forwarded-For`. Cookies are Secure, so plain HTTP sign-in will not work.
4. Back up PostgreSQL (`docker compose exec postgres pg_dump -U hrms hrms > backup.sql`) and the `uploads` volume.
5. After the first start, change the admin password and clear `SEED_ADMIN_PASSWORD` in `.env`. Keep `SEED_ADMIN_EMAIL`.

## Troubleshooting
- "Origin not allowed": open the app at exactly `FRONTEND_URL`.
- No emails: check `docker compose logs celery_worker` and the SMTP values.
- Upload permission errors: the `uploads` volume must be writable by the container user.
- After changing `POSTGRES_PASSWORD`, the existing database keeps the old one.
