# FastAPI Task Management API

A production-style REST API that validates your full backend stack: JWT auth, PostgreSQL, Redis caching, Alembic migrations, Docker, and CI — all in one repo.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)
![CI](https://img.shields.io/github/actions/workflow/status/yourname/fastapi-task-api/ci.yml?label=CI)

---

## Local Setup

```bash
git clone https://github.com/yourname/fastapi-task-api
cd fastapi-task-api
cp .env.example .env
docker compose up --build
```

API: http://localhost:8000  
Swagger docs: http://localhost:8000/docs  
ReDoc: http://localhost:8000/redoc

---

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/auth/register` | No | Register a new user |
| `POST` | `/auth/login` | No | Login — returns JWT. Rate limited: 5 req/min/IP |
| `GET` | `/health` | No | Service health: DB + Redis status |
| `GET` | `/projects` | Yes | List your projects |
| `POST` | `/projects` | Yes | Create a project |
| `GET` | `/projects/{id}` | Yes | Get a project |
| `PATCH` | `/projects/{id}` | Yes | Update a project |
| `DELETE` | `/projects/{id}` | Yes | Delete a project + its tasks |
| `GET` | `/projects/{id}/tasks` | Yes | List tasks (filtered, paginated, cached 60s) |
| `POST` | `/projects/{id}/tasks` | Yes | Create a task |
| `GET` | `/projects/{id}/tasks/{tid}` | Yes | Get a task |
| `PATCH` | `/projects/{id}/tasks/{tid}` | Yes | Update a task |
| `DELETE` | `/projects/{id}/tasks/{tid}` | Yes | Delete a task |

**Task filters** (all optional, combinable): `?status=todo|in_progress|done`, `?priority=low|medium|high`, `?assigned_to={user_id}`, `?due_before={datetime}`

**Pagination**: `?page=1&page_size=20` — response includes `total_count`, `total_pages`, `page`, `page_size`.

---

## Example curl Requests

**Register**
```bash
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "secret123", "full_name": "Alice"}'
```

**Login**
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "alice@example.com", "password": "secret123"}'
# → {"access_token": "eyJ...", "token_type": "bearer"}
```

**Create a project**
```bash
curl -X POST http://localhost:8000/projects \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"name": "Website Redesign", "description": "Q1 initiative"}'
```

**Create a task**
```bash
curl -X POST http://localhost:8000/projects/1/tasks \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Design mockups", "priority": "high", "status": "in_progress", "due_date": "2025-03-01T00:00:00Z"}'
```

**List tasks with filters**
```bash
curl "http://localhost:8000/projects/1/tasks?status=in_progress&priority=high&page=1&page_size=10" \
  -H "Authorization: Bearer <token>"
```

---

## Architecture Notes

### Redis Caching
`GET /projects/{id}/tasks` responses are cached in Redis for **60 seconds** using a key derived from the project ID plus all active filter and pagination parameters. Any write to that project's tasks (create, update, delete) busts all matching cache keys via a wildcard delete (`tasks:project:{id}:*`). This keeps list reads cheap at scale without serving stale data after mutations.

### Rate Limiting
Login attempts are rate-limited to **5 requests per minute per IP** using a Redis sorted-set sliding window. Each request timestamps itself into the set; entries older than 60 seconds are pruned before counting. Blocked requests return HTTP 429 with a `Retry-After` header telling the client exactly how long to wait.

### JWT Auth
Tokens are HS256-signed JWTs containing the user's ID as the subject claim. Expiry defaults to 60 minutes. All non-auth routes require a `Bearer` token; missing or invalid tokens return 401.

### Migrations
All schema changes go through Alembic. Raw `CREATE TABLE` calls in application code are forbidden — the migration history is the single source of truth for schema state.

---

## Known Limitations / What's Next

- **Refresh tokens** — current JWTs expire and require re-login; a refresh token flow would fix UX.
- **Role-based access** — currently any project owner can assign tasks to any user ID (no validation that the assignee exists in the project's team).
- **Soft deletes** — deleting a project hard-deletes all tasks; a `deleted_at` approach would support audit trails.
- **Observability** — no structured logging or metrics (Prometheus/Grafana). Would add `structlog` and a `/metrics` endpoint.
- **Search** — task filtering is exact-match only; full-text search via PostgreSQL `tsvector` would be a natural next step.
- **WebSockets** — real-time task updates for collaborative boards.
