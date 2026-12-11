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
