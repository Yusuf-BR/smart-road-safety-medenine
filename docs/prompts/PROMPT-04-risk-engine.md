# PROMPT 04 — Risk score, rule engine, BCR and recommendation workflow (paste into Freebuff)

Read AGENTS.md and docs/spec/data-model.md first. Branch: `feature/risk-engine` (from an up-to-date `main`).
Requirements: AR-01 to AR-12, CR-03, CR-04, CR-05, CR-07, CR-08, CR-11. This is the core of the project.

## Nature of the system (important)

This is a **transparent rule-based decision-support engine**. NO machine learning, no trained model, no prediction. The score is an "indicateur d'aide à la décision" and is never a probability of accident nor a Star Rating (CR-03). Every number must be explainable and every weight and threshold must be a versioned parameter (CR-07).

All logic lives in pure functions under `app/services/`. Routers only validate, call services and return.

## Part 1 — Pure building blocks

- `speed.py`: `retained_speed(limit, v85) -> int | None` = max of the two (CR-05). If one is missing, return the other; if both are missing, None.
- `classification.py`: `classify_score(score, bounds) -> int` returning 1..5 with default bounds 20/40/60/80 read from parameters (0–20 green, 21–40 yellow, 41–60 orange, 61–80 red, 81–100 black). Also `CLASSES` metadata: key, color (green `#2E9E4F`, yellow `#F2D43D`, orange `#F28C28`, red `#D62728`, black `#111111`), label (faible, faible à modéré, modéré, modéré à élevé, élevé). Scores are rounded to an integer before classification.
- `economics.py`: `annuity_factor(rate, years)` = (1 − (1+rate)^−years) / rate, and `bcr(pv_benefit, cost)`. Both are plain functions; parameters are passed in.

## Part 2 — The score (`risk_factors.py`, `risk_score.py`)

Six factors, each normalised to a value between 0 and 1. Nominal weights (already seeded): speed 25, obstacles 20, stars 20, accident density 15, intersections/pedestrians 10, validated reports 10.

| Factor | Normalisation (parameters in brackets) |
|---|---|
| Retained speed | clamp((retained − `v_bas`) / (`v_haut` − `v_bas`), 0, 1), defaults 30 and 110 |
| Obstacles / 5 m safe zone | sum of sub-weights of true flags: `obstacle_lateral_lt5m` 0.6, `glissiere_queue_de_carpe` 0.2, `courbe_vitesse_gt80` 0.2 |
| Occupant stars (inverted) | (5 − stars) / 4 using the latest imported `avant` occupant stars. **Read only: never compute or modify stars (CR-02).** Missing if no row. |
| Accident density | min(`densite_accidents_fsi_km_an` / `cap_densite`, 1). Inspect the seeded range and choose `cap_densite` so the distribution is meaningful; log the choice as decision D8. Missing if null. |
| Intersections and pedestrians | `carrefour_T_tag_droite` 0.4 + `pieton_sans_trottoir_gt40` 0.4 + (`traversee_pieton_m` > 12) 0.2 |
| Validated reports | min(n / `cap_signalements`, 1) with default cap 3, where n counts validated, in-progress or resolved reports on the segment. Zero reports means 0, not missing (the report module is built later). |

Score = round(100 × Σ(effective weight × factor) / Σ(effective weights)), where only available factors are included, so weights are automatically **redistributed** when a factor is missing, and the segment gets `donnees_incompletes = true`. Result is an integer from 0 to 100.

Output of `compute_score(inputs, params)` must contain, for every factor: `key`, `libelle`, `poids_nominal`, `poids_effectif`, `valeur_brute`, `valeur_normalisee`, `contribution` (points), `statut` (`utilise` or `manquant`). The sum of contributions equals the score within rounding. Also include `version_formule`, `donnees_incompletes`, `classe`, `classe_label`, `color` and the constant `mention`: "indicateur d'aide à la décision, non une probabilité d'accident" (AR-09, CR-03).

Seed all new parameters (`v_bas`, `v_haut`, `cap_densite`, `cap_signalements`, the sub-weights, class bounds, `nb_voies_defaut`=2, `limite_recommandee_bidirectionnelle`=70) as versioned DEMO parameters, "à valider avec l'encadrant". Schema changes are allowed where needed: follow the existing approach, document how to reset the dev database, and log decision D9.

## Part 3 — Rule engine (`recommendation_rules.py`)

`evaluate_rules(context) -> list[RuleHit]` where `context` is a plain dataclass built from the segment, its `segment_attribut`, speeds and parameters. Rules (see `docs/spec/data-model.md`): RG-01 to RG-12. One recommendation per (segment, rule). Each rule has a **primary countermeasure** and a list of alternatives, fixed in a table in the code:

| Rule | Primary | Alternatives |
|---|---|---|
| RG-01 | 41 | 42, 45, 46 |
| RG-02 | 45 | 46 |
| RG-03 | 8 | 45, 46 |
| RG-04 | 47 | 48, 171, 172 |
| RG-05 | 11 | 12 |
| RG-06 | 35 | 194 |
| RG-07 | 54 | 55 |
| RG-08 | 57 | 56 |
| RG-09 | 57 | 56 |
| RG-10 | 1 | 8, 190 |
| RG-11 | 76 | none |
| RG-12 | none | none (specific recommendation from the report, section IV.3, not priced) |

Conditions: RG-03 needs both `courbe_vitesse_gt80` and `obstacle_lateral_lt5m`; RG-06 needs `traversee_pieton_m` > 12; RG-08 needs `zone_urbaine_etroite` and retained speed > 30; RG-09 needs V85 above `limite_recommandee_bidirectionnelle` (assume roads are two-way; log D10); other rules map to their flag. Each hit carries a French **justification** quoting the real values (for example "V85 = 100 km/h, supérieure à la limite recommandée de 70 km/h").

**Cost estimate (AR-10)**: quantity depends on the catalogue unit: `km` and `chaussée.km` use the segment length in km; `Voie.km` uses length × `nb_voies_defaut`; `intersection` and `unité` use 1. Cost = quantity × TTC unit price; null when the price is null (ID 56) or the rule has no countermeasure. Labelled "estimation indicative".

**Indicative BCR (AR-11)**: we do not invent effectiveness factors. We reuse the report's own programme BCR from `plan_reference_irap` through a fixed correspondence table, and label it "BCR de référence du rapport (correspondance à valider)":

| Catalogue ID | Table 5 line |
|---|---|
| 77 | Bandes rugueuses |
| 46 / 45 | Barrières côté conducteur / côté passager |
| 42 / 41 | Éliminer dangers accotement côté conducteur / côté passager |
| 172, 171 / 48, 47 | Étanchéité bas-côté côté conducteur / côté passager |
| 54, 55 | Trottoir côté passager |
| 20 | Rond-point |
| 11, 12 | Voie de virage protégée |
| 13 | Tracé de la route et signalétique (intersection) |
| 34 | Qualité des dispositifs de passage piéton |
| 21 | Hachure centrale |

Other countermeasures have `bcr = null` ("non disponible"). `qualifie` = BCR > `seuil_bcr` parameter (2). Log the assumption (right side = passenger side, drive on the right) as decision D11. Also expose `bcr(pv, cost)` so the 15 Table 5 lines can be recomputed.

## Part 4 — API

| Endpoint | Role | Behaviour |
|---|---|---|
| `POST /risk/recompute` | admin, responsable | Recompute all segments (optional `?route=RN1`), store in `risque` (latest per segment), write a `historique` row with the counts and formula version. Returns counts per class, incomplete count, duration. Idempotent. Bulk operation, no N+1. |
| `GET /risk/segments` | admin, responsable | Paginated, filters `route`, `classe`, `donnees_incompletes`; sort by score descending. |
| `GET /risk/segments/{segment_id}` | admin, responsable | Full explainability payload (all factors, weights, contributions, mention). 404 if not computed yet. |
| `POST /recommendations/generate` | responsable | Runs the rule engine on computed segments, creates recommendations with status `proposee`, idempotent per (segment, rule). Never changes the status of existing ones. |
| `GET /recommendations` | admin, responsable | Filters `route`, `statut`, `regle`, `segment_id`, `sort=priorite` (score descending, then BCR descending). Each item shows rule, justification, primary countermeasure (iRAP id, label, unit, price), alternatives, estimated cost, BCR, `qualifie`, status. |
| `PATCH /recommendations/{id}` | **responsable only** | Body: `statut` = `validee` or `rejetee`; `motif` required for rejection. Only allowed from `proposee`, otherwise 409. Sets `valide_par` and date, writes `historique`. |
| `GET /parameters` | admin | List current parameters with versions. |
| `PATCH /parameters/{cle}` | admin | Creates a new version, writes a `historique` row (CR-07). Weights must still sum to 100, otherwise 422. Response includes `recompute_required: true` for score-related parameters. |

CR-11: no code path may set `validee` except the service function that requires a user with role `responsable`; the service itself raises if called with another role (defence in depth), besides the router permission.
Update the `require_role` route-protection test whitelist only if needed; the new routes must carry roles.

## Part 5 — Documentation (deliverable of the spec)

Create `docs/risk-model.md`: the formula, each factor and its normalisation, the full parameter table with defaults, the 12 rules with conditions and countermeasures, the BCR correspondence table, the limits ("demo data, weights to be validated by the supervisor"), and the sentence: "Système d'aide à la décision à base de règles iRAP ; le Machine Learning est une évolution prévue, hors version 1."

## Required tests (one file per feature, pure-function tests need no database)

- `test_speed_retained.py`: limit 90 and V85 75 → 90; limit 50 and V85 70 → 70; one missing; both missing; equal (CR-05).
- `test_classification.py`: boundaries 20/21, 40/41, 60/61, 80/81; 0 and 100; 5 classes with the expected colors (CR-04).
- `test_economics.py`: annuity factor at 12 % and 20 years ≈ 7.469; recompute BCR of the 15 Table 5 lines from stored benefit and cost and match the report's rounded BCR (for example line "Bandes rugueuses" 404); threshold qualification.
- `test_risk_factors.py`: each factor at its boundaries, every missing case, obstacles sub-weights.
- `test_risk_score.py`: nominal weights sum to 100; a hand-computed example segment gives the expected integer; a fully-risky segment approaches 100 and a safe one approaches 0; a missing factor redistributes weights and sets `donnees_incompletes`; contributions sum to the score within rounding; score always between 0 and 100.
- `test_rules_engine.py`: for each of RG-01..RG-12 a positive and a negative case; RG-03 needs both conditions; RG-12 has no countermeasure; justification contains the real values; multiple hits on one segment.
- `test_cost_estimate.py`: each unit type; null price; no-countermeasure rule.
- `test_risk_api.py`: roles (citoyen 403, no token 401, admin and responsable allowed); recompute is idempotent; filters; pagination; seeded data produces at least 3 different classes (not a degenerate distribution) and no segment has an invalid score.
- `test_explainability.py`: every item returned by `/risk/segments/{id}` contains all factor fields (the "100 % explicabilité" indicator) and the `mention`.
- `test_recommendation_validation.py` (CR-11): admin 403, citoyen 403, responsable allowed; reject needs a motif; 409 on a second transition; generation never creates `validee`; regenerating does not reset a validated one; `historique` rows written; the service function refuses a non-responsable.
- `test_parameters_api.py` (CR-07): non-admin 403; patch creates a new version and a history row; weights not summing to 100 give 422; `recompute_required` flag; after a patch plus recompute the score changes.
- `test_no_prediction_wording.py` (CR-03): no risk response contains keys or texts with "etoile" or "star", and every risk response contains the mention.
- `test_route_protection.py` (extend the existing file): every role named in a `require_role` marker must belong to `{admin, responsable, citoyen}`, so a typo cannot silently lock a route.
- `test_stars_untouched.py` (CR-02): recompute and generate leave the stars table byte-identical (compare row counts and a checksum before and after).

## Acceptance criteria

- Full suite green, coverage at least 90 %, duration reported.
- Recompute of all 641 segments in a few seconds.
- Swagger shows the new endpoints with locks; the route-protection test still passes.
- `docs/decisions.md` has D8 to D11; `docs/conformity.md` updated for CR-03, 04, 05, 07, 08, 11 with test names as proof; `docs/risk-model.md` exists.
- After seeding and recompute, report the class distribution, the mean score per route, and the top 5 recommendations by priority, so the result can be sanity-checked.

## Must not do

No machine learning, no prediction wording, no star computation or modification, no report endpoints, no frontend work, no hard-coded weights or thresholds outside the seeded parameters, no recommendation ever created as `validee`.

End with: files changed, test output with duration, the distribution report above, CR rules touched, open questions.
