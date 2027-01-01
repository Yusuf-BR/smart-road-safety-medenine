import type { ComponentType } from "react";
import type { Role } from "../../api/types";
import {
  BarChartIcon,
  CogIcon,
  CubeIcon,
  GridIcon,
  MegaphoneIcon,
  RoadIcon,
  ShieldCheckIcon,
  WrenchIcon,
} from "../icons";

export interface NavItem {
  label: string;
  icon: ComponentType<{ size?: number }>;
  /** Route of the page. Without it the item is shown but disabled (page not built yet). */
  to?: string;
  roles: Role[];
}

const ALL: Role[] = ["admin", "responsable", "citoyen"];
const STAFF: Role[] = ["admin", "responsable"];

/**
 * Entries of the left menu. Add `to` to an entry when its page exists:
 * for example `to: "/signalements"` once the reports pages are built.
 */
export const NAV_ITEMS: NavItem[] = [
  { label: "Tableau de bord", icon: GridIcon, to: "/tableau-de-bord", roles: STAFF },
  { label: "Carte interactive", icon: CubeIcon, to: "/", roles: ALL },
  { label: "Segments routiers", icon: RoadIcon, to: "/segments", roles: STAFF },
  { label: "Signalements", icon: MegaphoneIcon, to: "/signalements", roles: ALL },
  { label: "Analyse des risques", icon: BarChartIcon, to: "/analyse-des-risques", roles: STAFF },
  { label: "Recommandations", icon: ShieldCheckIcon, to: "/recommandations", roles: STAFF },
  { label: "Interventions", icon: WrenchIcon, to: "/interventions", roles: STAFF },
  { label: "Utilisateurs", icon: ShieldCheckIcon, to: "/utilisateurs", roles: ["admin"] },
  { label: "Import de données", icon: GridIcon, to: "/import", roles: ["admin"] },
  { label: "Paramètres", icon: CogIcon, to: "/parametres", roles: ["admin"] },
];
