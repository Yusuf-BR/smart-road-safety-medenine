# PROMPT 01 — Foundation (paste into Freebuff)

Read AGENTS.md first, then `docs/spec/data-model.md` (entities, roles, statuses, rules, glossary). You do NOT have the original PDF specification: these files are your reference. Branch: `feature/foundation`.

## Context
Smart Road Safety Médenine: iRAP-aligned decision-support platform. This task builds the base everything else depends on: repo scaffold, Docker Compose, PostGIS schema, and a seed script producing realistic data. Teammates with less experience will build on this, so keep it clean, simple and well commented.

## Goal
`docker compose up` gives: PostGIS database, FastAPI API (`/health`, Swagger at `/docs`), React shell. `python -m app.seed.run` fills the database. Tests pass.

## Part A — Scaffold
- Folders per AGENTS.md. `docker-compose.yml` (db, api, web), `.env.example`, README with install steps, `.gitignore`, GitHub Actions workflow running pytest.
- Backend: config via pydantic-settings, SQLAlchemy session, `GET /health`.
- Frontend: Vite + React + TS shell with router, a layout (header with the CR-10 banner: "Cette plateforme couvre le volet infrastructure du Système Sûr"), an empty Home page, and a typed API client folder `src/api/`.
- Test setup: pytest with a separate test database, fixtures for session and API client.

## Part B — Schema (see `docs/spec/data-model.md`) + one extension
Create models for: utilisateur, route, segment, etoiles, accident_agrege, risque, signalement, contre_mesure, recommandation, intervention, parametre, source_donnee, historique.
Extension (log as decision D2): table `segment_attribut` (1–1 with segment) with the columns the rules RG-01..RG-12 need:
`obstacle_lateral_lt5m`(bool), `courbe_vitesse_gt80`(bool), `accotement_non_revetu`(bool), `glissiere_queue_de_carpe`(bool), `carrefour_T_tag_droite`(bool), `traversee_pieton_m`(float), `pieton_sans_trottoir_gt40`(bool), `zone_urbaine_etroite`(bool), `marquage_degrade`(bool), `passage_pieton_non_eclaire`(bool), `route_3_voies_illisible`(bool), `densite_accidents_fsi_km_an`(float), `risque_collectif`(float).
Rules: geometry as GeoAlchemy2 `LineString` SRID 4326 with a GiST index; signalement `point` as `Point` 4326; `source_id` foreign key on every imported table (CR-09); enums stored as strings.
`etoiles` has `periode` ('avant'|'apres') to support before/after, plus usager, nombre_etoiles (1–5), source. Stars are data, never computed (CR-02).

## Part C — Seed (all via `source_donnee` rows)
1. **Routes (8 itineraries of Table 1)**: RL941 Aghir–Houmt Souk, RR117 El May, RR117 côté Zarzis, RN19, RR108, RR118, RN1 Hassi Amor, RN1 Gabès–Médenine. Group under the 6 axes (RN1, RN19, RL941, RR108, RR117, RR118).
2. **Speeds (Table 2)** → `segment.vitesse_v85` per itinerary (V85): 81, 90, 96, 96, 92 (RR108 pt1), 84 (RR108 pt2), 100, 75. Speed limit: 90 rural, 50 urban zones, 70 on the RN1 Médenine–A1 link (reasonable demo values).
3. **Segments**
   - Real 100 m segments for the three coded routes, using real PK ranges: RN1 452+100→476+700 and 482+600→494+800; RN19 0→10+400; RL941 19+700→29+400. That is about 569 segments. Stable id like `RN1-452100`.
   - Geometry: interpolate along approximate polylines of the real roads using anchor towns (Médenine ≈ 33.35N 10.50E, Gabès ≈ 33.88N 10.10E, Tataouine ≈ 32.93N 10.45E, Houmt Souk ≈ 33.875N 10.857E, Zarzis ≈ 33.50N 11.12E; choose sensible intermediate points). Geometry is DEMO-approximate: label it in `source_donnee`.
   - RR108, RR117, RR118: coarser segments (about 1 km), `segmente_100m = false` (CR-01).
4. **Stars (demo, calibrated)**: for RN1 occupants, before works: 1★ 9.46 %, 2★ 57.57 %, 3★ 27.84 %, 4★ 2.70 %, 5★ 2.43 %; after works: 1★ 0.27 %, 3★ 80 %, 4★ 10 %, 5★ 9.73 % (rest 2★). Generate spatially coherent runs (not random noise). Also generate pedestrians, motorcyclists, cyclists with worse distributions. Source label: "DEMO – calibré sur iRAP/ONSR 2022". Stars are imported rows only.
5. **segment_attribut (demo)**: generate to match report aggregates: about 96 % of curves above 80 km/h with lateral obstacles; about 88 % of pedestrian-exposed stretches without sidewalk; 41 fish-tail guardrail ends on RN1; Tejra zone RN1 PK 467+400→468+400 flagged `route_3_voies_illisible`; T-junctions with left turn from the right on RR108. Use a fixed random seed for reproducibility.
6. **accident_agrege (demo)**: per segment/year, plausible F&SI, higher on RN1 and RN19 and RL941.
7. **Catalogue (Annex A)**: load the 33 rows of `backend/app/seed/data/catalogue_annex_a.csv` with exact ids, unit, service life, TTC price (ID 56 has an empty price → null). Do not retype the values: read the CSV.
8. **Parametre (CR-07)**: periode 20, taux 12 %, PIB 9950, VoL 696500, VoSI 174125, ratio 6, seuil BCR 2, plus score weights (25/20/20/15/10/10). Version 1.
9. **Reference plan (Table 5, real values)** in table `plan_reference_irap`:

| # | Countermeasure | Quantity | FSI | PV benefit (DT) | Cost (DT) | BCR |
|---|---|---|---|---|---|---|
| 1 | Hachure centrale | 49.40 km | 149 | 13,615,906 | 195,916 | 69 |
| 2 | Éliminer dangers accotement côté conducteur | 9.50 km | 13 | 1,170,658 | 95,000 | 12 |
| 3 | Éliminer dangers accotement côté passager | 4.20 km | 11 | 935,984 | 42,000 | 22 |
| 4 | Tracé route et signalétique (intersection) | 7 sites | 29 | 2,679,838 | 725,234 | 4 |
| 5 | Trottoir côté passager (adjacent) | 9.00 km | 27 | 2,445,417 | 810,000 | 3 |
| 6 | Améliorer le tracé de la courbe | 3.30 km | 18 | 1,628,460 | 273,517 | 6 |
| 7 | Améliorer le tracé de la route | 38.60 km | 79 | 7,236,916 | 760,451 | 10 |
| 8 | Voie de virage protégée | 6 sites | 7 | 660,210 | 237,955 | 3 |
| 9 | Barrières en bordure côté conducteur | 23.50 km | 116 | 10,622,395 | 2,585,038 | 4 |
| 10 | Barrières en bordure côté passager | 28.90 km | 192 | 17,633,990 | 3,179,000 | 6 |
| 11 | Rond-point | 8 sites | 21 | 1,870,956 | 280,000 | 7 |
| 12 | Bandes rugueuses bas-côté | 37.80 km | 67 | 6,059,837 | 14,991 | 404 |
| 13 | Étanchéité bas-côté conducteur (>1 m) | 22.50 km | 23 | 2,082,948 | 200,813 | 10 |
| 14 | Étanchéité bas-côté passager (>1 m) | 4.20 km | 11 | 980,456 | 378,000 | 3 |
| 15 | Qualité des dispositifs de passage piéton | 5 sites | 14 | 1,327,251 | 2,313 | 574 |

Totals stated by the report: cost 9,780,228 DT; PV benefit 70,951,222 DT; FSI 775; cost per FSI 12,619 DT; programme BCR 7.
**These numbers were transcribed from a page image (printed p.37 of the report). Re-check them against the PDF if available; the cost column must sum exactly to 9,780,228.** The report text says BCR "8" while the table says 7: seed 7 and log the discrepancy as decision D3.

## Required tests
- `test_schema.py`: all tables exist; geometry SRID is 4326; GiST index present.
- `test_seed.py`: seed is idempotent; every imported table row has a `source_id`; demo sources contain "DEMO" (CR-09).
- `test_segmentation.py`: for coded routes, every segment length is 100 m ±2 m and the sequence is contiguous with no gaps (CR-01); coarse routes have `segmente_100m = false`.
- `test_reference_plan.py`: costs sum to 9,780,228; PV benefits sum to 70,951,222; FSI sum within 775 ±3; total PV / total cost rounds to 7.
- `test_catalogue.py`: the database catalogue matches the CSV exactly (33 rows, ids, units, service life, prices); ID 56 price is null (CR-08).
- `test_parameters.py`: expected values present and versioned (CR-07).
- `test_stars_calibration.py`: RN1 occupant distribution before/after is within ±2 points of the targets.

## Acceptance criteria
- `docker compose up` then `/docs` shows Swagger; the frontend loads with the CR-10 banner.
- Seed runs twice with no duplicates; about 600 segments exist.
- `pytest` fully green; coverage printed.
- `docs/decisions.md` contains D1 (5 classes), D2 (segment_attribut), D3 (BCR 7 vs 8).

## Must not do
No stars computation. No auth yet. No UI beyond the shell. No extra features. Do not hard-code parameters outside the seed.

End with: files changed, test output, CR rules touched, open questions.
