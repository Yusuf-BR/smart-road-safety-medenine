import { useEffect, useState } from "react";
import { api } from "../api/generated-client";
import type { SegmentProps } from "../api/types";

export interface NetworkStats {
  /** Number of road axes. */
  axes: number | null;
  /** Number of segments of the network. */
  segments: number | null;
  /** Share of the network length rated 3 stars or more (occupants), in percent. */
  share3Stars: number | null;
  /** Reports received from citizens (staff only). */
  reports: number | null;
}

/** Figures of the strip under the map. Everything comes from the API. */
export function useNetworkStats(isStaff: boolean, enabled = true): NetworkStats {
  const [stats, setStats] = useState<NetworkStats>({ axes: null, segments: null, share3Stars: null, reports: null });

  useEffect(() => {
    if (!enabled) return;
    let active = true;

    api
      .GET("/routes")
      .then(({ data }) => {
        if (active && data) setStats((previous) => ({ ...previous, axes: data.items.length }));
      })
      .catch(() => {
        // The page shows its own figure when this one is unavailable.
      });

    // Stars layer: gives the number of segments and the length-weighted share at 3 stars or more.
    api
      .GET("/segments", { params: { query: { layer: "etoiles_occupant" } } })
      .then(({ data }) => {
        if (!active || !data) return;
        let total = 0;
        let good = 0;
        for (const feature of data.features) {
          const props = feature.properties as SegmentProps;
          if (typeof props.value === "number") {
            total += props.longueur_m;
            if (props.value >= 3) good += props.longueur_m;
          }
        }
        setStats((previous) => ({
          ...previous,
          segments: data.features.length,
          share3Stars: total > 0 ? Math.round((100 * good) / total) : null,
        }));
      })
      .catch(() => {
        // The strip shows a dash when a figure is unavailable.
      });

    if (isStaff) {
      api
        .GET("/dashboard/kpis")
        .then(({ data }) => {
          if (active && data) {
            setStats((previous) => ({ ...previous, reports: data.indicateurs.signalements_recus }));
          }
        })
        .catch(() => {
          // Idem.
        });
    }

    return () => {
      active = false;
    };
  }, [isStaff, enabled]);

  return stats;
}
