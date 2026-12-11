# Risk model — internal decision-support indicator (module 4)

> Système d'aide à la décision à base de règles iRAP ; le Machine Learning est une évolution prévue, hors version 1.

This document describes the transparent, rule-based engine of module 4. It uses
no machine learning, no trained model and no prediction. The 0–100 **indicateur
d'aide à la décision** is never a Star Rating and never a probability of an
accident (CR-03). Stars are imported data and are only read (CR-02).

## 1. Formula

For a segment with the available factors:

```
score = round( 100 × Σ(poids_effectif × valeur_normalisée) / Σ(poids_effectif) )
```

Each factor is normalised to 0..1. The nominal weights come from the versioned
`parametre` table. When a factor has no data it is removed and its weight is
**redistributed** over the available factors; the segment is flagged
`donnees_incompletes = true`. The result is an integer from 0 to 100.

Every response also carries:
`mention = "indicateur d'aide à la décision, non une probabilité d'accident"`.

Each factor in the explanation carries `key`, `libelle`, `poids_nominal`,
`poids_effectif`, `valeur_brute`, `valeur_normalisee`, `contribution` (points)
and `statut` (`utilise` / `manquant`). The contributions sum to the score within
rounding ("100 % explicabilité").

## 2. Factors and normalisation

| Key | Nominal weight | Normalisation | Missing when |
|---|---|---|---|
| `vitesse` | 25 | `clamp((retenue − v_bas) / (v_haut − v_bas), 0, 1)`; retenue = max(limite, V85) (CR-05) | both limit and V85 are null |
| `obstacles` | 20 | sum of true flags: `obstacle_lateral_lt5m` 0.6 + `glissiere_queue_de_carpe` 0.2 + `courbe_vitesse_gt80` 0.2 | no `segment_attribut` row |
| `occupants_inverses` | 20 | `(5 − stars) / 4` on the imported `avant` occupant stars (read only, CR-02) | no star row |
| `accidents` | 15 | `min(densite_accidents_fsi_km_an / cap_densite, 1)` | density is null |
| `intersections` | 10 | `carrefour_T_tag_droite` 0.4 + `pieton_sans_trottoir_gt40` 0.4 + (`traversee_pieton_m` > 12) 0.2 | no `segment_attribut` row |
| `signalements` | 10 | `min(n / cap_signalements, 1)`; n = reports validated, in progress or resolved | never (0 reports means 0) |

## 3. Classes (CR-04)

| Score | Class key | Colour | Label |
|---|---|---|---|
| 0–20 | `vert` | `#2E9E4F` | faible |
| 21–40 | `jaune` | `#F2D43D` | faible à modéré |
| 41–60 | `orange` | `#F28C28` | modéré |
| 61–80 | `rouge` | `#D62728` | modéré à élevé |
| 81–100 | `noir` | `#111111` | élevé |

Bounds are parameters (`classe_borne_1`..`classe_borne_4`), not constants in the
code. Scores are rounded to an integer before classification.

## 4. Parameters (versioned, CR-07)

All values are DEMO team design choices, frozen by the tests. A change inserts a
new version and one `historique` row. Never edit a row in place.

| Key | Default | Meaning |
|---|---|---|
| `poids_vitesse` | 25 | nominal speed weight |
| `poids_obstacles_lateraux` | 20 | nominal lateral-obstacle weight |
| `poids_etoiles_occupants_inversees` | 20 | nominal inverted occupant star weight |
| `poids_densite_accidents_fsi` | 15 | nominal accident-density weight |
| `poids_intersections_pietons` | 10 | nominal intersection / pedestrian weight |
| `poids_signalements_valides` | 10 | nominal validated-report weight |
| `v_bas` | 30 | speed at which the speed factor is 0 |
| `v_haut` | 110 | speed at which the speed factor is 1 |
| `cap_densite` | 10 | F&SI per km per year that saturates the density factor (D8) |
| `cap_signalements` | 3 | validated reports that saturate the report factor |
| `sous_poids_obstacle_lateral` | 0.6 | lateral obstacle sub-weight |
| `sous_poids_glissiere` | 0.2 | fish-tail guardrail sub-weight |
| `sous_poids_courbe` | 0.2 | fast-curve sub-weight |
| `sous_poids_carrefour` | 0.4 | T-junction sub-weight |
| `sous_poids_pieton_sans_trottoir` | 0.4 | pedestrian without sidewalk sub-weight |
| `sous_poids_traversee_large` | 0.2 | crossing wider than 12 m sub-weight |
| `nb_voies_defaut` | 2 | default lane count for `Voie.km` costs |
| `limite_recommandee_bidirectionnelle` | 70 | recommended limit used by RG-09 (D10) |
| `classe_borne_1`..`4` | 20, 40, 60, 80 | class boundaries |
| `seuil_bcr` | 2 | BCR qualification threshold (strictly above) |
| `periode_analyse_annees` | 20 | analysis period |
| `taux_actualisation_pct` | 12 | discount rate |
| `valeur_vie_vol_dt` | 696 500 | VoL |
| `valeur_blesse_grave_vosi_dt` | 174 125 | VoSI |
| `ratio_blesses_graves_par_deces` | 6 | serious injuries per death |

## 5. Rules RG-01..RG-12

| Rule | Condition | Primary | Alternatives | Justification (example) |
|---|---|---|---|---|
| RG-01 | lateral obstacle within 5 m | 41 | 42, 45, 46 | "Obstacle latéral à moins de 5 m de la chaussée." |
| RG-02 | fish-tail guardrail end | 45 | 46 | "Extrémité de glissière en queue de carpe." |
| RG-03 | fast curve **and** lateral obstacle | 8 | 45, 46 | "Courbe abordée à 100 km/h, au-delà de 80 km/h, avec un obstacle latéral à moins de 5 m." |
| RG-04 | unpaved shoulder | 47 | 48, 171, 172 | "Accotement non revêtu." |
| RG-05 | T-junction with left turn from the right | 11 | 12 | "Carrefour en T avec tourne-à-gauche depuis la droite." |
| RG-06 | pedestrian crossing wider than 12 m | 35 | 194 | "Traversée piétonne de 14.5 m, supérieure à 12 m." |
| RG-07 | pedestrians above 40 km/h without sidewalk | 54 | 55 | "Piétons exposés à V85 = 100 km/h, au-delà de 40 km/h, sans trottoir." |
| RG-08 | narrow urban zone and retained speed > 30 | 57 | 56 | "Zone urbaine étroite, vitesse retenue 60 km/h, supérieure à 30 km/h." |
| RG-09 | V85 above 70 km/h on a two-way road | 57 | 56 | "V85 = 100 km/h, supérieure à la limite recommandée de 70 km/h sur une route bidirectionnelle." |
| RG-10 | degraded markings or signs | 1 | 8, 190 | "Marquage au sol ou signalisation dégradé." |
| RG-11 | unlit pedestrian crossing | 76 | none | "Passage piéton non éclairé." |
| RG-12 | unreadable 3-lane road (Tejra) | none | none | "Route à 3 voies illisible (zone de Tejra) : recommandation spécifique, non chiffrée." |

One recommendation per (segment, rule). Generation creates `proposee` rows only;
it never resets an existing status. CR-11: only a `responsable` can change the
status, and the service itself refuses any other role.

### Indicative cost (AR-10)

`quantity × TTC unit price`, labelled "estimation indicative":

- `km` and `chaussée.km`: segment length in km;
- `Voie.km`: length in km × `nb_voies_defaut`;
- `intersection` and `unité`: 1;
- null price (catalogue ID 56) or no countermeasure: cost is null, never 0.

## 6. Reference BCR (AR-11)

No effectiveness factor is invented. The programme BCR is the report's own BCR,
linked through this fixed correspondence and labelled
"BCR de référence du rapport (correspondance à valider)". The label flags the
correspondence as a documented project assumption; it is frozen by
`test_economics.py`. Other ids give `bcr = null` ("non disponible"). `qualifie` =
BCR > `seuil_bcr`.

| Catalogue id | Table 5 line |
|---|---|
| 77 | Bandes rugueuses (12) |
| 46 / 45 | Barrières côté conducteur / côté passager (9 / 10) |
| 42 / 41 | Éliminer dangers accotement côté conducteur / côté passager (2 / 3) |
| 172, 171 / 48, 47 | Étanchéité bas-côté côté conducteur / côté passager (13 / 14) |
| 54, 55 | Trottoir côté passager (5) |
| 20 | Rond-point (11) |
| 11, 12 | Voie de virage protégée (8) |
| 13 | Tracé de la route et signalétique (4) |
| 34 | Qualité des dispositifs de passage piéton (15) |
| 21 | Hachure centrale (1) |

`bcr(pv, cost)` in `app/services/economics.py` recomputes every Table 5 line;
`annuity_factor(rate, years)` gives 7.469 at 12 % over 20 years.

## 7. Limits

- Demo data: weights, thresholds and attributes are DEMO team choices, frozen
  by the tests (D8, D9, D12, D14, D24). No learned model is involved.
- The star values are demo imports, never a computation (CR-02).
- The BCR correspondence and the two-way assumption (D10) are documented
  approximations of the report, frozen by the tests; they can be revised through
  the decision log.
- The score measures infrastructure risk only; it does not cover the law and
  awareness layer (CR-06, CR-10).
- Under-reporting of accidents (CR-12) is why the score also uses proactive
  factors.

## 8. Calibration rationale

The DEMO values are deliberate, not arbitrary. The six weights
(25/20/20/15/10/10) are the initial weights of the cahier. The speed bounds
30/110 cover the observed retained-speed range and map it to 0..1. The density
cap 10 comes from the seeded distribution (median 0, 90th percentile 10, maximum
20): it saturates the top decile while still separating the other segments (D8).
The report cap 3 saturates the factor after three validated reports, below the
daily limit of five. The class bounds 20/40/60/80 are the five iRAP classes
(CR-04). The layer boundaries split the seeded distributions so that each of the
five colours is populated (D14, D24). The star colours follow the team mapping of
D13. Finally, the DEMO data — not the formula — was calibrated so that the route
ranking and the Tejra / reference stretches match the report's qualitative
statements (D12). Every value is versioned and frozen by a test; changing it
writes a history row (CR-07) and requires a recompute.
