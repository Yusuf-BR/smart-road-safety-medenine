import type { LatLngTuple } from "leaflet";
import type { Feature, Geometry } from "geojson";
import type { SegmentCollection, SegmentProps } from "../../api/types";

/** GeoJSON positions are [longitude, latitude]; Leaflet wants [latitude, longitude]. */
export function geometryToLatLngs(geometry: Geometry | null | undefined): LatLngTuple[] {
  if (!geometry || geometry.type !== "LineString") return [];
  return geometry.coordinates.map(([lon, lat]) => [lat, lon] as LatLngTuple);
}

export interface RouteLabelPoint {
  code: string;
  position: LatLngTuple;
}

/** One label position per road axis: the middle point of a middle segment of that axis. */
export function routeLabelPoints(collection: SegmentCollection | null): RouteLabelPoint[] {
  if (!collection) return [];
  const byRoute = new Map<string, Feature[]>();
  for (const feature of collection.features as unknown as Feature[]) {
    const code = (feature.properties as SegmentProps).route_code;
    byRoute.set(code, [...(byRoute.get(code) ?? []), feature]);
  }
  const points: RouteLabelPoint[] = [];
  for (const [code, features] of byRoute) {
    const middle = features[Math.floor(features.length / 2)];
    const latLngs = geometryToLatLngs(middle.geometry);
    if (latLngs.length > 0) {
      points.push({ code, position: latLngs[Math.floor(latLngs.length / 2)] });
    }
  }
  return points;
}
