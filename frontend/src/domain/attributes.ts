import type { SegmentDetail } from "../api/types";

export type Attributes = NonNullable<SegmentDetail["attributs"]>;

export type BooleanAttributeKey = Exclude<
  keyof Attributes,
  "source" | "traversee_pieton_m" | "densite_accidents_fsi_km_an" | "risque_collectif"
>;

/** Yes / no infrastructure attributes of a segment, with their French labels. */
export const BOOLEAN_ATTRIBUTES: { key: BooleanAttributeKey; label: string }[] = [
  { key: "obstacle_lateral_lt5m", label: "Obstacle latéral à moins de 5 m" },
  { key: "courbe_vitesse_gt80", label: "Courbe abordée à plus de 80 km/h" },
  { key: "accotement_non_revetu", label: "Accotement non revêtu" },
  { key: "glissiere_queue_de_carpe", label: "Extrémité de glissière en queue de carpe" },
  { key: "carrefour_T_tag_droite", label: "Carrefour en T avec tourne-à-gauche depuis la droite" },
  { key: "pieton_sans_trottoir_gt40", label: "Piétons exposés à plus de 40 km/h sans trottoir" },
  { key: "zone_urbaine_etroite", label: "Zone urbaine étroite" },
  { key: "marquage_degrade", label: "Marquage ou signalisation dégradés" },
  { key: "passage_pieton_non_eclaire", label: "Passage piéton non éclairé" },
  { key: "route_3_voies_illisible", label: "Route à 3 voies illisible" },
];
