# PROMPT 05 — Segments API, import, layers and legends (paste into Freebuff)

Read AGENTS.md and docs/spec/data-model.md first. Branch: `feature/segments-api` (from an up-to-date `main`). Prerequisites: Prompt 03 (housekeeping) and Prompt 04 (risk engine) merged.
Requirements: CA-02 to CA-10, CR-01, CR-02, CR-04, CR-05, CR-06, CR-09, CR-10, CR-12.
Goal: after this task a frontend developer can build the whole map UI using only the API and generated types. All legends, colors, messages and source labels come from the API.

## Part 1 — Reuse what exists

`services/speed.py` (`retained_speed`) and `services/classification.py` (5 classes, colors, labels) were created in Prompt 04: reuse them, do not duplicate. Create only `services/legend.py`, which builds the legend object for each layer (see Part 3). All legend texts in French, centralised there.

## Part 2 — Read API (minimum role: `citoyen`)

| Endpoint | Behaviour |
|---|---|
| `GET /routes` | The 6 axes with itinerary count, total length, segment count, and the data source (name, date, version). |
| `GET /segments` | Returns a **GeoJSON FeatureCollection**. Filters: `route` (code), `layer`, `classe` (1..5), `bbox` (minx,miny,maxx,maxy), `limit` (max 2000), `offset`. Each feature has geometry plus properties: `id`, `route_code`, `pk_debut`, `pk_fin`, `longueur_m`, `vitesse_limite`, `v85`, `vitesse_retenue`, `segmente_100m`, `value`, `classe`, `classe_label`, `color`, `source`. |
| `GET /segments/{id}` | Segment sheet: everything above plus centroid coordinates, stars (latest value per road user for the `avant` and, when present, `apres` period, with source and coding date), the safety attributes from `segment_attribut`, and the data sources. Include the score **class and color only** (no factor detail, no number) for citizens; admin and responsable also receive the score number and a link to `/risk/segments/{id}`. Include a field `donnees_demo: true/false` derived from the source label so the UI can show a "DEMO" tag (CR-09). |

Layers accepted by `layer` (CR-06, CA-09):
- `etoiles_occupant`: value = imported Star Rating for vehicle occupants (latest `avant`). Class colors for stars are shown with their own legend (5 stars … 1 star), clearly marked as **imported from VIDA, never recomputed** (CR-02). Assumption to log as a decision: black = 1★, red = 2★, orange = 3★, yellow = 4★, green = 5★ (to confirm against the report legend).
- `densite_risque`: value = `densite_accidents_fsi_km_an`, classified with thresholds from versioned parameters.
- `risque_collectif`: value = `risque_collectif`, classified with its own thresholds.
- `vitesse_v85`: value = retained speed, classified with speed thresholds.
- `score_risque`: value = latest stored score from `risque` (Prompt 04), classified with the 5 score classes. Segments without a computed score get no class and are listed as `non_calcule`. Visible to any authenticated user only as class and color; the factor detail stays restricted to admin and responsable.
Add the classification thresholds as versioned parameters in the seed (labelled DEMO, "à valider avec l'encadrant"), through the existing `parametre` mechanism so CR-07 history applies.

Performance: one query with `ST_AsGeoJSON`, no N+1. The full 641-segment collection must answer in under 1 second locally. Add a lenient timing test (for example under 2 s) so regressions are noticed.

## Part 3 — Layers, legends and notes (minimum role: `citoyen`)

- `GET /layers`: list of layers with `id`, `nom`, `description`, `source` (name, date, version, `demo` flag), `legend` (5 items with color and meaning), and `message_usage`.
  - `densite_risque` message: infrastructure interventions are the relevant response here.
  - `risque_collectif` message: law enforcement and awareness are the relevant response here.
  - The two messages and legends must be different (CR-06).
- `GET /meta/methodology`: returns the French texts for (a) the infrastructure-pillar banner of the Safe System (CR-10), (b) the note on accident under-reporting and the complementary role of the proactive approach (CR-12), (c) the mention "indicateur d'aide à la décision, non une probabilité d'accident" (CR-03). The existing banner text in the frontend layout should be unchanged.

## Part 4 — Import (`POST /import/segments`, role `admin`)

- Accepts a CSV or GeoJSON upload plus required form fields: `source_nom`, `source_date`, `source_version`. Missing source metadata is a 422 (CR-09).
- CSV columns: `id`, `route_code`, `pk_debut`, `pk_fin`, `vitesse_limite`, `v85` (optional), and either `wkt` or `lat_debut,lon_debut,lat_fin,lon_fin`. GeoJSON: LineString features with the same properties.
- Row validation: geometry is a valid LineString in WGS84 inside a Médenine bounding box, `pk_fin > pk_debut`, speeds positive. Invalid rows are rejected individually with the row number and reason; valid rows are inserted. The response returns `inserted`, `updated`, `rejected`, `errors[]`, `valid_ratio`, and the `source_id`.
- Upsert on the stable id (idempotent).
- `segmente_100m` is set automatically: true when the length is between 98 and 102 m, otherwise false (CR-01).
- Creates a `source_donnee` row and a `historique` row. File size limit 5 MB.
- The import never touches stars or `segment_attribut` (CR-02, CR-14).

## Required tests (one file per feature)

- `test_speed_retained.py`: limit 90 and V85 75 gives 90; limit 50 and V85 70 gives 70; one value missing; both missing; equal values (CR-05).
- `test_classification.py`: boundaries of every class, below the first and above the last threshold, exactly 5 classes with the expected colors (CR-04).
- `test_routes_api.py`: returns the 6 axes, counts are consistent with the database, auth required (no token gives 401).
- `test_segments_api.py`: valid GeoJSON; each filter (route, classe, bbox, limit/offset); properties present; `vitesse_retenue` equals max(limit, V85); timing test.
- `test_segment_detail.py`: stars per road user and period, attributes present, citizens get no score number or factors while admin and responsable do, 404 for an unknown id, `donnees_demo` true on demo data.
- `test_layers_legend.py`: each layer has 5 legend items; density and collective-risk layers have different messages and legends (CR-06); `score_risque` returns classes from stored scores.
- `test_methodology_notes.py`: the three texts exist and contain the key sentences (CR-10, CR-12, CR-03).
- `test_import_segments.py`: CSV and GeoJSON success; missing source metadata is 422 (CR-09); invalid rows rejected with row numbers; upsert is idempotent; non-admin gets 403; history row created; stars and attributes unchanged after import (CR-02, CR-14); `segmente_100m` computed correctly.
- `test_stars_never_computed.py`: a scan test that fails if any service code defines a function computing star ratings (search the `app/` sources for forbidden names such as `compute_star` or `calculate_star`). Comment explains CR-02.

## Acceptance criteria

- Swagger shows all new endpoints with the lock icon; `test_route_protection.py` still passes without modification.
- A citoyen token can call `/segments`, `/layers`, `/segments/{id}` and gets 403 on `/import/segments`.
- Full suite green; coverage stays at or above 90 %.
- `docs/decisions.md` has the next free decision numbers (star colors assumption: black = 1★, red = 2★, orange = 3★, yellow = 4★, green = 5★, to confirm against the report legend); `docs/conformity.md` updated for CR-01, 02, 04, 05, 06, 09, 10, 12.

## Must not do

No new risk computation (it exists from Prompt 04). No star computation, ever. No map or page UI. No changes to auth behavior. Do not hard-code legend colors or texts outside `services/legend.py` and `services/classification.py`.

End with: files changed, test output with duration, CR rules touched, open questions.
