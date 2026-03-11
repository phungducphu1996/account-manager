# Etsy Shop Manager MVP

Production-ready MVP for multi-user Etsy account management with role-based access.

## Stack

- Backend: FastAPI + SQLAlchemy + Alembic + JWT auth
- Database: Supabase Postgres (hosted)
- Frontend: Vue 3 + Vite + TypeScript + Pinia + Vue Router + Vuetify + Axios
- Security: Role checks in API + Supabase RLS SQL policies

## Auth Architecture Choice

This implementation uses **custom JWT auth** with credentials stored in `public.users` (`password_hash`) and admin-managed users (no self-registration).

Why:
- Matches your required `users` table directly
- Keeps user lifecycle (admin creates/deactivates users) simple for a small team
- Works with backend-first control and still supports Supabase RLS policies for direct Supabase access patterns

## Project Structure

- `backend/` FastAPI app, SQLAlchemy models, Alembic migrations, Supabase SQL scripts
- `frontend/` Vue 3 app (dashboard + CRUD pages)

## Backend Setup

1. Create env file:

```bash
cd backend
cp .env.example .env
```

2. Set required variables in `backend/.env`:

- `DATABASE_URL`
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `JWT_SECRET`

3. Install dependencies:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

4. Run Alembic migration:

```bash
cd backend
alembic upgrade head
```

5. Seed default status options and optional admin:

```bash
cd backend
export ADMIN_USERNAME=admin
export ADMIN_PASSWORD=Etsy123@
python -m scripts.seed
```

6. Start API:

```bash
cd backend
uvicorn app.main:app --reload --port 9000
```

API base URL: `http://localhost:9000/api/v1`

## Supabase SQL (Schema + RLS + Seed)

Apply in this order (Supabase SQL editor or migration runner):

1. `backend/supabase/sql/001_schema.sql`
2. `backend/supabase/sql/002_rls_policies.sql`
3. `backend/supabase/sql/003_seed.sql`

### RLS Policies Included

- Admin (`app_role=admin`) can select/insert/update/delete everything
- User can:
  - select only own assigned accounts (`assigned_user_id = auth.uid()`)
  - update only allowed account fields (`status_id`, `note`, `two_fa`, `city_login`) via policy + trigger guard
  - cannot delete accounts
- Users table:
  - admin all
  - non-admin select own row only

## Frontend Setup

1. Create env file:

```bash
cd frontend
cp .env.example .env
```

2. Set API URL in `frontend/.env`:

- `VITE_API_BASE_URL=http://localhost:9000/api/v1`

3. Install dependencies and run:

```bash
cd frontend
npm install
npm run dev
```

Frontend URL: `http://localhost:5173`

## Implemented Backend Endpoints

### Auth
- `POST /auth/login`
- `GET /me`

### Accounts
- `GET /accounts`
- `GET /accounts/{id}`
- `POST /accounts` (admin)
- `PATCH /accounts/{id}`
- `DELETE /accounts/{id}` (admin)
- `POST /accounts/{id}/assign-user` (admin)
- `POST /accounts/{id}/assign-proxy` (admin)
- `POST /accounts/bulk-status`
- `POST /accounts/bulk-assign` (admin)

### Proxies (admin)
- `GET/POST/PATCH/DELETE /proxies`

### Users (admin)
- `GET/POST/PATCH/DELETE /users`

### Status Options
- `GET /status-options`
- `POST/PATCH/DELETE /status-options` (admin)

### Reports
- `GET /reports/summary`

## Implemented Frontend Features

- Login page
- Role-based dashboard sidebar
- Accounts page:
  - List/Card toggle
  - Server-side filters + pagination
  - Quick status update
  - Bulk status + bulk assign
  - Quick create modal (single + bulk paste)
- Account detail page:
  - Copy mail/pass/proxy string
  - Editable status/note/2FA/city
  - Admin assignment controls
- Admin pages: Users, Proxies, Status Options (CRUD)
- Reports page with summary cards and breakdown tables
- 401 handling: auto logout and redirect to login

## Notes for Production

- Rotate `JWT_SECRET` and secure env secrets in deployment platform
- Run API behind HTTPS and trusted reverse proxy
- Add audit logging for sensitive actions (status changes, credential updates)
- Add rate limiting for `/auth/login`
- Encrypt sensitive fields (`pass`, proxy credentials) at rest (e.g., pgcrypto or app-level envelope encryption)

## Deploy to VPS (Docker Compose)

This repository now includes production containers:

- `/backend/Dockerfile`
- `/frontend/Dockerfile`
- `/frontend/nginx/default.conf` (serves frontend + proxies `/api/*` to backend)
- `/docker-compose.prod.yml`

### 1. Clone on VPS

```bash
git clone https://github.com/phungducphu1996/account-manager.git
cd account-manager
```

### 2. Prepare environment

```bash
cp backend/.env.example backend/.env
```

Update `backend/.env` with real values:

- `DATABASE_URL` (Supabase Postgres)
- `JWT_SECRET`
- `SUPABASE_URL`
- `SUPABASE_KEY`
- `CORS_ORIGINS` (your domain, e.g. `https://your-domain.com`)
- `APP_ENV=prod`
- `DEBUG=false`

### 3. Build and run

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

### 4. Seed admin user (first time only)

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD='Etsy123@' \
docker compose -f docker-compose.prod.yml run --rm backend python -m scripts.seed
```

### 5. Verify

```bash
docker compose -f docker-compose.prod.yml ps
curl http://YOUR_VPS_IP/healthz
```

### 6. Update deployment after new code push

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build
```

### Optional HTTPS (recommended)

Use Cloudflare proxy or place Nginx/Caddy in front of port `80` and terminate TLS there.

## Architecture Proposal (Next Phase)

### 1) Zalo Integration
- Add `integrations/zalo/` service with webhook endpoint + outbound message queue
- Use event table (`domain_events`) for account lifecycle events
- Worker consumes events and pushes alerts/assignments to Zalo Official Account API
- Retry + dead-letter queue for failed deliveries

### 2) Proxy Auto-Rotation
- Add `proxy_health` and `proxy_usage_logs` tables
- Rotation strategy service selects best proxy by score (success rate, latency, recent usage)
- Attach proxy assignment policy per account type/city
- Scheduled task updates proxy scores and quarantines failing proxies

### 3) Account Health Auto-Check
- Add `account_health_checks` table and worker scheduler
- Periodic checks (login validity, 2FA readiness, risk flags) via pluggable checkers
- Persist outcomes + trend metrics; auto-transition status to `risk/dead` based on rules
- Emit alerts to dashboard + optional Zalo notifications
