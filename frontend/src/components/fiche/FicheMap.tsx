import "leaflet/dist/leaflet.css";
import * as L from "leaflet";
import type { LatLngTuple } from "leaflet";
import { useEffect, useRef } from "react";
import { CircleMarker, MapContainer, Polyline, TileLayer, useMap } from "react-leaflet";
import { MinusIcon, PlusIcon } from "../icons";

interface FicheMapProps {
  positions: LatLngTuple[];
  center: LatLngTuple | null;
}

/** Zoom buttons, bottom right of the map. */
function ZoomButtons() {
  const map = useMap();
  const box = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (box.current) {
      L.DomEvent.disableClickPropagation(box.current);
      L.DomEvent.disableScrollPropagation(box.current);
    }
  }, []);
  return (
    <div className="fmap-zoom" ref={box}>
      <button type="button" onClick={() => map.zoomIn()} aria-label="Zoom avant">
        <PlusIcon size={18} />
      </button>
      <button type="button" onClick={() => map.zoomOut()} aria-label="Zoom arrière">
        <MinusIcon size={18} />
      </button>
    </div>
  );
}

/** Satellite view of the segment: a glowing line with a dot at each end. */
export function FicheMap({ positions, center }: FicheMapProps) {
  const hasLine = positions.length >= 2;
  const start = positions[0];
  const end = positions[positions.length - 1];

  return (
    <div className="fmap" role="img" aria-label="Aperçu géographique du segment sélectionné">
      <MapContainer
        key={hasLine ? `${start.join()}-${end.join()}` : "no-line"}
        {...(hasLine
          ? { bounds: L.latLngBounds(positions), boundsOptions: { padding: [70, 70] as [number, number], maxZoom: 17 } }
          : { center: center ?? [33.35, 10.5], zoom: center ? 15 : 9 })}
        zoomControl={false}
        attributionControl={false}
        scrollWheelZoom={false}
      >
        <TileLayer
          className="tiles-satellite"
          url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
          maxNativeZoom={18}
          maxZoom={19}
        />
        {hasLine && (
          <>
            <Polyline positions={positions} pathOptions={{ color: "#22d3ee", weight: 16, opacity: 0.25, lineCap: "round" }} />
            <Polyline positions={positions} pathOptions={{ color: "#38d6ff", weight: 5, opacity: 1, lineCap: "round" }} />
            {[start, end].map((point, index) => (
              <CircleMarker
                key={index}
                center={point}
                radius={6}
                pathOptions={{ color: "#38d6ff", weight: 3, fillColor: "#ffffff", fillOpacity: 1 }}
              />
            ))}
          </>
        )}
        <ZoomButtons />
      </MapContainer>
      <span className="fmap-north" aria-hidden="true">
        <b>N</b>
        <i />
      </span>
      <span className="fmap-chip">
        <i aria-hidden="true" />
        Segment sélectionné
      </span>
      <span className="fmap-credit">Imagerie © Esri, Maxar, Earthstar Geographics</span>
    </div>
  );
}
