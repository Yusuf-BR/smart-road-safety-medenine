# iRAP conformity — proof per rule

Status at the end of PROMPT-01 (foundation). Rules not touched yet are marked
"later".

| ID | Status | Proof |
|---|---|---|
| CR-01 | done | `segment.pk_debut/pk_fin` (metres) + `segmente_100m`; `backend/app/services/segmentation.py`; `backend/tests/test_segmentation.py` checks 100 m ±2 m, contiguous PK, stable codes and coarse routes marked `segmente_100m = false`. |
| CR-02 | done | `etoiles` rows are imported demo data only. No scoring code reads or writes stars. `backend/tests/test_stars_calibration.py` checks that all rows come from the demo import source. |
| CR-03 | prepared | The `risque` table exists; the label "indicateur d'aide à la décision" is documented in D1. Score module comes later. |
| CR-04 | prepared | `risque.classe` has a CHECK constraint on the 5 classes; colours defined in D1. |
| CR-05 | later | V85 is stored per segment (Table 2) for the future `max(vitesse_limite, V85)` function. |
| CR-06 | prepared | `segment_attribut.risque_collectif` is kept as its own column, separate from `densite_accidents_fsi_km_an`. |
| CR-07 | done | `parametre` is versioned; `app/services/parametres.py` appends a version and one `historique` row on change; `test_parameters.py`. |
| CR-08 | done | `contre_mesure` keeps iRAP ids, unit, service life, TTC price (null for ID 56); `test_catalogue.py` compares the database to the Annex A CSV. |
| CR-09 | done | `source_id` on every imported table; demo rows point at a source whose name starts with "DEMO"; `test_seed.py`. |
| CR-10 | done | Banner in `frontend/src/components/Layout.tsx`: "Cette plateforme couvre le volet infrastructure du Système Sûr." |
| CR-11 | prepared | `recommandation` has a CHECK constraint: "validee" requires `valide_par`. UI later. |
| CR-12 | later | Data model only (`accident_agrege`). UI note later. |
| CR-13 | ongoing | French UI and API descriptions use the glossary; code and comments in English. |
| CR-14 | prepared | `signalement` is separate from `etoiles` and `segment_attribut`; no report endpoint exists yet. |
