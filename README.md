# Smart Road Safety Médenine

Decision-support platform for road safety in the Médenine governorate (Tunisia),
aligned with the iRAP methodology. The platform covers the infrastructure pillar
of the Safe System only (CR-10).

This repository is the **foundation**: repo scaffold, PostGIS schema, seeded
demo data, API health endpoint and React shell.

## Stack

- Backend: Python 3.12, FastAPI, SQLAlchemy 2, GeoAlchemy2, PostgreSQL 16 + PostGIS
- Frontend: React 18 + TypeScript (Vite), React Router
- Tests: pytest (+ coverage), against a separate PostGIS database
- Infra: Docker Compose (db, api, web), GitHub Actions

## Quick start (Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

- API: http://localhost:8000/health — Swagger: http://localhost:8000/docs
- Web: http://localhost:5173
- Database: `localhost:5433` (user `postgres`, password `postgres`, db `road_safety`)

Fill the database (idempotent, safe to run twice):

```bash
docker compose exec api python -m app.seed.run
```

## Local development

Backend (from `backend/`):

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use source .venv/bin/activate on Linux/macOS
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The default `DATABASE_URL` points at `localhost:5433` (the Compose database).
Start only the database with `docker compose up db`.

Tests (from `backend/`):

```bash
pytest
```

`TEST_DATABASE_URL` defaults to
`postgresql+psycopg://postgres:postgres@localhost:5433/road_safety_test`.
The test database is created by `database/init/02-test-db.sh` on the first
container start.

## Layout

```
backend/app/{api,core,models,schemas,services,seed}
backend/tests/                     one test file per feature
frontend/src/{api,components,pages}
database/init/                     PostGIS + test database bootstrap
docs/decisions.md                  decision log (D1...)
docs/conformity.md                 CR-01..CR-14 proof table
docs/spec/                         data model and roles reference
```

## Authentication and DEMO accounts

The API uses JWT Bearer tokens (HS256) and bcrypt password hashes. `JWT_SECRET`
and the three DEMO passwords have no default in the code: they are read from
`.env` (see `.env.example`). Generate a real secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

The seed creates three **DEMO** accounts. Their passwords are the
`DEMO_*_PASSWORD` values of your `.env`:

| Email | Role |
|---|---|
| `admin@demo.tn` | admin |
| `responsable@demo.tn` | responsable |
| `citoyen@demo.tn` | citoyen |

Login: `POST /auth/login` with `{"email": ..., "password": ...}`. Swagger
(`/docs`) has an Authorize button for the returned token. Roles: `admin`
manages users, `responsable` will validate reports and recommendations,
`citoyen` will create reports. `POST /auth/register` always creates a `citoyen`.

Allowed browser origins come from `CORS_ORIGINS` (never a wildcard).

## Data and conformity notes

- All generated data is labelled **DEMO** in `source_donnee` (CR-09). Transcribed
  report values are labelled `iRAP / ONSR 2022`.
- Star Ratings are imported rows only. The platform never computes a star
  rating (CR-02).
- The internal 0–100 indicator is an "indicateur d'aide à la décision", never a
  Star Rating nor an accident probability (CR-03).
- Economic parameters are versioned in the `parametre` table (CR-07).
