# Smart Road Safety Médenine

**A geospatial road-safety decision-support platform for the Médenine governorate, Tunisia.**

Smart Road Safety Médenine is a web-based platform designed to support road infrastructure safety analysis and intervention planning. It focuses on the infrastructure pillar of the Safe System approach, aligned with the iRAP methodology (CR-10).

The project combines geospatial data management, explainable risk assessment, citizen reporting, intervention tracking, and analytical tools in a single platform.

**Project status:** Backend implemented. Frontend under active development.

## Key Features

- **Geospatial management:** Manage road routes and segments using PostgreSQL and PostGIS, with GeoJSON support and spatial filtering.
- **Explainable risk assessment:** Rule-based scoring system producing an internal 0–100 decision-support indicator, with factor-level explanations.
- **Risk visualization:** Dedicated map layers for road attributes, risk indicators, reports, and interventions.
- **Citizen reporting:** Submit road-safety reports, attach photos, detect potential duplicates, and associate reports with nearby road segments.
- **Intervention management:** Track interventions through their lifecycle, including history and before/after information.
- **Analytics:** Dashboard KPIs, filtered data, and CSV exports.
- **Authentication and authorization:** JWT authentication, bcrypt password hashing, and role-based access control.
- **Data imports:** Import road segments and segment attributes from CSV and GeoJSON files, with validation and source metadata.

## Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python 3.12, FastAPI |
| Database | PostgreSQL 16, PostGIS |
| ORM and geospatial integration | SQLAlchemy 2, GeoAlchemy2 |
| Authentication | JWT, bcrypt |
| Frontend | React, TypeScript, Vite, React Router |
| Testing | pytest, coverage |
| Infrastructure | Docker Compose |
| CI | GitHub Actions |

## Architecture

The backend follows a layered structure that separates API endpoints, business logic, data models, and database access.

```mermaid
                    flowchart TB
    subgraph USERS["Users"]
        A["Admin"]
        R["Responsable"]
        C["Citoyen"]
    end

    subgraph FRONTEND["Frontend — React + TypeScript"]
        UI["Web Interface"]
        MAP["Road Safety Map"]
        DASH["Dashboard"]
        REPORT_UI["Citizen Reports"]
        INTER_UI["Intervention Management"]
    end

    subgraph API["Backend — FastAPI"]
        AUTH["Authentication & Users"]
        SEG["Routes & Segments API"]
        RISK["Risk Assessment API"]
        REP["Reports API"]
        INT["Interventions API"]
        IMP["Data Import API"]
        KPI["Dashboard & Analytics API"]
    end

    subgraph SERVICES["Business Logic"]
        RBAC["JWT Authentication & RBAC"]
        GEO["Geospatial Services"]
        SCORE["Explainable Risk Scoring"]
        VALID["Report Validation & Duplicate Detection"]
        WORK["Intervention Lifecycle"]
        ANALYTICS["KPI & Export Services"]
    end

    subgraph DATA["Data Layer"]
        ORM["SQLAlchemy + GeoAlchemy2"]
        DB[("PostgreSQL 16 + PostGIS")]
    end

    A --> UI
    R --> UI
    C --> UI

    UI --> MAP
    UI --> DASH
    UI --> REPORT_UI
    UI --> INTER_UI

    UI --> AUTH
    UI --> SEG
    UI --> RISK
    UI --> REP
    UI --> INT
    UI --> IMP
    UI --> KPI

    AUTH --> RBAC
    SEG --> GEO
    RISK --> SCORE
    REP --> VALID
    INT --> WORK
    KPI --> ANALYTICS

    RBAC --> ORM
    GEO --> ORM
    SCORE --> ORM
    VALID --> ORM
    WORK --> ORM
    ANALYTICS --> ORM

    ORM --> DB

    classDef frontend fill:#dbeafe,stroke:#2563eb,color:#1e3a8a
    classDef backend fill:#d1fae5,stroke:#059669,color:#065f46
    classDef data fill:#ede9fe,stroke:#7c3aed,color:#4c1d95

    class UI,MAP,DASH,REPORT_UI,INTER_UI frontend
    class AUTH,SEG,RISK,REP,INT,IMP,KPI,RBAC,GEO,SCORE,VALID,WORK,ANALYTICS backend
    class ORM,DB data
```

The backend also provides OpenAPI documentation and generated TypeScript API contracts to support frontend integration.

## Risk Assessment Methodology

The platform includes an explainable, rule-based risk-scoring engine that produces an internal indicator ranging from 0 to 100.

The system:
- Evaluates road-segment attributes using configurable, normalized factors.
- Handles missing data.
- Provides factor-level explanations.
- Supports risk classification and visualization.
- Tracks the version of the scoring formula.

**Important methodological distinction:** This indicator is an internal decision-support tool. It is not an accident probability and does not calculate or replace an official iRAP Star Rating. Imported Star Ratings remain separate data.

## User Roles

| Role | Main responsibilities |
|---|---|
| Admin | User management, data imports, administrative operations |
| Responsable | Report validation, risk assessment and intervention management |
| Citoyen | Account access and road-safety report submission |

## Repository Structure

```text
backend/
  app/
    api/
    core/
    models/
    schemas/
    services/
    seed/
  tests/

frontend/
  src/
    api/
    components/
    pages/

database/
  init/

docs/
  api.md
  decisions.md
  conformity.md
  openapi.json
  postman_collection.json
  spec/
```

## Getting Started

### Prerequisites

- Docker Desktop with Docker Compose
- Git

### 1. Clone the repository

```bash
git clone https://github.com/Yusuf-BR/smart-road-safety-medenine.git
cd smart-road-safety-medenine
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Update the development placeholders in `.env`, especially:

- `JWT_SECRET`
- `DEMO_ADMIN_PASSWORD`
- `DEMO_RESPONSABLE_PASSWORD`
- `DEMO_CITOYEN_PASSWORD`

Generate a secure JWT secret with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

See `.env.example` for the complete configuration.

### 3. Start the application

```bash
docker compose up --build
```

Available services:

| Service | Address |
|---|---|
| API | http://localhost:8000 |
| Swagger documentation | http://localhost:8000/docs |
| Frontend | http://localhost:5173 |

### 4. Initialize demo data

```bash
docker compose exec -T api python -m app.seed.run
```

The base seed is idempotent and can be executed more than once.

### 5. Run backend tests

Start the database:

```bash
docker compose up -d db
```

From the `backend` directory, create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies and run tests:

```bash
pip install -r requirements.txt
pytest
```

The test database must be configured separately from the application database. See the project testing documentation for details.

## API Documentation

The backend exposes REST endpoints documented through Swagger UI.

Main API areas include:

- Authentication and user management
- Routes and road segments
- Geospatial layers and CSV exports
- Risk assessment and recomputation
- Citizen reports
- Interventions and intervention history
- Dashboard KPIs
- Data imports
- Methodology metadata

Additional integration resources:

- `docs/openapi.json` — OpenAPI specification
- `frontend/src/api/generated.ts` — Generated TypeScript types
- `frontend/src/api/generated-client.ts` — Typed API client
- `docs/postman_collection.json` — Postman collection
- `docs/api.md` — API integration guide

## Testing and Quality

The project includes automated backend tests using pytest and a separate PostGIS test database.

GitHub Actions provides continuous integration for the repository.

## Documentation

Additional technical documentation is available in the `docs/` directory:

- `docs/decisions.md` — Architecture and implementation decisions.
- `docs/conformity.md` — Requirements and conformity tracking.
- `docs/api.md` — API usage and integration guide.
- `docs/spec/` — Data model and role specifications.

## Current Development Status

The backend implements the core platform functionality, including authentication, geospatial data management, risk assessment, reporting, interventions, and analytics.

The React frontend is under active development and is being integrated with the backend through generated API contracts.

## Methodological Notes

- The platform covers the infrastructure pillar of the Safe System approach (CR-10).
- Imported Star Ratings are not recalculated by the platform (CR-02).
- The internal 0–100 score is a decision-support indicator, not an official Star Rating or accident probability (CR-03).
- Generated demonstration data is labelled as DEMO (CR-09).
- Under-reporting limitations are documented in the methodology metadata (CR-12).
