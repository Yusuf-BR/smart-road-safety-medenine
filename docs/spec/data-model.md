# Spec extract — data model, roles, statuses

Source: project specification (cahier des charges), sections 5, 6 and 9. The agent does not have the original PDF: this file is the reference.

## Entities (section 9)

| Entity | Main attributes | Notes |
|---|---|---|
| utilisateur | id, nom, email, mot_de_passe_hache, role, actif, date_creation | 3 roles |
| route | id, code (RN1, RN19…), nom, classe, description | 6 axes + others |
| segment | id, route_id, pk_debut, pk_fin, longueur, geometrie (LineString, 4326), vitesse_limite, v85, segmente_100m | CR-01, CR-05 |
| etoiles | segment_id, usager (occupant, motocycliste, pieton, cycliste), nombre_etoiles, date_codage, source | Imported from VIDA, CR-02 |
| accident_agrege | segment_id, annee, nb_deces, nb_blesses_graves | Aggregated data, CR-12 |
| risque | segment_id, score, classe, detail_facteurs (JSON), version_formule, date | CR-03, CR-04 |
| signalement | id, utilisateur_id, categorie, description, photo, point (4326), segment_id, statut, motif_rejet, dates | CR-14 |
| contre_mesure | id_irap, libelle, unite, duree_service, cout_ttc | Annex A, CR-08 |
| recommandation | id, segment_id, contre_mesure_id, regle, justification, statut, valide_par, date | CR-11 |
| intervention | id, recommandation_id, priorite, cout_estime, responsable_id, statut, dates | Module 5 |
| parametre | cle, valeur, version, modifie_par, date | CR-07 |
| source_donnee | id, nom, date, version, description | CR-09 |
| historique | entite, identifiant, ancienne_valeur, nouvelle_valeur, utilisateur, date | Traceability |

Extension decided by us (D2): `segment_attribut`, see PROMPT-01.

## Roles and rights (section 5)

| Feature | admin | responsable | citoyen |
|---|---|---|---|
| View map and segments | yes | yes | yes |
| Create a report | yes | yes | yes |
| View own reports | yes | yes | yes |
| Validate / reject a report | no | yes | no |
| View detailed risk score | yes | yes | no |
| Validate a recommendation | no | yes | no |
| Create / edit an intervention | no | yes | no |
| Full dashboard | yes | yes | no |
| Manage users and roles | yes | no | no |
| Import data / edit parameters | yes | no | no |

## Statuses and categories

- Report status: `en_attente` → `valide` or `rejete` → `en_cours` → `resolu`
- Report categories (7): nids_de_poule, signalisation, obstacles, danger_pieton, eclairage, intersection, autre_danger
- Recommendation status: `proposee` → `validee` or `rejetee`
- Intervention status: `a_planifier` → `planifiee` → `en_cours` → `terminee`
- Report photos: JPEG or PNG, 5 MB max. Duplicate detection: same category, 25 m radius, 7 days.

## API entry points (section 8.1)

| Method and path | Minimum role |
|---|---|
| POST /auth/register, /auth/login | public |
| GET /users, PATCH /users/{id} | admin |
| GET /routes, GET /segments (filters: route, class) | citoyen |
| GET /segments/{id} (detailed score needs responsable) | citoyen |
| POST /import/segments | admin |
| POST /reports, GET /reports/mine | citoyen |
| PATCH /reports/{id}/status | responsable |
| GET /risk/segments, POST /risk/recompute | responsable |
| GET /recommendations, PATCH /recommendations/{id} | responsable |
| GET, POST, PATCH /interventions | responsable |
| GET /dashboard/kpis | responsable |
| GET, PATCH /parameters | admin |

## Recommendation rules (section 6.4)

| Rule | Condition | Countermeasure IDs |
|---|---|---|
| RG-01 | Lateral obstacle (tree 10 cm+, pole, sign, lamp post) within 5 m of the carriageway edge | 41, 42, 45, 46 |
| RG-02 | Fish-tail guardrail end, unconnected or too-short guardrail | 45, 46 |
| RG-03 | Curve driven above 80 km/h with lateral obstacles | 8, 45, 46 |
| RG-04 | Unpaved shoulder | 47, 48, 171, 172 |
| RG-05 | T-junction with left turn from the right | 11, 12 |
| RG-06 | Pedestrian crossing wider than 12 m | 35, 194 |
| RG-07 | Pedestrians exposed above 40 km/h without sidewalk | 54, 55 |
| RG-08 | Narrow urban zone, speed above 30 km/h | 56, 57 |
| RG-09 | V85 above recommended limit on two-way road | 56, 57 |
| RG-10 | Degraded markings or signs | 1, 8, 190 |
| RG-11 | Unlit pedestrian crossing | 76 |
| RG-12 | Unreadable 3-lane road (Tejra zone) | none (specific recommendation, not priced) |

## Glossary (CR-13, use consistently)

iRAP, ONSR, VIDA, Star Rating, Risk Mapping, risk density, collective risk, F&SI / FI, V85, BCR, VoL / VoSI, countermeasure (contre-mesure), Safe System (Système Sûr), PK, TPC, RN/RR/RL, VSVL. The internal 0–100 score is "indicateur d'aide à la décision", never a Star Rating.
