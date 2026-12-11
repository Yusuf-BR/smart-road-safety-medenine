# iRAP conformity — proof per rule

Status at the end of PROMPT-01 (foundation). Rules not touched yet are marked
"later".

| ID | Status | Proof |
|---|---|---|
| CR-01 | done | `segment.pk_debut/pk_fin` (metres) + `segmente_100m`; `backend/app/services/segmentation.py`; `backend/tests/test_segmentation.py` checks 100 m ±2 m, contiguous PK, stable codes and coarse routes marked `segmente_100m = false`. |
| CR-02 | done | `etoiles` rows are imported demo data only. The score reads the `avant` occupant row, never writes it. `backend/tests/test_stars_calibration.py` checks that all rows come from the demo import source; `backend/tests/test_stars_untouched.py` checks that recompute and generation leave the table byte-identical (row count and checksum). |
| CR-03 | done | The score is `app/services/risk_score.py`; every risk payload carries `mention = "indicateur d'aide à la décision, non une probabilité d'accident"` and its version. `backend/tests/test_no_prediction_wording.py` checks that no risk response contains "etoile", "étoile" or "star" and that every detail carries the mention; `backend/tests/test_risk_score.py` checks the redistribution and the 0–100 bounds. |
| CR-04 | done | Five classes and colours in `app/services/classification.py`, bounds read from parameters. `backend/tests/test_classification.py` checks the four boundaries, scores 0 and 100, the five colours and the labels; `backend/tests/test_risk_api.py` checks that the seeded data gives at least three classes and no invalid score. |
| CR-05 | done | `app/services/speed.py` returns `max(limite, V85)`, or the available value, or None. `backend/tests/test_speed_retained.py` covers 90/75, 50/70, equal, one missing and both missing; `test_v85_mapping.py` still freezes the Table 2 mapping. |
| CR-06 | prepared | `segment_attribut.risque_collectif` is kept as its own column, separate from `densite_accidents_fsi_km_an`. |
| CR-07 | done | `parametre` is versioned; `app/services/parametres.py` appends a version and one `historique` row on change; `test_parameters.py`. `GET/PATCH /parameters` is admin-only and rejects a weight change that breaks the sum of 100 with 422, and flags `recompute_required`: `test_parameters_api.py`. All 16 score thresholds and sub-weights are seeded parameters (D9). |
| CR-08 | done | `contre_mesure` keeps iRAP ids, unit, service life, TTC price (null for ID 56); `test_catalogue.py` compares the database to the Annex A CSV. The rule engine maps each rule to its iRAP ids (41, 45, 8, 57…) and the cost uses the catalogue unit: `test_rules_engine.py`, `test_cost_estimate.py`. |
| CR-09 | done | `source_id` on every imported table; demo rows point at a source whose name starts with "DEMO"; `test_seed.py`. |
| CR-10 | done | Banner in `frontend/src/components/Layout.tsx`: "Cette plateforme couvre le volet infrastructure du Système Sûr." |
| CR-11 | done | `recommandation` has a CHECK constraint: "validee" requires `valide_par`. `PATCH /recommendations/{id}` is `responsable` only, and the service `update_status` raises `NotResponsable` for any other role (defence in depth). Generation only creates `proposee`. `backend/tests/test_recommendation_validation.py` covers admin 403, citoyen 403, missing motif 422, second transition 409, no validated row at generation and no reset after regeneration; `test_route_protection.py` checks every route declares a known role. |
| CR-12 | later | Data model only (`accident_agrege`). UI note later. |
| CR-13 | ongoing | French UI and API descriptions use the glossary; code and comments in English. |
| UT-08 | done (auth) | Every login attempt and every role/active change writes one `historique` row with who, when, old and new value; `test_auth_journal.py` and `test_users_admin.py`. Passwords and tokens are never stored. |
| CR-14 | prepared | `signalement` is separate from `etoiles` and `segment_attribut`; no report endpoint exists yet. |
