# Team handoff — what exists and how to use it

This file is the onboarding entry point for the team. It explains what is done,
how to run it, how to build the frontend against the API, and how to contribute
to the backend without breaking the iRAP rules.

## 1. Status at a glance

- **Backend: complete** for the cahier's Essential + Important scope
  (Modules 1–5, CR-01…CR-14, UT/CA/SC/AR/TB requirements).
- **Tests:** 393 passed, 3 artifact checks skipped in the backend-only container,
  **95 % coverage**. Full suite ~2 minutes.
- **Diagnostics:** 0 errors, 0 warnings (Pyright + Ruff).
- **Frontend:** the shell only. The map, report form, interventions table and
  dashboard pages are the remaining work.
- **No ML/AI/LLM:** the score and the recommendations are deterministic rules,
  as required by the cahier and CR-03.

## 2. What is implemented

| Module | What works |
|---|---|
| 1 – Users | JWT login, 3 roles, admin user management, profile update, admin reset, audit journal |
| 2 – Map/data | `/routes`, `/segments` GeoJSON, `/segments/{id}`, `/segments/export.csv`, 7 layers, legends, methodology |
| 3 – Reports | 7 categories, photo + GPS, nearest segment, duplicates, daily limit, workflow, alerts |
| 4 – Risk | 6-factor explainable score, 5 classes, 12 rules, costs, reference BCR, human validation |
| 5 – Interventions/dashboard | tracking table, strict lifecycle, history, before/after, CSV, KPIs, charts, stars share |

All imported data is source-labelled (CR-09); demo data is labelled **DEMO**.

## 3. Repository tour

```
backend/app/api/        thin routers (validation + require_role only)
backend/app/services/   pure logic and DB orchestration
backend/app/models/     SQLAlchemy 2 + GeoAlchemy2 models
backend/app/schemas/    Pydantic request/response schemas
backend/app/seed/       base seed + demo_activity
backend/tests/          one test file per feature
frontend/src/           React shell + generated API client
docs/api.md             API guide for the frontend
docs/openapi.json       committed OpenAPI schema
docs/postman_collection.json
docs/decisions.md       why each design choice was made (D1…D28)
docs/conformity.md      proof per CR rule
docs/risk-model.md      score formula, factors, parameters, rules
docs/testing.md         test fixtures and helpers
docs/spec/              data model, roles, statuses
```

## 4. Run the stack from zero

```bash
cp .env.example .env          # set JWT_SECRET + the three DEMO passwords
docker compose up --build
docker compose exec -T api python -m app.seed.run
docker compose exec -T api python -m app.seed.demo_activity   # dashboard demo
```

- API / Swagger: http://localhost:8000/docs
- Web: http://localhost:5173
- DB: `localhost:5433`

DEMO accounts (passwords from `.env`): `admin@demo.tn`,
`responsable@demo.tn`, `citoyen@demo.tn`.

Run the tests from the API container:

```bash
docker compose exec -T \
  -e TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@db:5432/road_safety_test \
  api pytest
```

## 5. Frontend quick start

```bash
cd frontend
npm install
npm run dev
```

The typed client is ready:

```ts
import { api } from "./api/generated-client";
import { setToken } from "./api/client";

// login
const { data } = await api.POST("/auth/login", {
  body: { email, password },
});
if (data) setToken(data.access_token);

// map
const layers = await api.GET("/layers");
const segments = await api.GET("/segments", {
  params: { query: { layer: "score_risque", route: "RN1" } },
});

// texts
const methodology = await api.GET("/meta/methodology");
```

- `docs/api.md` lists every flow, convention, status and layer.
- Postman: import `docs/postman_collection.json`; run `POST /auth/login` first
  (it saves the `token` collection variable).
- Regenerate types after an API change: `npm run generate:api`.
- Roles: citizen = map + own reports; responsable = validation + interventions +
  dashboard; admin = users + imports + parameters.

UI reminders: keep the CR-10 banner, show the CR-03 mention, never label the
score as a Star Rating, use `/layers` colours/legends (CR-02/03/04/06/10/12).

## 6. Backend contribution workflow

1. Read `AGENTS.md`, `docs/decisions.md` and `docs/conformity.md` first.
2. Create a branch: `feature/<name>` or `chore/<name>`.
3. Add pure logic in `services/`, a thin router in `api/`, schemas if needed.
4. Every route declares its role with `require_role(...)`.
5. Add `backend/tests/test_<feature>.py` (one file per feature).
6. Update `docs/decisions.md` (append) and `docs/conformity.md` (proof).
7. Run `pytest`, `ruff check .`, and regenerate the API artifacts if the
   contract changed.
8. Open a PR; one review is required before merging.

The non-negotiable iRAP rules are in `AGENTS.md`. In particular: never compute
stars, never let a report write iRAP attributes, keep the score labelled
“indicateur d'aide à la décision”, and keep economic parameters versioned.

## 7. Branch / PR merge order

The backend was built as a stack of feature branches. Merge in this order:

```
main
 └─ feature/risk-engine
     └─ feature/segments-api
         └─ feature/reports
             └─ feature/interventions-dashboard
                 └─ feature/remaining-gaps
                     └─ feature/api-contract
                         └─ chore/diagnostics
                             └─ docs/team-handoff
```

Each PR should be based on the previous branch, then retargeted to `main` once
the previous one is merged.

## 8. Quality gates

- `pytest` green, coverage ≥ 90 % (currently 95 %).
- `ruff check .` clean; project diagnostics 0 errors / 0 warnings.
- `cd frontend && npm run build` passes.
- `docs/conformity.md` updated for any CR touched.
- `docs/decisions.md` appended for any design choice.
- No secret committed; configuration via `.env`.

## 9. What remains

1. **Frontend pages**: map (Leaflet/MapLibre), segment sheet, report form,
   login/register/profile, interventions table, Recharts dashboard.
2. **Final deliverables**: user manual, recette/test report. Postman, Swagger,
   README and the conformity table are already there.
3. **Optional**: Alembic migrations, structured logging, PDF export.

## 10. First-day checklist

**Frontend developer**
- [ ] `docker compose up --build`, seed, demo activity.
- [ ] Log in as `citoyen@demo.tn`, then as `responsable@demo.tn`.
- [ ] Read `docs/api.md` and `docs/handoff.md`.
- [ ] Call `/layers`, `/segments`, `/meta/methodology` from the typed client.
- [ ] Import the Postman collection and explore the main flows.
- [ ] Start with the map + segment sheet, then the report form.

**Backend developer**
- [ ] Read `AGENTS.md`, `docs/decisions.md`, `docs/conformity.md`.
- [ ] Run the full suite and `ruff check .`.
- [ ] Pick a remaining task, create a `feature/<name>` branch.
- [ ] Add the feature + its test file + docs, then open a PR.

**Data / DB**
- [ ] Read `docs/spec/data-model.md` and the seed modules.
- [ ] Check the DEMO labels and the `source_donnee` rows (CR-09).
- [ ] Use `docs/conformity.md` for the recette proofs.
