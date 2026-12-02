# Planner — Project Management Platform

A full-stack, Jira/Trello-style project management application. Teams create
projects, invite members, and manage tasks with statuses, priorities, assignees
and due dates. Access is enforced by a **centralized Policy-Based Access Control
(PBAC)** engine rather than scattered role checks.

## Contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Authorization model (PBAC)](#authorization-model-pbac)
- [Data model](#data-model)
- [Quick start with Docker](#quick-start-with-docker)
- [Local development](#local-development)
- [Environment variables](#environment-variables)
- [Database migrations](#database-migrations)
- [Demo data](#demo-data)
- [API reference](#api-reference)
- [Testing](#testing)
- [Project structure](#project-structure)
- [Assumptions and trade-offs](#assumptions-and-trade-offs)

## Features

- **Authentication** — register, log in, fetch the current user, and log out.
  Passwords are hashed with bcrypt; JWTs carry a unique `jti` so logout can
  revoke a specific token.
- **Projects** — create, list, view, update and delete. Owners manage membership;
  only members can see a project.
- **Membership** — add a registered user by email, list members, and remove
  members. The owner is always a member and cannot be removed.
- **Tasks** — full CRUD with title, description, priority, status, assignee and
  due date. Task creators or assignees can edit; the project owner can delete
  only tasks that are still `todo`.
- **Search, filters and pagination** — search task titles/descriptions, filter by
  status, priority and assignee, and page through results.
- **Dashboard** — aggregated project/task statistics plus recent activity.
- **React SPA** — responsive UI with loading, empty and error states, optimistic
  feedback via toasts, and protected routes.
- **API docs** — interactive Swagger UI at `/docs` and ReDoc at `/redoc`.
- **Postman collection** — import `postman/Planner.postman_collection.json`.

## Tech stack

| Layer      | Technology |
| ---------- | ---------- |
| Backend    | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| Auth       | JWT (python-jose), bcrypt |
| Database   | MySQL 8 in Docker, SQLite for tests |
| Frontend   | React 19, TypeScript, Vite, React Router |
| Packaging  | Docker, Docker Compose, nginx |
| Tests      | pytest + FastAPI TestClient on in-memory SQLite |

## Architecture

The backend is layered so that HTTP concerns, business rules, persistence and
authorization stay separate:

```
app/
  api/            FastAPI routers and request dependencies
    deps.py       JWT extraction + resource loaders (require_project, require_task)
    v1/           auth, projects, tasks, dashboard endpoints
  services/       Business logic and cross-aggregate validation
  repositories/   SQLAlchemy queries (no business rules)
  models/         ORM models (source of truth for the schema)
  schemas/        Pydantic request/response models
  authz/          Policy-Based Access Control (see below)
  core/           Security, exceptions, handlers, logging
```

Request flow:

```
HTTP -> router -> dependency (authn + resource load) -> authorize(policy)
     -> service -> repository -> database
```

The routers never contain permission `if` statements. They declare the action
they need, and the dependency + policy engine decide whether the request may
proceed.

## Authorization model (PBAC)

Authorization is centralized in `app/authz`:

- `actions.py` — the catalogue of actions (e.g. `project_update`, `task_delete`).
- `context.py` — immutable "access facts" describing the actor and resource
  (`ProjectAccess`, `TaskAccess`).
- `policies.py` — one pure function per action, mapping facts to a decision.
- `engine.py` — a single `authorize(user, action, resource, payload)` entry point
  that raises `ForbiddenError` when a policy denies the request.

Because policies are pure functions over facts, they are unit-tested directly
without HTTP or a database.

### Rules

| Action | Allowed when |
| ------ | ------------ |
| View project | Actor is a member |
| Update / delete project | Actor is the owner |
| Add / remove member | Actor is the owner (owner cannot be removed) |
| List / view tasks | Actor is a project member |
| Create task | Actor is a project member; assignee must be a member |
| Update task | Actor is the creator **or** the assignee |
| Delete task | Actor is the project owner **and** task status is `todo` |
| Complete task | Actor may update the task **and** it has title, description, priority, assignee and due date |

Completing a task evaluates the policy against the merged payload and the
existing task, so a partial PATCH cannot bypass the required-field checks. A
task moved out of `completed` has its `completed_at` cleared.

## Data model

```
users            id, username, email, hashed_password, created_at
projects         id, name, description, owner_id, created_at, updated_at
project_members  id, project_id, user_id, joined_at   (unique project+user)
tasks            id, project_id, title, description, status, priority,
                 assignee_id, created_by, due_date, completed_at,
                 created_at, updated_at
revoked_tokens   id, jti, expires_at, revoked_at
```

- Project owners are also inserted into `project_members` so membership checks
  are uniform.
- Deleting a project cascades to its members and tasks.
- Statuses: `todo`, `in_progress`, `completed`. Priorities: `low`,
  `medium`, `high`.

## Quick start with Docker

Requires Docker Desktop with Compose v2.

```bash
cp .env.example .env          # optional: adjust secrets and passwords
docker compose up --build
```

Services:

| Service  | URL |
| -------- | --- |
| Frontend | http://localhost:3000 |
| API      | http://localhost:8000 |
| Swagger  | http://localhost:8000/docs |
| MySQL    | localhost:3307 |

The backend container runs `alembic upgrade head` before starting uvicorn, so
the schema is created automatically. The frontend container serves the built SPA
through nginx and proxies `/api` to the backend.

To load demo data after the stack is up:

```bash
docker compose exec backend python -m scripts.seed
```

## Local development

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate        # macOS/Linux
pip install -r requirements-dev.txt

cp .env.example .env              # set DATABASE_URL to MySQL or SQLite
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

For a zero-setup local database, use SQLite:

```
DATABASE_URL=sqlite:///./pm_platform.db
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server runs on http://localhost:5173 and proxies `/api` to
`http://localhost:8000`. Point it elsewhere with `VITE_API_URL`.

## Environment variables

### Backend (`backend/.env`)

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `DATABASE_URL` | `sqlite:///./pm_platform.db` | SQLAlchemy connection string |
| `SECRET_KEY` | `change-me-in-production` | JWT signing key |
| `ALGORITHM` | `HS256` | JWT algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | Token lifetime |
| `CORS_ORIGINS` | `["http://localhost:5173","http://localhost:3000"]` | Allowed origins (JSON array) |
| `LOG_LEVEL` | `INFO` | Logging level |
| `ENVIRONMENT` | `development` | Environment name |

### Compose (`.env` at the repository root)

| Variable | Default |
| -------- | ------- |
| `MYSQL_ROOT_PASSWORD` | `rootpassword` |
| `MYSQL_DATABASE` | `pm_platform` |
| `MYSQL_USER` | `pm_user` |
| `MYSQL_PASSWORD` | `pm_password` |
| `SECRET_KEY` | `dev-secret-change-me` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` |

### Frontend (`frontend/.env`)

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `VITE_API_URL` | `/api/v1` | API base URL used by the SPA |

## Database migrations

Alembic lives in `backend/alembic` and reads `DATABASE_URL` from settings.

```bash
cd backend
alembic upgrade head                          # apply migrations
alembic revision --autogenerate -m "change"   # create a new migration
alembic downgrade -1                          # roll back one revision
```

The initial revision creates all five tables and their indexes.

## Demo data

```bash
cd backend
python -m scripts.seed
```

| Email | Password |
| ----- | -------- |
| `alice@example.com` | `Password123!` |
| `bob@example.com` | `Password123!` |
| `carol@example.com` | `Password123!` |

The seed is idempotent and creates three projects with members and tasks.

## API reference

Base path: `/api/v1`. All endpoints except register/login require
`Authorization: Bearer <token>`.

### Authentication

| Method | Path | Description |
| ------ | ---- | ----------- |
| POST | `/auth/register` | Create an account and return a token |
| POST | `/auth/login` | Exchange credentials for a token |
| GET | `/auth/me` | Current user |
| POST | `/auth/logout` | Revoke the current token |

### Projects

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/projects` | Projects the user belongs to |
| POST | `/projects` | Create a project (creator becomes owner) |
| GET | `/projects/{id}` | Project with members |
| PATCH | `/projects/{id}` | Update name/description (owner) |
| DELETE | `/projects/{id}` | Delete project (owner) |
| GET | `/projects/{id}/members` | List members |
| POST | `/projects/{id}/members` | Add a member by email (owner) |
| DELETE | `/projects/{id}/members/{user_id}` | Remove a member (owner) |

### Tasks

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/projects/{id}/tasks` | List/search/filter tasks (paginated) |
| POST | `/projects/{id}/tasks` | Create a task |
| GET | `/tasks/{id}` | Task detail |
| PATCH | `/tasks/{id}` | Update a task |
| DELETE | `/tasks/{id}` | Delete a `todo` task (owner) |

Task query parameters: `page`, `page_size` (1–100), `search`, `status`,
`priority`, `assignee_id`, `sort_by`, `order`.

### Dashboard and health

| Method | Path | Description |
| ------ | ---- | ----------- |
| GET | `/dashboard/stats` | Aggregated statistics for the user |
| GET | `/health` | Liveness probe (unversioned) |

### Response shapes

Lists use an envelope:

```json
{ "items": [], "meta": { "page": 1, "page_size": 20, "total": 0, "total_pages": 0 } }
```

Errors use a consistent envelope:

```json
{ "error": { "code": "forbidden", "message": "…", "details": null } }
```

Validation errors return HTTP 422 with `details` describing each field.

## Testing

The suite runs against in-memory SQLite and covers authentication, token
revocation, project visibility, membership, task PBAC rules, search/filter/
pagination, and dashboard aggregation.

```bash
cd backend
pytest -q
```

Current status: **31 passing**.

## Project structure

```
.
├── backend/
│   ├── alembic/            migrations
│   ├── app/
│   │   ├── api/            routers + dependencies
│   │   ├── authz/          PBAC actions, facts, policies, engine
│   │   ├── core/           security, exceptions, logging
│   │   ├── models/         SQLAlchemy models
│   │   ├── repositories/   data access
│   │   ├── schemas/        Pydantic models
│   │   └── services/       business logic
│   ├── scripts/seed.py
│   ├── tests/
│   ├── Dockerfile
│   └── requirements*.txt
├── frontend/
│   ├── src/
│   │   ├── api/            typed API client
│   │   ├── components/     shared UI
│   │   ├── context/        auth + toast providers
│   │   ├── pages/          route screens
│   │   └── utils/
│   ├── Dockerfile
│   └── nginx.conf
├── postman/                API collection
├── docker-compose.yml
└── README.md
```

## Assumptions and trade-offs

- **Active project** — a project counts as active when it has at least one task
  that is not completed.
- **Owner membership** — the owner is stored as a member so all visibility checks
  use one path.
- **Task deletion** — restricted to the project owner and to `todo` tasks, which
  prevents removing work that is in flight or already delivered.
- **Logout** — stateless JWTs are paired with a revocation table keyed by `jti`.
  Expired revocations can be pruned in a scheduled job; this build leaves them in
  place for auditability.
- **No email delivery** — members are added by the email of an existing account;
  there is no invitation flow.
- **Single role dimension** — PBAC is expressed over ownership, membership and
  task relationships. There is intentionally no role table or role hierarchy.
- **Frontend state** — server data is fetched per screen with small hooks rather
  than a global cache, keeping the dependency surface minimal for this scope.

## Deployment

See [DEPLOY.md](DEPLOY.md) for a production runbook (VPS + Docker Compose + Caddy HTTPS).
