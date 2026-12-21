import * as L from "leaflet";
import type { LatLngTuple } from "leaflet";
import { AttributionControl, MapContainer, Polyline, TileLayer } from "react-leaflet";
import { NO_DATA_COLOR } from "./colors";

interface SegmentMiniMapProps {
  positions: LatLngTuple[];
  color: string | null | undefined;
}

/** Satellite close-up of the selected segment (fixed view, no interaction). */
export function SegmentMiniMap({ positions, color }: SegmentMiniMapProps) {
  if (positions.length < 2) return null;
  const bounds = L.latLngBounds(positions);
  return (
    <div className="mini-map" role="img" aria-label="Vue satellite du segment sélectionné">
      <MapContainer
        bounds={bounds}
        boundsOptions={{ padding: [40, 40], maxZoom: 18 }}
        zoomControl={false}
        attributionControl={false}
        dragging={false}
        scrollWheelZoom={false}
        doubleClickZoom={false}
        touchZoom={false}
        keyboard={false}
        boxZoom={false}
      >
        <TileLayer
          url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
          maxNativeZoom={18}
          maxZoom={19}
        />
        <Polyline positions={positions} pathOptions={{ color: "#06121f", weight: 9, opacity: 0.6 }} />
        <Polyline positions={positions} pathOptions={{ color: color ?? NO_DATA_COLOR, weight: 5, opacity: 1 }} />
        <AttributionControl prefix={false} position="bottomright" />
      </MapContainer>
      <span className="mini-map-credit">Imagerie Esri</span>
    </div>
  );
}
