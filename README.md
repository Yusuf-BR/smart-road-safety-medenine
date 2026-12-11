# Smart Road Safety Médenine

Decision-support platform for road safety in the Médenine governorate (Tunisia),
aligned with the iRAP methodology. The platform covers the infrastructure pillar
of the Safe System only (CR-10).

This repository is the **foundation**: repo scaffold, PostGIS schema, seeded
demo data, API health endpoint, JWT authentication and React shell.

## Stack

- Backend: Python 3.12, FastAPI, SQLAlchemy 2, GeoAlchemy2, PostgreSQL 16 + PostGIS
- Frontend: React 18 + TypeScript (Vite), React Router
- Tests: pytest (+ coverage), against a separate PostGIS database
- Infra: Docker Compose (db, api, web), GitHub Actions

## First run from zero

### 1. Create your `.env`

```bash
cp .env.example .env
```

`docker compose` refuses to start if a required value is missing. Every value in
`.env.example` is a development placeholder: change `JWT_SECRET` and the three
DEMO passwords before any real use.

| Variable | Meaning |
|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Database account and name created at the first start of the db container. |
| `DATABASE_URL` | SQLAlchemy URL used by the API. `db:5432` inside Compose, `localhost:5433` for a local uvicorn run. |
| `TEST_DATABASE_URL` | Separate database used by pytest. Never the same as `DATABASE_URL`. |
| `JWT_SECRET` | Secret that signs the access tokens. Required, no default. Generate: `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `JWT_ALGORITHM` | Token signing algorithm, `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime, default 60 minutes. |
| `CORS_ORIGINS` | Comma-separated browser origins. Never a wildcard. |
| `DEMO_ADMIN_PASSWORD`, `DEMO_RESPONSABLE_PASSWORD`, `DEMO_CITOYEN_PASSWORD` | Passwords of the three DEMO accounts created by the seed. Required. |
| `BCRYPT_ROUNDS` | bcrypt work factor, 12 in production. Tests force 4 (D6). |

### 2. Start the stack

```bash
docker compose up --build
```

- API: http://localhost:8000/health — Swagger: http://localhost:8000/docs
- Web: http://localhost:5173
- Database: `localhost:5433` (from `.env`), test database `road_safety_test`
  created by `database/init/02-test-db.sh` on the first start.

### 3. Fill the database

```bash
docker compose exec -T api python -m app.seed.run
```

The seed is idempotent: safe to run twice, the row counts stay the same.

### 4. Run the tests

From a local venv (from `backend/`):

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use source .venv/bin/activate on Linux/macOS
pip install -r requirements.txt
pytest
```

The test database must exist: start it with `docker compose up -d db`.

Inside the API container (the test database is then on host `db`):

```bash
docker compose exec -T \
  -e TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@db:5432/road_safety_test \
  api pytest
```

No `.env` is needed for pytest: `conftest.py` sets fake secrets, a low bcrypt
cost and points `DATABASE_URL` at `TEST_DATABASE_URL`.

### 5. Reset the database

```bash
docker compose down -v          # removes the pgdata volume: all data is lost
docker compose up -d --build
docker compose exec -T api python -m app.seed.run
```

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
`.env` (see `.env.example`).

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
- The DEMO values are team design choices with a documented rationale, frozen by
  the tests; "DEMO" means synthetic and reproducible (CR-09), not provisional.
  No external approval step is required.

## Segments, layers and import API (Prompt 05)

These routes are documented with locks in Swagger (`/docs`). Every read route
accepts any authenticated role; the import is admin only.

| Route | Purpose |
|---|---|
| `GET /routes` | The six axes with itinerary count, length, segment count and source. |
| `GET /segments` | GeoJSON FeatureCollection for one `layer` (`etoiles_occupant`, `densite_risque`, `risque_collectif`, `vitesse_v85`, `score_risque`, `signalements`, `interventions`); filters `route`, `classe` (1–5), `bbox=minx,miny,maxx,maxy`, `limit` (max 2000), `offset`. |
| `GET /segments/export.csv` | The same view as CSV (CA-11), with the same filters and injection-safe cells. |
| `GET /segments/{id}` | Segment sheet: centroid, imported stars per user/period, attributes, sources and score class/colour (the number is reserved to admin and responsable). |
| `GET /layers` | The seven layers with legend (5 colours) and usage message; density, collective-risk, report and intervention layers are distinct (CR-06). |
| `GET /meta/methodology` | CR-10 banner, CR-12 under-reporting note and CR-03 mention. |
| `POST /import/segments` | CSV or GeoJSON upload plus `source_nom`, `source_date`, `source_version`; per-row validation, idempotent upsert, 5 MB limit. |
| `POST /import/segment-attributes` | Admin CSV/GeoJSON import of the `segment_attribut` rows (CA-07), with source metadata; it never touches stars or segment speeds. |

The map UI is intentionally left to the frontend developer: every legend colour,
legend text, usage message and source label comes from these endpoints.

Profile and password: `PATCH /auth/me` updates the current user's name and, with
the current password, their password (UT-06). `POST /users/{id}/reset-password`
is the admin-assisted reset (UT-07, no e-mail service in version 1).

## Interventions, dashboard and demo activity (Prompt 07)

`GET/POST/PATCH /interventions`, the history and before/after endpoints, the CSV
export and `GET /dashboard/kpis` are documented with locks in Swagger. Creating,
editing and closing an intervention require a `responsable`; reading is open to
`admin` and `responsable`.

After the base seed and a recompute, fill a demonstration activity (about 15
reports, validated recommendations and 8 interventions covering the four
statuses) with:

```bash
docker compose exec -T api python -m app.seed.demo_activity
```

It runs through the real services, is idempotent, and is kept out of the base
seed so pytest stays clean.

## Frontend handoff

The backend is consumed through a typed contract:

- `docs/openapi.json` — committed OpenAPI schema;
- `frontend/src/api/generated.ts` — generated TypeScript types
  (`openapi-typescript`);
- `frontend/src/api/generated-client.ts` — typed `openapi-fetch` client with
  Bearer injection and 401 handling;
- `docs/postman_collection.json` — Postman collection; the login request saves
  the `token` collection variable;
- `docs/api.md` — the API guide (flows, conventions, regeneration).

After pulling, install the new frontend dependencies once:

```bash
cd frontend && npm install
```

Regenerate after a backend API change (from the repository root):

```bash
# OpenAPI schema (PowerShell: pipe to `Set-Content -Encoding utf8 docs/openapi.json`)
docker compose exec -T api python scripts/export_openapi.py > docs/openapi.json

# TypeScript types
cd frontend && npm run generate:api && npm run typecheck

# Postman collection
cd .. && npx --yes openapi-to-postmanv2 -s docs/openapi.json -o docs/postman_collection.json -p
python backend/scripts/finalize_postman.py
```

`backend/tests/test_openapi_contract.py` fails if a main endpoint loses its
typed response model, or if the committed OpenAPI / TypeScript / Postman
artifacts are missing.
