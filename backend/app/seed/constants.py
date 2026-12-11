"""Data used by the seed script.

Two kinds of values live here:

* transcribed from the report: route names, V85 (Table 2), the reference plan
  (Table 5), the economic parameters (CR-07);
* DEMO: approximate geometry, generated attributes, star distributions,
  accidents. DEMO rows always carry a `source_donnee` whose name starts with
  "DEMO" (CR-09).

No Star Rating is computed here: the star rows are demo *imports* (CR-02).
Coordinates are (lon, lat) in WGS84.
"""

from datetime import date
from decimal import Decimal

DEMO_SOURCE_DATE = date(2026, 12, 1)
IRAP_SOURCE_DATE = date(2022, 12, 31)

SOURCE_GEOMETRY = "DEMO – tracé approximatif des routes (polylignes d'ancrage)"
SOURCE_STARS = "DEMO – calibré sur iRAP/ONSR 2022 (Star Rating)"
SOURCE_ATTRIBUTS = "DEMO – attributs de segments (règles RG-01 à RG-12)"
SOURCE_ACCIDENTS = "DEMO – accidents agrégés par segment et par an"
SOURCE_CATALOGUE = "iRAP / ONSR 2022 – Annexe A (catalogue des contre-mesures)"
SOURCE_PLAN = "iRAP / ONSR 2022 – plan de référence (tableau 5, p. 37)"

SOURCES = [
    {
        "nom": SOURCE_GEOMETRY,
        "date": DEMO_SOURCE_DATE,
        "version": "1.0",
        "description": (
            "DEMO. Tracés reconstruits par interpolation entre villes d'ancrage : "
            "précision métrique non garantie, ne pas utiliser pour une analyse iRAP."
        ),
    },
    {
        "nom": SOURCE_STARS,
        "date": DEMO_SOURCE_DATE,
        "version": "1.0",
        "description": (
            "DEMO. Distribution des étoiles calibrée sur les agrégats iRAP/ONSR 2022 "
            "du rapport. Lignes importées, jamais recalculées (CR-02)."
        ),
    },
    {
        "nom": SOURCE_ATTRIBUTS,
        "date": DEMO_SOURCE_DATE,
        "version": "1.0",
        "description": "DEMO. Attributs de segment nécessaires aux règles RG-01 à RG-12, graine fixe.",
    },
    {
        "nom": SOURCE_ACCIDENTS,
        "date": DEMO_SOURCE_DATE,
        "version": "1.0",
        "description": "DEMO. Accidents agrégés par segment et par an, plausibles et reproductibles.",
    },
    {
        "nom": SOURCE_CATALOGUE,
        "date": IRAP_SOURCE_DATE,
        "version": "1.0",
        "description": "Catalogue des contre-mesures, Annexe A du rapport (CR-08).",
    },
    {
        "nom": SOURCE_PLAN,
        "date": IRAP_SOURCE_DATE,
        "version": "1.0",
        "description": "Plan de référence iRAP, tableau 5 p. 37 du rapport (coté 7).",
    },
]

# Routes (Table 1): 8 itineraries grouped under 6 axes.
# `nom` names the axis, `description` lists the itineraries of Table 1.
ROUTES = [
    {
        "code": "RN1",
        "nom": "RN1 – Gabès / Médenine / Hassi Amor",
        "classe": "Route nationale",
        "description": "Itinéraires : RN1 Hassi Amor ; RN1 Gabès–Médenine. 42,7 km codés à 100 m.",
    },
    {
        "code": "RN19",
        "nom": "RN19 – Médenine / Tataouine",
        "classe": "Route nationale",
        "description": "10,4 km codés à 100 m (PK 0 à 10+400).",
    },
    {
        "code": "RL941",
        "nom": "RL941 – Aghir / Houmt Souk",
        "classe": "Route locale",
        "description": "9,7 km codés à 100 m (PK 19+700 à 29+400).",
    },
    {
        "code": "RR108",
        "nom": "RR108",
        "classe": "Route régionale",
        "description": "Deux tronçons, non segmentés à 100 m (CR-01).",
    },
    {
        "code": "RR117",
        "nom": "RR117 – El May / côté Zarzis",
        "classe": "Route régionale",
        "description": "Itinéraires RR117 El May et RR117 côté Zarzis, non segmentés à 100 m.",
    },
    {
        "code": "RR118",
        "nom": "RR118",
        "classe": "Route régionale",
        "description": "Non segmentée à 100 m (CR-01).",
    },
]

# Coded routes: real PK ranges, 100 m segments (CR-01).
# `ranges` = (pk_start, pk_end, V85 in km/h). V85 values come from Table 2:
# RN1 Hassi Amor = 75, RN19 = 96, RL941 Aghir–Houmt Souk = 81.
# DEMO assumption (D5): RN1 Gabès–Médenine has no measurement; 75 is reused.
CODED_ROUTES = {
    "RN1": {
        "polyline": [
            (10.100, 33.881),  # Gabès
            (10.200, 33.750),
            (10.280, 33.650),
            (10.350, 33.550),
            (10.420, 33.450),
            (10.500, 33.350),  # Médenine
        ],
        "ranges": [(452100, 476700, 75), (482600, 494800, 75)],
    },
    "RN19": {
        "polyline": [
            (10.500, 33.350),  # Médenine
            (10.470, 33.200),
            (10.450, 33.050),
            (10.450, 32.930),  # Tataouine
        ],
        "ranges": [(0, 10400, 96)],
    },
    "RL941": {
        "polyline": [
            (10.950, 33.720),  # Aghir
            (10.920, 33.775),
            (10.885, 33.820),
            (10.857, 33.875),  # Houmt Souk
        ],
        "ranges": [(19700, 29400, 81)],
    },
}

# Coarse routes: about 1 km, `segmente_100m = false` (CR-01).
# Each section has its own polyline so geometry stays inside the governorate.
COARSE_ROUTES = [
    {
        "route": "RR108",
        "section": 1,
        "length_m": 18000,
        "v85": 92,  # Table 2, RR108 partie 1
        "polyline": [(10.500, 33.350), (10.550, 33.450), (10.620, 33.530)],
    },
    {
        "route": "RR108",
        "section": 2,
        "length_m": 10000,
        "v85": 84,  # Table 2, RR108 partie 2
        "polyline": [(10.550, 33.450), (10.580, 33.500), (10.640, 33.560)],
    },
    {
        "route": "RR117",
        "section": 1,
        "length_m": 12000,
        "v85": 90,  # Table 2, RR117 El May
        "polyline": [(10.900, 33.780), (10.950, 33.830), (11.000, 33.880)],
    },
    {
        "route": "RR117",
        "section": 2,
        "length_m": 8000,
        "v85": 96,  # Table 2, RR117 côté Zarzis
        "polyline": [(11.040, 33.530), (11.090, 33.520), (11.120, 33.500)],
    },
    {
        "route": "RR118",
        "section": 1,
        "length_m": 24000,
        "v85": 100,  # Table 2, RR118 Oued Bouhamed
        "polyline": [(10.550, 33.380), (10.450, 33.500), (10.350, 33.620)],
    },
]

# Urban anchors used for the DEMO speed-limit rule (50 km/h within 2 km).
URBAN_ANCHORS = [
    (10.100, 33.881),  # Gabès
    (10.500, 33.350),  # Médenine
    (10.450, 32.930),  # Tataouine
    (10.857, 33.875),  # Houmt Souk
    (11.120, 33.500),  # Zarzis
    (10.950, 33.720),  # Aghir
]
SPEED_LIMIT_RURAL = 90
SPEED_LIMIT_URBAN = 50
SPEED_LIMIT_RN1_LINK = 70  # RN1 Médenine–A1 link (DEMO: 2 to 6 km from Médenine)
MEDENINE = (10.500, 33.350)

# Star distributions (percentages) — DEMO, calibrated on iRAP/ONSR 2022.
# RN1 occupants, before and after the works: the calibration reference.
RN1_OCCUPANT_TARGETS = {
    "avant": {1: 9.46, 2: 57.57, 3: 27.84, 4: 2.70, 5: 2.43},
    "apres": {1: 0.27, 2: 0.00, 3: 80.00, 4: 10.00, 5: 9.73},
}

# Other usager types get worse distributions (DEMO, no report values exist).
GENERIC_TARGETS = {
    "occupant": {
        "avant": {1: 20.0, 2: 50.0, 3: 25.0, 4: 4.0, 5: 1.0},
        "apres": {1: 3.0, 2: 30.0, 3: 50.0, 4: 12.0, 5: 5.0},
    },
    "pieton": {
        "avant": {1: 25.0, 2: 45.0, 3: 22.0, 4: 6.0, 5: 2.0},
        "apres": {1: 5.0, 2: 25.0, 3: 45.0, 4: 18.0, 5: 7.0},
    },
    "motocycliste": {
        "avant": {1: 30.0, 2: 45.0, 3: 20.0, 4: 4.0, 5: 1.0},
        "apres": {1: 8.0, 2: 32.0, 3: 40.0, 4: 15.0, 5: 5.0},
    },
    "cycliste": {
        "avant": {1: 35.0, 2: 40.0, 3: 20.0, 4: 4.0, 5: 1.0},
        "apres": {1: 10.0, 2: 35.0, 3: 38.0, 4: 14.0, 5: 3.0},
    },
}

STAR_DATE_BEFORE = date(2022, 1, 15)
STAR_DATE_AFTER = date(2024, 6, 15)

ACCIDENT_YEARS = (2021, 2022, 2023)

# DEMO death frequency per segment and per year, by route (D12). The report
# ranks RN1 and RN19 as the most dangerous axes and RL941 as a high-risk road,
# so the three coded routes carry more accidents than the coarse regional roads.
DEATH_PROBABILITY = {"RN1": 0.20, "RN19": 0.12, "RL941": 0.10}
DEFAULT_DEATH_PROBABILITY = 0.02

# Tejra hotspot: one death and one serious injury per year on each segment, so
# the density reaches the `cap_densite` saturation (D12).
TEJRA_DEATH_PER_YEAR = 1
TEJRA_SERIOUS_PER_YEAR = 1

# Tejra zone: 3-lane road with unreadable markings (RG-12), RN1 PK 467+400-468+400.
TEJRA_PK_START = 467400
TEJRA_PK_END = 468400
TEJRA_STARS_BEFORE = 1  # imported DEMO star value of the hotspot (CR-02)

# DEMO low-risk reference stretch (D12): 400 m of RN1 recently rebuilt, with no
# obstacle, no junction and no accident. It gives the demo map its green
# (class 1) segments. Stars stay imported rows, never computed (CR-02).
SAFE_PK_START = 472900
SAFE_PK_END = 473300
SAFE_STARS_BEFORE = 5
FISH_TAIL_GUARDRAILS_ON_RN1 = 41

# Economic and score parameters, version 1 (CR-07).
PARAMETRES = {
    "periode_analyse_annees": "20",
    "taux_actualisation_pct": "12",
    "pib_par_habitant_dt": "9950",
    "valeur_vie_vol_dt": "696500",
    "valeur_blesse_grave_vosi_dt": "174125",
    "ratio_blesses_graves_par_deces": "6",
    "seuil_bcr": "2",
    "poids_vitesse": "25",
    "poids_obstacles_lateraux": "20",
    "poids_etoiles_occupants_inversees": "20",
    "poids_densite_accidents_fsi": "15",
    "poids_intersections_pietons": "10",
    "poids_signalements_valides": "10",
    # Module 4 normalisation and thresholds (D8, D9). DEMO values, to be
    # validated by the supervisor.
    "v_bas": "30",
    "v_haut": "110",
    "cap_densite": "10",
    "cap_signalements": "3",
    "sous_poids_obstacle_lateral": "0.6",
    "sous_poids_glissiere": "0.2",
    "sous_poids_courbe": "0.2",
    "sous_poids_carrefour": "0.4",
    "sous_poids_pieton_sans_trottoir": "0.4",
    "sous_poids_traversee_large": "0.2",
    "nb_voies_defaut": "2",
    "limite_recommandee_bidirectionnelle": "70",
    "classe_borne_1": "20",
    "classe_borne_2": "40",
    "classe_borne_3": "60",
    "classe_borne_4": "80",
    # Map layer classification thresholds (Prompt 05). DEMO values, versioned
    # through the same mechanism so a change writes a history row (CR-07).
    # Each numeric layer gets four boundaries, giving the five CR-04 colours.
    "borne_densite_1": "1",
    "borne_densite_2": "3",
    "borne_densite_3": "6",
    "borne_densite_4": "10",
    "borne_collectif_1": "0.25",
    "borne_collectif_2": "0.45",
    "borne_collectif_3": "0.65",
    "borne_collectif_4": "0.85",
    "borne_vitesse_1": "50",
    "borne_vitesse_2": "70",
    "borne_vitesse_3": "90",
    "borne_vitesse_4": "110",
    # Report module (Prompt 06). Versioned, DEMO, to validate with the supervisor.
    "distance_max_rattachement_m": "100",
    "signalements_max_par_jour": "5",
    # CA-09 report and intervention map layers. DEMO values, to validate.
    "borne_signalements_1": "1",
    "borne_signalements_2": "2",
    "borne_signalements_3": "3",
    "borne_signalements_4": "5",
    "borne_interventions_1": "1",
    "borne_interventions_2": "2",
    "borne_interventions_3": "3",
    "borne_interventions_4": "4",
}

# Reference plan, Table 5, p. 37 of the report. Transcribed values, converted to
# Decimal so totals stay exact. Costs must sum to 9 780 228 DT.
REFERENCE_PLAN = [
    (1, "Hachure centrale", "49.40", "km", 149, "13615906", "195916", 69),
    (2, "Éliminer dangers accotement côté conducteur", "9.50", "km", 13, "1170658", "95000", 12),
    (3, "Éliminer dangers accotement côté passager", "4.20", "km", 11, "935984", "42000", 22),
    (4, "Tracé route et signalétique (intersection)", "7.00", "sites", 29, "2679838", "725234", 4),
    (5, "Trottoir côté passager (adjacent)", "9.00", "km", 27, "2445417", "810000", 3),
    (6, "Améliorer le tracé de la courbe", "3.30", "km", 18, "1628460", "273517", 6),
    (7, "Améliorer le tracé de la route", "38.60", "km", 79, "7236916", "760451", 10),
    (8, "Voie de virage protégée", "6.00", "sites", 7, "660210", "237955", 3),
    (9, "Barrières en bordure côté conducteur", "23.50", "km", 116, "10622395", "2585038", 4),
    (10, "Barrières en bordure côté passager", "28.90", "km", 192, "17633990", "3179000", 6),
    (11, "Rond-point", "8.00", "sites", 21, "1870956", "280000", 7),
    (12, "Bandes rugueuses bas-côté", "37.80", "km", 67, "6059837", "14991", 404),
    (13, "Étanchéité bas-côté conducteur (>1 m)", "22.50", "km", 23, "2082948", "200813", 10),
    (14, "Étanchéité bas-côté passager (>1 m)", "4.20", "km", 11, "980456", "378000", 3),
    (15, "Qualité des dispositifs de passage piéton", "5.00", "sites", 14, "1327251", "2313", 574),
]

EXPECTED_PLAN_TOTALS = {
    "cout_dt": Decimal("9780228"),
    "pv_benefice_dt": Decimal("70951222"),
    "fsi": 777,  # report states 775; see decision D3
}
