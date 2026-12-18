import { useEffect, useState } from "react";
import { api } from "../api/generated-client";
import type { Methodology } from "../api/types";

/** The texts are the same for everyone: load them once and keep them. */
let cached: Methodology | null = null;

/** CR-03 mention, CR-10 banner and CR-12 note, as served by GET /meta/methodology. */
export function useMethodology(): Methodology | null {
  const [value, setValue] = useState<Methodology | null>(cached);

  useEffect(() => {
    if (cached) return;
    let active = true;
    api
      .GET("/meta/methodology")
      .then(({ data }) => {
        if (!data) return;
        cached = data;
        if (active) setValue(data);
      })
      .catch(() => {
        // The texts stay hidden until the API answers.
      });
    return () => {
      active = false;
    };
  }, []);

  return value;
}
