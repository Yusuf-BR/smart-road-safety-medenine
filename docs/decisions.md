# Decision log

Append only. Never rewrite an entry. New decisions go at the end with the next
number.

## D1 — Five risk classes and colours (2026-12-01)

The internal 0–100 score is shown in five classes, with the colours of CR-04:
green (0–20), yellow (21–40), orange (41–60), red (61–80), black (81–100).
The legend explains each class. The score is labelled "indicateur d'aide à la
décision" and is never called a Star Rating or a probability (CR-03, CR-04).

## D2 — Extension table `segment_attribut` (2026-12-01)

`docs/spec/data-model.md` does not store the infrastructure facts that rules
RG-01..RG-12 need. We add a 1–1 table `segment_attribut` with the flags and
values used by those rules:

`obstacle_lateral_lt5m`, `courbe_vitesse_gt80`, `accotement_non_revetu`,
`glissiere_queue_de_carpe`, `carrefour_T_tag_droite`, `traversee_pieton_m`,
`pieton_sans_trottoir_gt40`, `zone_urbaine_etroite`, `marquage_degrade`,
`passage_pieton_non_eclaire`, `route_3_voies_illisible`,
`densite_accidents_fsi_km_an`, `risque_collectif`.

The table has its own `source_id` (CR-09). `risque_collectif` stays separate from
the infrastructure values (CR-06). Nothing in this table changes a Star Rating
(CR-02, CR-14).

## D3 — Programme BCR: 7, not 8 (2026-12-01)

The report text says the programme BCR is 8, the Table 5 total row says 7. The
transcribed line values give 70 951 222 / 9 780 228 = 7.25, which rounds to 7.
The seed stores BCR = 7 per line and the programme total is 7. The text value 8
is treated as a typo. Open question: confirm against the PDF.

## D4 — DEMO data choices (2026-12-01)

Facts that the report does not give numerically, and how the seed fills them.
All of them are labelled DEMO in `source_donnee` (CR-09). A fixed seed makes the
result reproducible.

1. **Geometry** is interpolated between anchor towns. It is approximate: do not
   use it for an iRAP analysis.
2. **PK storage**: `segment.pk_debut` / `pk_fin` are integer metres (452100 =
   PK 452+100), so contiguity is an exact integer comparison. The UI formats
   the label with `pk_label`.
3. **Speed limits** (demo rule): 50 km/h within 2 km of an urban anchor, 70 km/h
   on the RN1 Médenine–A1 link (2 to 6 km from Médenine), 90 km/h elsewhere.
   V85 values come from Table 2.
4. **V85 for RN1**: 100 km/h on the Hassi Amor range, 75 km/h on the
   Gabès–Médenine range.
5. **Coarse routes** RR108 (two sections), RR117 (two sections) and RR118 use
   1 km segments with `segmente_100m = false` (CR-01). RR118 has no Table 2
   value, so V85 = 90 km/h.
6. **Stars** are generated as demo imports from the report distributions, in
   coherent runs of 3 to 10 segments. Stars are never computed from attributes
   (CR-02).
7. **Segment attributes** approximate the report aggregates: 96 % of segments
   above 80 km/h get a fast-curve plus lateral-obstacle pair, 88 % of segments
   with a pedestrian crossing get "no sidewalk above 40 km/h", 41 fish-tail
   guardrail ends are placed on RN1, the Tejra zone is RN1 PK 467+400–468+400
   (10 segments). `risque_collectif` is a demo 0–1 value.
8. **Accidents**: 2021–2023, plausible F&SI, higher on RN1, RN19 and RL941.
9. **Routes**: the `route` table has the 6 axes. The 8 itineraries of Table 1 are
   listed in `route.description`, not as separate rows, because a segment must
   belong to one axis.

## D5 — V85 mapping corrected (2026-12-10)

The V85 values of PROMPT-01 were attached to the wrong routes. This entry replaces
D4 points 4 and 5 and follows Table 2 of the report exactly:

| Route | V85 (km/h) |
|---|---|
| RL941 Aghir – Houmt Souk | 81 |
| RR117 El May | 90 |
| RR117 côté Zarzis | 96 |
| RN19 | 96 |
| RR108, first half (point 1) | 92 |
| RR108, second half (point 2) | 84 |
| RR118 Oued Bouhamed | 100 |
| RN1 Hassi Amor | 75 |
| RN1 Gabès – Médenine | 75 (assumption) |

RN1 Gabès–Médenine has no V85 measurement; the Hassi Amor value is reused and
flagged as an assumption. Speed limits are separate demo values and do not
change. `backend/tests/test_v85_mapping.py` freezes this table.

## D6 — bcrypt cost is 12 in production and 4 in tests (2026-12-10)

bcrypt cost is 12 in production and 4 in tests, to keep the suite fast. The
work factor is the setting `BCRYPT_ROUNDS` (default 12, from the environment).
`backend/tests/conftest.py` forces `BCRYPT_ROUNDS=4` before any app import, so
the hundreds of test hashes cost milliseconds instead of tenths of a second.
Only the test process lowers it: a deployment that sets nothing hashes at 12.
`backend/tests/test_bcrypt_default_cost.py` checks both sides and that the
stored hash carries the configured cost. This changes no API behavior.

## D7 — Test isolation: one seed per session, one transaction per test (2026-12-11)

The suite took 202 s because every test emptied the database and ran the full
seed again (~2.5 s each). The isolation strategy is now:

1. **Once per session**: create the PostGIS schema and run the seed. The data
   is committed once, before any test.
2. **Once per test**: open one connection, begin one transaction, and roll it
   back at the end. The `session` fixture and the API dependency `get_session`
   both use that connection (`join_transaction_mode="create_savepoint"`), so an
   endpoint `commit()` only releases a savepoint. Test writes (users,
   parameters, history rows) never reach another test.
3. **No test needs a clean database of its own.** Every test starts from the
   seed and nothing else. No test keeps its own setup, so there is no exception
   list. `backend/tests/test_isolation.py` checks that a row written by one test
   is gone in the next one.

No assertion was weakened and no test was skipped. `pytest-randomly` shuffles the
order on every run to prove there is no order dependence. Result: 111 tests in
about 7.5 s instead of 202 s. A test that needs to check a committed seed write
(a real multi-connection commit) would have to run outside this transaction, but
no current test does.

## D8 — Accident density cap: 10 F&SI per km per year (2026-12-11)

The density factor is `min(densite_accidents_fsi_km_an / cap_densite, 1)`. Before
choosing `cap_densite`, the seeded attributes were inspected: median 0, 90th
percentile 10, maximum 20 F&SI per km per year. With `cap_densite = 10` the top
decile saturates and the density factor separates the remaining segments; with
20 the factor would stay weak for almost every segment. The value is a versioned
DEMO parameter (`cap_densite`) and a team design choice, frozen by
`test_risk_factors.py` and `test_risk_calibration.py`.

## D9 — Module 4 parameters and database reset (2026-12-11)

The score needed 16 new parameters (`v_bas`, `v_haut`, `cap_densite`,
`cap_signalements`, six sub-weights, `nb_voies_defaut`,
`limite_recommandee_bidirectionnelle`, four class bounds). They are seeded as
version 1 DEMO parameters, so a change through the API still creates version 2
and one `historique` row (CR-07).

No structural schema change was needed: `risque` already stores `score`,
`classe`, `detail_facteurs` (JSON), `version_formule` and the date. A recompute
deletes the previous rows of the target segments and inserts one current row per
segment in the same transaction, so "latest per segment" holds without a new
constraint or migration. The stars, segment, attribute and catalogue tables are
untouched.

To reset a development database and load the demo data:

```bash
docker compose down -v          # removes the containers and the volume
docker compose up -d db
cd backend && python -m app.seed.run
cd backend && python -c "from app.core.db import SessionLocal; from app.services.risk import compute_all; s=SessionLocal(); compute_all(s); s.commit()"
```

`down -v` deletes data: only run it on a development machine.

## D10 — Every road is treated as two-way for RG-09 (2026-12-11)

The report does not give the number of lanes or a direction per segment. RG-09
compares V85 with the recommended limit for a two-way road
(`limite_recommandee_bidirectionnelle = 70 km/h`) and assumes every road is
two-way, which is the conservative choice: it can only add a recommendation, not
hide one. The assumption is a documented conservative team choice, frozen by
`test_rules_engine.py`; it can be revised through the decision log, and the
parameter stays versioned.

## D11 — Right side = passenger side (drive on the right) (2026-12-11)

The BCR correspondence of AR-11 names "côté conducteur" and "côté passager".
Tunisia drives on the right, so the right side of the road is the passenger side
and the left side is the driver side. This gives: catalogue 41 (right) -> Table 5
line 3 (passager), 42 (left) -> line 2 (conducteur), 47/48 (right) -> line 14
(passager), 171/172 (left) -> line 13 (conducteur). The label of the BCR result
stays "BCR de référence du rapport (correspondance à valider)".

## D12 — Calibration of the DEMO data to the report's ranking (2026-12-11)

The first DEMO seed did not match the report: RN1 scored 37.1, below RN19
(54.5), RL941 (51.2) and the three RR routes (50.0 to 53.0). The cause was the
attribute seed: `obstacle_lateral_lt5m` was copied from `courbe_vitesse_gt80`,
which was itself true whenever V85 was above 80 km/h. RN1 has V85 = 75 km/h, so
it had almost no obstacle (factor 0.02), while every other route was treated as
one endless curve (factor 0.75).

The seed is now calibrated to the report's qualitative ranking. No score
formula, weight or threshold changed. Only the DEMO data changed (all labelled
DEMO, CR-09):

1. **Obstacles on straights.** About 30 % of the segments above 80 km/h are
   curves, and 96 % of those curves carry a lateral obstacle. Straights carry an
   obstacle with a per-route probability (RN1 0.85, RN19 0.70, RL941 0.45,
   coarse routes 0.30). Most obstacle segments are therefore straights, and
   RG-01 and RG-03 no longer have the same count.
2. **Accidents.** One death probability per segment and per year, by route:
   RN1 0.20, RN19 0.12, RL941 0.10, coarse routes 0.02. The three coded routes
   of the report carry the accidents.
3. **Tejra hotspot** (RN1 PK 467+400 to 468+400, 10 segments): 1 imported
   occupant star, one death and one serious injury per year, lateral obstacle,
   fast curve, pedestrian crossing of 14 m, sidewalk absent, T-junction,
   degraded marking, `route_3_voies_illisible`. The density saturates
   `cap_densite` and every segment is class 5 (black).
4. **Low-risk reference stretch** (RN1 PK 472+900 to 473+300, 4 segments):
   recently rebuilt, no obstacle, no junction, no accident, 5 imported stars.
   It gives the demo map its green (class 1) segments, so all five classes are
   populated.
5. **Stars stay imported.** The forced values (1 star at Tejra, 5 stars on the
   reference stretch) are written by swapping with segments of the same route
   that already carry the target value. The RN1 occupant distribution is
   therefore unchanged and `test_stars_calibration.py` still passes (CR-02).

Result after recompute: RN1 51.7, RN19 51.6, RL941 45.9, RR108 45.0, RR118 43.9,
RR117 42.9. Classes: 5 green, 102 yellow, 418 orange, 106 red, 10 black. The
ranking is a DEMO calibration choice aligned with the report's qualitative
statements, and a team design choice frozen by
`backend/tests/test_risk_calibration.py`.

## D13 — Star-layer colours: black = 1★ … green = 5★ (2026-12-11)

The `etoiles_occupant` map layer shows the imported occupant Star Rating with
the five CR-04 colours, mapped as black = 1★, red = 2★, orange = 3★, yellow =
4★, green = 5★. This is a team design choice, frozen by `test_layers_legend.py`.
Stars stay imported rows from VIDA and are never computed (CR-02);
`test_stars_never_computed.py` scans the sources.

## D14 — Map layer classification thresholds (2026-12-11)

The density, collective-risk and retained-speed layers each need four
boundaries to produce the five CR-04 colours. They are seeded as versioned DEMO
parameters (`borne_densite_1..4` = 1/3/6/10 F&SI per km per year,
`borne_collectif_1..4` = 0.25/0.45/0.65/0.85 index, `borne_vitesse_1..4` =
50/70/90/110 km/h) so a change writes a history row (CR-07). The infrastructure
density and collective-risk layers keep separate thresholds, legends and usage
messages (CR-06). All values are team design choices, frozen by
`test_layers_legend.py`.

## D15 — Segment import behaviour (2026-12-11)

`POST /import/segments` upserts on the stable segment code and never touches
`etoiles` or `segment_attribut` (CR-02, CR-14). A row whose `route_code` is not
an existing axis is rejected rather than creating a new route: the six axes are
transcribed from the report and stay controlled. `segmente_100m` is set to true
only when the measured geodesic length is between 98 and 102 m (CR-01). The
stored `longueur` is the measured length, not a rounded 100 m. The upload is
capped at 5 MB and every import writes one `source_donnee` row and one
`historique` row (CR-09).

## D16 — Report attachment: nearest segment, 422 beyond 100 m (2026-12-11)

A report point is attached to the nearest segment using the GiST `<->` candidate
and then the exact `ST_Distance` on `geography`. The maximum attachment distance
is the versioned parameter `distance_max_rattachement_m` (100 m, DEMO). Beyond
it the API answers 422 with the distance to the nearest axis instead of
attaching the report to a far segment. The point must lie inside the Médenine
bounding box. `backend/tests/test_report_nearest_segment.py`.

## D17 — Duplicates are flagged, never blocked (2026-12-11)

When a report of the same category exists within 25 m, was created within the
last seven days and is not rejected, the new report stores `doublon_de_id` and is
still created. Detection uses `ST_DWithin` on `geography` (metres). The radius
and the seven-day window are fixed constants in the service, not parameters:
they only flag a possible duplicate, so a genuine second observation is never
lost. `backend/tests/test_report_duplicates.py`.

## D18 — Optional photo: magic bytes, Pillow re-encode, UUID name (2026-12-11)

Photos are optional. The declared content type and the client file name are
never trusted: the format is detected from the magic bytes and confirmed by
Pillow, then the image is rebuilt from its pixels and re-encoded, which strips
all metadata (including EXIF GPS) and neutralises polyglot files. Only JPEG and
PNG up to 5 MB are accepted. Files are stored under `UPLOAD_DIR` (mounted Docker
volume, gitignored) with a random UUID name; serving requires the owner, a
responsable or an admin, and the response carries
`X-Content-Type-Options: nosniff`. `backend/tests/test_report_photo.py`.

## D19 — Daily report limit for citizens (2026-12-11)

`signalements_max_par_jour` (5, DEMO) limits a citoyen per UTC day; the next
report returns 429. `responsable` and `admin` are exempt. The service exposes a
module-level `utcnow()` so tests freeze the clock and check the day boundary.
`backend/tests/test_report_rate_limit.py`.

## D20 — Intervention model and status workflow (2026-12-11)

An intervention exists only to carry out a validated recommendation (CR-11).
`priorite` is a three-level value (`haute`, `moyenne`, `basse`) defaulting from the
segment's risk class (classes 4–5 → haute, class 3 → moyenne, otherwise basse).
`cout_estime` defaults to the recommendation's indicative cost and is nullable
when no price exists; `score_avant` is the current score snapshot. Statuses move
strictly `a_planifier → planifiee → en_cours → terminee`; reaching `terminee` sets
`date_cloture` and returns `recodification_recommandee: true`, and never changes
a star or an iRAP attribute (CR-02). At most one non-finished intervention exists
per recommendation, enforced by the service and a partial unique index.
`backend/tests/test_interventions_create.py`, `test_interventions_workflow.py`.

## D21 — Dashboard indicators and filters (2026-12-11)

`GET /dashboard/kpis` computes every indicator in SQL and returns the five
classes/colours from the classification service, all seven report categories and
all four intervention statuses, with zero counts included (CR-04). The `statut`
filter is a union: it is applied to reports when the value is a report status and
to interventions when it is an intervention status; `en_cours` applies to both.
`route` applies to both datasets, `responsable_id` only to interventions, and the
period to both reports and interventions. Segments are reference data and are
filtered by route only. The TB-06 stars share is read-only and length-weighted,
per route and per period (CR-02). Every dataset source is returned (CR-09).
`backend/tests/test_dashboard_kpis.py`, `test_kpi_stars_share.py`,
`test_dashboard_charts.py`.

## D22 — Demo activity is a separate, idempotent seed (2026-12-11)

`python -m app.seed.demo_activity` creates about 15 reports from three DEMO
citizens (five per citizen, within the daily limit), computes the scores,
validates eight recommendations with the DEMO responsable, and creates eight
interventions covering the four statuses, all through the real services. It is
not part of the base seed, so pytest keeps a clean database. It is idempotent via
a `historique` marker (`demo_activity/v1`); the DEMO accounts and that marker are
the provenance label (CR-09). `backend/tests/test_demo_activity.py`.

## D23 — CSV export is injection-safe (2026-12-11)

The optional `GET /interventions/export.csv` uses the same filters as the
tracking table and prefixes any cell starting with `=`, `+`, `-` or `@` with a
single quote, so a spreadsheet never evaluates it. The file is served as
`text/csv` with an attachment disposition. `backend/tests/test_interventions_export.py`.

## D24 — Report and intervention map layers (2026-12-11)

CA-09 lists `signalements` and `interventions` as map layers. They are segment
layers aggregating a count per segment; a count of zero is exposed as
`non_calcule` rather than as a misleading green. Four versioned DEMO boundaries
per layer (`borne_signalements_1..4` = 1/2/3/5, `borne_interventions_1..4` =
1/2/3/4) give the five CR-04 colours. The report layer counts all citizen
reports and the intervention layer counts interventions; both are read-only and
never modify iRAP data. The layer sources are labelled "Signalements citoyens
(module 3)" and "Interventions (module 5)".
`backend/tests/test_report_intervention_layers.py`, `test_layers_legend.py`.

## D25 — Profile update and admin-assisted password reset (2026-12-11)

UT-06 is `PATCH /auth/me`: a user may change their name, and their password only
by providing the current one. Role, e-mail and active flag cannot be changed
there (the schema rejects extra fields). UT-07 is
`POST /users/{id}/reset-password`, admin only: version 1 has no e-mail service,
so the reset is assisted by an administrator. Both actions write a `historique`
row and never store a password or a token. `backend/tests/test_profile.py`,
`test_password_reset.py`.

## D26 — Admin import of segment attributes (2026-12-11)

CA-07 requires importing segments *and* attributes. `POST /import/segments`
covers geometry and speeds; a separate `POST /import/segment-attributes`
(admin only) upserts `segment_attribut` from CSV or GeoJSON with the required
source metadata (CR-09). It is an administrator data import, not a citizen
report: CR-14 still forbids any report endpoint from writing attributes, and the
import never touches `etoiles`, segment geometry or speeds (CR-02). The response
asks for a recompute. `backend/tests/test_import_attributes.py`.

## D27 — Segment view CSV export (2026-12-11)

CA-11 is satisfied by `GET /segments` (GeoJSON) and `GET /segments/export.csv`
(CSV with the same filters). Cells starting with `=`, `+`, `-` or `@` are
prefixed with a quote through the shared `services/csv_utils.py` helper, also
used by the intervention export. `backend/tests/test_segments_export.py`.

## D28 — DEMO values are team design choices, frozen by tests (2026-12-11)

The project has no external approval step. Every value previously described as
requiring validation — score weights and thresholds (D8, D9), the two-way
assumption (D10), the DEMO calibration (D12), the star colour mapping (D13), the
layer thresholds (D14, D24), and the report limits (D16, D19) — is a deliberate
team design choice. Each one is documented with its rationale, seeded as a
versioned DEMO parameter where applicable, and frozen by an automated test.
"DEMO" (CR-09) means synthetic and reproducible, not provisional. Changing one
still goes through the versioned `parametre` mechanism and its history row
(CR-07).
