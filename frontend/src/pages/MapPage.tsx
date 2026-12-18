import "leaflet/dist/leaflet.css";
import "../styles/map.css";
import * as L from "leaflet";
import type { Feature, GeoJsonObject } from "geojson";
import { useCallback, useEffect, useRef, useState } from "react";
import { GeoJSON, MapContainer, TileLayer, useMap, useMapEvents } from "react-leaflet";
import { api } from "../api/generated-client";
import { saveBlob } from "../api/download";
import { ApiError, messageFromError, messageFromException } from "../api/errors";
import type { Layer, RouteItem, SegmentCollection, SegmentProps } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { Legend, NO_DATA_COLOR } from "../components/map/Legend";
import { LayerSelector } from "../components/map/LayerSelector";
import { MapFilters } from "../components/map/MapFilters";
import { SegmentSummary } from "../components/map/SegmentSummary";
import { ScoreMention } from "../components/ScoreMention";
import { useMethodology } from "../hooks/useMethodology";

const MEDENINE_CENTER: [number, number] = [33.35, 10.5];
const DEFAULT_LAYER = "score_risque";

/** "minx,miny,maxx,maxy" in longitude / latitude, as GET /segments expects. */
function toBbox(bounds: L.LatLngBounds): string {
  return [bounds.getWest(), bounds.getSouth(), bounds.getEast(), bounds.getNorth()]
    .map((n) => n.toFixed(5))
    .join(",");
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

/** Zoom on the loaded segments each time `token` changes. */
function FitBounds({ collection, token }: { collection: SegmentCollection | null; token: number }) {
  const map = useMap();
  useEffect(() => {
    if (!collection || token === 0 || collection.features.length === 0) return;
    const bounds = L.geoJSON(collection as unknown as GeoJsonObject).getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [24, 24] });
    // Only a new token triggers a zoom, not every data refresh.
  }, [token]);
  return null;
}

/** Reports the visible area to the page, on load and after each move. */
function BoundsReporter({ onChange }: { onChange: (bbox: string) => void }) {
  const map = useMapEvents({
    moveend: () => onChange(toBbox(map.getBounds())),
  });
  useEffect(() => {
    onChange(toBbox(map.getBounds()));
  }, []);
  return null;
}

export function MapPage() {
  const { hasRole } = useAuth();
  const isStaff = hasRole("admin", "responsable");
  const methodology = useMethodology();

  const [layers, setLayers] = useState<Layer[]>([]);
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [layerId, setLayerId] = useState(DEFAULT_LAYER);
  const [route, setRoute] = useState("");
  const [classe, setClasse] = useState<number | "">("");
  const [visibleOnly, setVisibleOnly] = useState(false);
  const [bbox, setBbox] = useState<string | null>(null);

  const [collection, setCollection] = useState<SegmentCollection | null>(null);
  const [dataVersion, setDataVersion] = useState(0);
  const [fitToken, setFitToken] = useState(0);
  const [selected, setSelected] = useState<SegmentProps | null>(null);

  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const requestId = useRef(0);
  const shouldFit = useRef(true);

  const layer = layers.find((item) => item.id === layerId) ?? null;
  const bboxFilter = visibleOnly ? bbox : null;

  // Layers (with legends) and axes are loaded once.
  useEffect(() => {
    let active = true;
    Promise.all([api.GET("/layers"), api.GET("/routes")])
      .then(([layersResult, routesResult]) => {
        if (!active) return;
        if (!layersResult.data) {
          setError(messageFromError(layersResult.error, "Impossible de charger les couches."));
          return;
        }
        setLayers(layersResult.data.items);
        if (routesResult.data) setRoutes(routesResult.data.items);
      })
      .catch((exception) => active && setError(messageFromException(exception)));
    return () => {
      active = false;
    };
  }, []);

  // Segments are reloaded whenever the layer or a filter changes.
  useEffect(() => {
    if (layers.length === 0) return;
    const current = ++requestId.current;
    setLoading(true);
    setError(null);
    api
      .GET("/segments", {
        params: {
          query: {
            layer: layerId,
            route: route || undefined,
            classe: classe === "" ? undefined : classe,
            bbox: bboxFilter ?? undefined,
          },
        },
      })
      .then(({ data, error: apiError }) => {
        if (current !== requestId.current) return; // a newer request replaced this one
        if (!data) {
          setError(messageFromError(apiError, "Impossible de charger les segments."));
          return;
        }
        setCollection(data);
        setDataVersion((version) => version + 1);
        if (shouldFit.current) {
          shouldFit.current = false;
          setFitToken((token) => token + 1);
        }
      })
      .catch((exception) => current === requestId.current && setError(messageFromException(exception)))
      .finally(() => current === requestId.current && setLoading(false));
  }, [layers, layerId, route, classe, bboxFilter]);

  const styleFeature = useCallback(
    (feature?: Feature) => {
      const props = feature?.properties as SegmentProps | undefined;
      const isSelected = props !== undefined && props.id === selected?.id;
      return {
        color: props?.color ?? NO_DATA_COLOR,
        weight: isSelected ? 9 : 5,
        opacity: props?.color ? 0.95 : 0.7,
      };
    },
    [selected?.id],
  );

  const onEachFeature = useCallback((feature: Feature, featureLayer: L.Layer) => {
    const props = feature.properties as SegmentProps;
    featureLayer.bindTooltip(
      `${escapeHtml(props.route_code)} · PK ${escapeHtml(props.pk_debut)}–${escapeHtml(props.pk_fin)}` +
        ` · ${escapeHtml(props.classe_label)}`,
      { sticky: true },
    );
    featureLayer.on("click", () => setSelected(props));
  }, []);

  function changeLayer(id: string) {
    setLayerId(id);
    setClasse(""); // class numbers belong to one layer's legend
    setSelected(null);
  }

  function changeRoute(code: string) {
    setRoute(code);
    shouldFit.current = true; // zoom on the chosen axis
    setSelected(null);
  }

  function resetFilters() {
    setRoute("");
    setClasse("");
    setVisibleOnly(false);
    shouldFit.current = true;
  }

  async function exportCsv() {
    setExporting(true);
    setError(null);
    try {
      const { data, error: apiError } = await api.GET("/segments/export.csv", {
        params: {
          query: {
            layer: layerId,
            route: route || undefined,
            classe: classe === "" ? undefined : classe,
            bbox: bboxFilter ?? undefined,
          },
        },
        parseAs: "blob",
      });
      if (!data) throw new ApiError(messageFromError(apiError, "Export impossible."));
      saveBlob(data as Blob, "segments.csv");
    } catch (exception) {
      setError(messageFromException(exception));
    } finally {
      setExporting(false);
    }
  }

  return (
    <div className="map-page">
      <aside className="map-sidebar">
        {layers.length > 0 && layer ? (
          <>
            <LayerSelector layers={layers} value={layerId} onChange={changeLayer} />
            <Legend layer={layer} />
            <MapFilters
              routes={routes}
              layer={layer}
              route={route}
              classe={classe}
              visibleOnly={visibleOnly}
              onRouteChange={changeRoute}
              onClasseChange={setClasse}
              onVisibleOnlyChange={setVisibleOnly}
              onReset={resetFilters}
            />
            {isStaff && (
              <button type="button" className="secondary-button" onClick={exportCsv} disabled={exporting}>
                {exporting ? "Export en cours…" : "Exporter la vue en CSV"}
              </button>
            )}
            {selected && <SegmentSummary segment={selected} layerId={layerId} isStaff={isStaff} />}
          </>
        ) : (
          !error && <p>Chargement des couches…</p>
        )}
      </aside>

      <section className="map-main" aria-label="Carte">
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        <div className="map-wrapper">
          {loading && <div className="map-loading">Chargement des segments…</div>}
          <MapContainer center={MEDENINE_CENTER} zoom={9} scrollWheelZoom>
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
              url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {collection && (
              <GeoJSON
                key={dataVersion}
                data={collection as unknown as GeoJsonObject}
                style={styleFeature}
                onEachFeature={onEachFeature}
              />
            )}
            <FitBounds collection={collection} token={fitToken} />
            <BoundsReporter onChange={setBbox} />
          </MapContainer>
        </div>
        {collection && !loading && (
          <p className="muted" role="status">
            {collection.features.length} segment(s) affiché(s).
            {collection.features.length === 0 && " Aucun segment ne correspond à ces filtres."}
          </p>
        )}
        {layerId === DEFAULT_LAYER && <ScoreMention />}
        {methodology && (
          <details className="note-box">
            <summary>Pourquoi les accidents sont-ils sous-estimés ?</summary>
            <p>{methodology.note_sous_declaration}</p>
          </details>
        )}
      </section>
    </div>
  );
}
