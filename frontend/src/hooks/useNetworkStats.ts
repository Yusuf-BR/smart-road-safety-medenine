import { useEffect, useState } from "react";
import { api } from "../api/generated-client";
import type { SegmentProps } from "../api/types";

export interface NetworkStats {
  /** Number of segments of the network. */
  segments: number | null;
  /** Share of the network length rated 3 stars or more (occupants), in percent. */
  share3Stars: number | null;
  /** Reports received from citizens (staff only). */
  reports: number | null;
}

/** Figures of the strip under the map. Everything comes from the API. */
export function useNetworkStats(isStaff: boolean): NetworkStats {
  const [stats, setStats] = useState<NetworkStats>({ segments: null, share3Stars: null, reports: null });

  useEffect(() => {
    let active = true;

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
  }, [isStaff]);

  return stats;
}
