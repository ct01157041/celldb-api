# cellDB API

RESTful API for the **Embryo AI Analysis System** — a production-ready backend built with FastAPI, PostgreSQL, and Redis, fully containerized with Docker Compose.

This project extends the original [cellDB database design](../cellDB) by exposing the schema as a typed REST API with caching.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API Framework | FastAPI + Uvicorn |
| Database | PostgreSQL 16 (async via SQLAlchemy 2.0 + asyncpg) |
| Cache | Redis 7 (TTL-based read cache, write-through invalidation) |
| Containerization | Docker + Docker Compose |
| Runtime | Python 3.11, Linux |

---

## Architecture

```
Client
  │
  ▼
FastAPI (port 8000)
  ├── GET  /embryos      ──► Redis cache (TTL 300s) ──► PostgreSQL
  ├── POST /embryos      ──► PostgreSQL ──► invalidate cache
  ├── GET  /tasks/{id}  ──► Redis cache ──► PostgreSQL
  └── PATCH /tasks/{id} ──► PostgreSQL ──► invalidate cache
```

**Caching strategy:** Read endpoints check Redis first; on cache miss, query PostgreSQL and populate cache. Write operations invalidate affected cache keys via pattern delete (`embryo:*`, `task:*`).

**Business constraint:** One embryo → one analysis task, enforced at both the application layer (409 Conflict) and database layer (UNIQUE constraint on `embryo_id`).

---

## Quick Start

```bash
# 1. Clone and enter the directory
git clone https://github.com/ct01157041/celldb-api
cd celldb-api

# 2. Copy and configure environment
cp .env.example .env

# 3. Start all services (API + PostgreSQL + Redis)
docker compose up --build

# 4. API is now running at http://localhost:8000
# 5. Interactive docs at http://localhost:8000/docs
```

---

## API Endpoints

### Embryos

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/embryos` | List all embryos (cached) |
| `GET` | `/embryos/{id}` | Get embryo by ID (cached) |
| `POST` | `/embryos` | Create new embryo |
| `DELETE` | `/embryos/{id}` | Delete embryo |

### Analysis Tasks

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/tasks` | List all tasks (cached) |
| `GET` | `/tasks/{id}` | Get task by ID (cached) |
| `POST` | `/tasks` | Create task for embryo (enforces 1-to-1 constraint) |
| `PATCH` | `/tasks/{id}` | Update task status / score / result |

### Example: Create an embryo and submit for analysis

```bash
# Create embryo
curl -X POST http://localhost:8000/embryos \
  -H "Content-Type: application/json" \
  -d '{"code": "EMB-001", "donor_id": "DONOR-42", "notes": "Day 3 blastocyst"}'

# Submit analysis task
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"embryo_id": 1}'

# Update task result
curl -X PATCH http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "done", "score": 0.92, "result_json": "{\"grade\": \"AA\"}"}'
```

---

## Project Structure

```
celldb-api/
├── app/
│   ├── main.py          # FastAPI app + lifespan (DB init)
│   ├── config.py        # Settings via pydantic-settings
│   ├── database.py      # Async SQLAlchemy engine + session
│   ├── models.py        # ORM models (Embryo, AnalysisTask)
│   ├── schemas.py       # Pydantic request/response schemas
│   ├── cache.py         # Redis get/set/delete helpers
│   └── routers/
│       ├── embryos.py   # Embryo CRUD endpoints
│       └── tasks.py     # Analysis task endpoints
├── Dockerfile           # Multi-stage build (builder + runtime)
├── docker-compose.yml   # API + PostgreSQL + Redis
├── requirements.txt
└── .env.example
```

---

## Development (without Docker)

```bash
python -m venv venv && source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt

# Point .env to a local PostgreSQL + Redis instance
uvicorn app.main:app --reload
```

---

Developed on Ubuntu 22.04 · Python 3.11
