# API guide — frontend handoff

Everything a frontend developer needs to build the map, the citizen forms, the
tracking table and the dashboard against the backend.

## 1. Base URL and schema

| Item | Value |
|---|---|
| Local API | `http://localhost:8000` |
| Swagger UI | `http://localhost:8000/docs` |
| OpenAPI JSON | `http://localhost:8000/openapi.json` (committed copy: `docs/openapi.json`) |
| Postman | `docs/postman_collection.json` |
| Generated TypeScript types | `frontend/src/api/generated.ts` |
| Typed client | `frontend/src/api/generated-client.ts` |

The OpenAPI schema is the contract. A backend change that forgets a response
model makes `backend/tests/test_openapi_contract.py` fail.

## 2. Authentication and roles

1. `POST /auth/login` with `{ "email", "password" }` returns `access_token`.
2. Send `Authorization: Bearer <token>` on every other request.
3. Roles: `admin`, `responsable`, `citoyen`.

| Feature | admin | responsable | citoyen |
|---|---|---|---|
| Map, segments, layers, methodology | ✔ | ✔ | ✔ |
| Create a report / see own reports | ✔ | ✔ | ✔ |
| Validate/reject a report | – | ✔ | – |
| Detailed score (number + link) | ✔ | ✔ | class/colour only |
| Validate a recommendation | – | ✔ | – |
| Create/edit/close an intervention | – | ✔ | – |
| Full dashboard | ✔ | ✔ | – |
| Manage users / reset a password | ✔ | – | – |
| Import data / edit parameters | ✔ | – | – |

Demo accounts (after the seed): `admin@demo.tn`, `responsable@demo.tn`,
`citoyen@demo.tn`; passwords come from `.env`.

## 3. Typed client

`src/api/generated-client.ts` wraps `openapi-fetch` with the generated `paths`
and injects the Bearer token from `localStorage` (`srs_token`); a 401 clears the
session.

```ts
import { api } from "./api/generated-client";

const { data, error } = await api.GET("/segments", {
  params: { query: { layer: "score_risque", route: "RN1" } },
});
if (data) {
  // data.type === "FeatureCollection", data.features[...]
}
```

```ts
const { data } = await api.POST("/interventions", {
  body: { recommandation_id: 12, priorite: "haute" },
});
```

For `POST /reports`, build a `FormData` (`categorie`, `description`,
`latitude`, `longitude`, `consentement`, optional `photo`) and pass it as
`body`; the endpoint is `multipart/form-data`.

## 4. Conventions

- **Pagination**: `{ items, total, limit, offset }` for list endpoints; query
  `limit` (max 100, 2000 for `/segments`) and `offset`.
- **Dates**: ISO `YYYY-MM-DD` (dates) and ISO datetime with timezone.
- **Errors**: `{ "detail": "message en français" }`; `401/403/404/409/413/422/429`
  are used consistently (see Swagger).
- **Nulls**: response models always expose the key; a missing number is `null`
  (for example `score.valeur` for a citizen). Check `null`, not key absence.
- **Statuses**: report `en_attente|valide|rejete|en_cours|resolu`; intervention
  `a_planifier|planifiee|en_cours|terminee`; recommendation
  `proposee|validee|rejetee`.
- **Layers** (`/segments?layer=…` and `/layers`):
  `etoiles_occupant`, `densite_risque`, `risque_collectif`, `vitesse_v85`,
  `score_risque`, `signalements`, `interventions`. A segment with no value is
  `classe: "non_calcule"` and `color: null`.
- **CSV**: `GET /segments/export.csv` and `GET /interventions/export.csv` return
  `text/csv` with injection-safe cells.
- **Photos**: `GET /reports/{id}/photo` returns the binary image; use `fetch`
  with the Bearer token and read the `Blob`.

## 5. The main flows

**Map**
- `GET /layers` → titles, descriptions, 5-colour legends, usage messages, source.
- `GET /segments?layer=…&route=…&classe=…&bbox=minx,miny,maxx,maxy` → GeoJSON.
- `GET /segments/{id}` → sheet (centroid, imported stars, attributes, sources,
  score class/colour; `score.valeur` and `score.lien` only for admin/responsable).
- `GET /meta/methodology` → CR-10 banner, CR-12 note, CR-03 mention.

**Citizen report**
- `GET /reports/categories`, `GET /reports/notice`.
- `POST /reports` (multipart) → attached segment, route, distance, duplicate id.
- `GET /reports/mine`, `GET /reports/{id}`.
- `PATCH /reports/{id}/status` (responsable), `GET /alerts` (admin/responsable).

**Risk and recommendations**
- `POST /risk/recompute` (admin/responsable), `GET /risk/segments`,
  `GET /risk/segments/{id}` (full factor breakdown).
- `POST /recommendations/generate` (responsable), `GET /recommendations`,
  `PATCH /recommendations/{id}` (responsable).

**Interventions and dashboard**
- `POST /interventions`, `GET /interventions`, `PATCH /interventions/{id}`,
  `GET /interventions/{id}/history`, `GET /interventions/{id}/avant-apres`.
- `GET /dashboard/kpis` → indicators, stars share, charts, mention, sources.

**Imports (admin)**
- `POST /import/segments` (CSV/GeoJSON + source metadata).
- `POST /import/segment-attributes` (CSV/GeoJSON + source metadata).

## 6. Regenerate the handoff artifacts

After a backend API change, from the repository root:

```bash
# 1. OpenAPI schema (bash)
docker compose exec -T api python scripts/export_openapi.py > docs/openapi.json

# PowerShell
docker compose exec -T api python scripts/export_openapi.py | Set-Content -Encoding utf8 docs/openapi.json

# 2. TypeScript types
cd frontend
npm run generate:api
npm run typecheck

# 3. Postman collection
cd ..
npx --yes openapi-to-postmanv2 -s docs/openapi.json -o docs/postman_collection.json -p
python backend/scripts/finalize_postman.py
```

The Postman collection stores `baseUrl` and `token` as collection variables. Run
`POST /auth/login` first: its test script saves the token.

## 7. Demo data

```bash
docker compose exec -T api python -m app.seed.run
docker compose exec -T api python -m app.seed.demo_activity
```

`demo_activity` is idempotent and creates about 15 reports, 8 validated
recommendations and 8 interventions covering the four statuses. It is separate
from the base seed, so pytest stays clean.

## 8. iRAP notes for the UI

- Star Ratings are **imported** (VIDA) and read-only; never label a computed
  value as a star rating (CR-02).
- The 0–100 score is an **“indicateur d'aide à la décision”**, never an accident
  probability; display `mention` from `/risk/segments/{id}` or
  `/meta/methodology` (CR-03).
- Use the five official colours and legends from `/layers` (CR-04), and keep the
  density and collective-risk layers distinct (CR-06).
- Show the infrastructure-pillar banner (CR-10) and the under-reporting note
  (CR-12) from `/meta/methodology`.
- A citizen report never edits iRAP attributes or stars; validation only creates
  an alert and feeds the score (CR-14).
