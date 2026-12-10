# AGENTS.md — Smart Road Safety Médenine

Academic project (exam). Web decision-support platform for road safety in the Médenine governorate,
strictly consistent with the iRAP methodology. Read this file fully before every task.

## Stack
- Backend: Python 3.12, FastAPI, SQLAlchemy 2 + GeoAlchemy2, PostgreSQL 16 + PostGIS, pytest, httpx
- Frontend: React (Vite, TypeScript), Leaflet, Recharts, generated API client from OpenAPI
- Infra: Docker Compose (db, api, web), GitHub Actions (pytest on push)
- Geometries: WGS84 (EPSG:4326). UI language: French (labels), code and comments: English.

## Repo layout
```
backend/app/{api,core,models,schemas,services,seed}   # api = thin routers, services = logic
backend/tests/                                         # one test file per feature
frontend/src/{api,components,pages}
database/  docs/  docker-compose.yml  README.md  AGENTS.md
docs/decisions.md   # decision log (D1, D2...) — append, never rewrite
docs/conformity.md  # CR-01..CR-14 table with proof per rule
```

## Working rules (non-negotiable)
1. **No feature without a test file.** Every feature ships with `backend/tests/test_<feature>.py`. Run the full suite before finishing; report the output.
2. **Pure logic lives in `services/`** as pure functions (score, rules, BCR, speed). Routers only validate, call services, return.
3. **Every API route declares its minimum role** via a single dependency `require_role(...)`. No unprotected route except register/login.
4. Small commits, one branch per feature (`feature/<name>`), message `type(scope): summary`.
5. Never commit secrets. Config via environment variables, `.env.example` provided.
6. All demo/generated data carries `source_donnee` rows labelled **DEMO**. Real values transcribed from the report are labelled `iRAP / ONSR 2022`.
7. Add or update a section in `docs/decisions.md` whenever a design choice is made.
8. Finish every task with: files changed, tests run + result, CR rules touched, open questions.

## iRAP conformity rules (the code must never contradict these)
| ID | Rule |
|---|---|
| CR-01 | Reference segmentation = 100 m, stable id, PK start/end. If not possible, `segmente_100m = false` ("non segmenté à 100 m"). |
| CR-02 | Stars come ONLY from import (VIDA). **Never compute or recompute stars.** |
| CR-03 | The internal 0–100 score is never called "Star Rating" nor a probability of accident. Label: "indicateur d'aide à la décision". |
| CR-04 | 5 risk classes and colors: green, yellow, orange, red, black. Legend explains each. |
| CR-05 | Retained speed = max(speed limit, V85). Unit-tested. |
| CR-06 | Risk density (infrastructure) and collective risk (law/awareness) are two separate layers, two legends. |
| CR-07 | Economic parameters are versioned; any change writes a history row. Values: 20 years, 12 %, VoL 696 500 DT, VoSI 174 125 DT, 6 serious injuries per death, BCR threshold > 2. |
| CR-08 | Countermeasure catalogue keeps iRAP IDs (1, 8, 11…), unit, service life, TTC price. |
| CR-09 | Every imported dataset has source, date, version. Demo data clearly labelled. |
| CR-10 | UI banner: the platform covers the infrastructure pillar of the Safe System only. |
| CR-11 | No recommendation reaches "Validée" without human validation by a `responsable`. |
| CR-12 | UI note on under-reporting of accidents and the complementary role of the proactive approach. |
| CR-13 | Use the glossary vocabulary consistently (Star Rating, Risk Mapping, F&SI, V85, BCR, PK, contre-mesure…). |
| CR-14 | A citizen report NEVER updates iRAP attributes or stars. Validated, it only creates an alert on the segment. |

## Roles
`admin`, `responsable`, `citoyen`. Rights matrix, statuses, API entry points and recommendation rules are in `docs/spec/data-model.md`. Citizens see only their own reports.

## Score (module 4) — initial weights, stored as versioned parameters
Retained speed 25 · lateral obstacles / 5 m safe zone 20 · inverted occupant stars 20 · fatal & serious accident density 15 · intersections & pedestrian exposure 10 · validated citizen reports 10.
Missing factor ⇒ redistribute weights, flag `donnees_incompletes`. Classes: 0–20 green, 21–40 yellow, 41–60 orange, 61–80 red, 81–100 black.

## Definition of done
Code reviewed, tests green, docs updated, CR rules touched checked, demonstrable end to end.

## Must-not-do list
- Do not compute stars. Do not call the score "stars" or a prediction.
- Do not write to iRAP attribute tables from report endpoints.
- Do not hard-code economic parameters outside the `parametre` table / seed.
- Do not add features outside the current task.
