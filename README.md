# fastapi-task-api

A production-ready task management REST API built with FastAPI, PostgreSQL, and Redis.

## Features

- JWT authentication (register / login)
- Projects and tasks with priority and status
- Task assignment to team members
- Redis caching for task list queries
- Sliding window rate limiting
- Docker Compose for local dev

## Stack

- **FastAPI** — async web framework
- **SQLAlchemy 2** — async ORM with PostgreSQL
- **Alembic** — database migrations
- **Redis** — caching and rate limiting
- **Pydantic v2** — data validation
- **passlib/bcrypt** — password hashing
- **python-jose** — JWT tokens

## Quick Start

```bash
cp .env.example .env
docker compose up -d
```

API docs: http://localhost:8000/docs
