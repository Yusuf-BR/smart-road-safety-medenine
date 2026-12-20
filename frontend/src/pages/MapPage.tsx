import "leaflet/dist/leaflet.css";
import "../styles/map.css";
import * as L from "leaflet";
import type { LatLngTuple } from "leaflet";
import type { Feature, GeoJsonObject } from "geojson";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  GeoJSON,
  LayersControl,
  MapContainer,
  Marker,
  ScaleControl,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import { api } from "../api/generated-client";
import { saveBlob } from "../api/download";
import { ApiError, messageFromError, messageFromException } from "../api/errors";
import type { Layer, RouteItem, SegmentCollection, SegmentProps } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { CloseIcon, DownloadIcon, FilterIcon } from "../components/icons";
import { geometryToLatLngs, routeLabelPoints } from "../components/map/geometry";
import { Legend, NO_DATA_COLOR } from "../components/map/Legend";
import { LayerSelector } from "../components/map/LayerSelector";
import { MapFilters } from "../components/map/MapFilters";
import { SegmentDetailsPanel } from "../components/map/SegmentDetailsPanel";
import { ScoreMention } from "../components/ScoreMention";
import { Alert } from "../components/ui";
import { useMethodology } from "../hooks/useMethodology";

const MEDENINE_CENTER: LatLngTuple = [33.35, 10.5];
/** Reference point of the governorate capital, shown like a landmark on the map. */
const MEDENINE_CITY: LatLngTuple = [33.3549, 10.5055];
const DEFAULT_LAYER = "score_risque";

interface Selection {
  props: SegmentProps;
  positions: LatLngTuple[];
}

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

/** True for very dark colours (the "noir" class), which need a light outline. */
function isDark(hex: string | null | undefined): boolean {
  if (!hex || !/^#[0-9a-f]{6}$/i.test(hex)) return false;
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 < 0.25;
}

/** Line of one segment: its class colour, thicker when selected or hovered. */
function lineStyle(props: SegmentProps | undefined, selected: boolean, hovered = false): L.PathOptions {
  return {
    color: props?.color ?? NO_DATA_COLOR,
    weight: selected ? 10 : hovered ? 8 : 5,
    opacity: props?.color ? 1 : 0.75,
    lineCap: "round",
    lineJoin: "round",
  };
}

const cityIcon = L.divIcon({
  className: "city-label",
  html: '<span class="city-dot"></span><span class="city-name">Médenine</span>',
  iconSize: [0, 0],
  iconAnchor: [0, 0],
});

function routeIcon(code: string): L.DivIcon {
  return L.divIcon({
    className: "route-label",
    html: `<span class="route-label-inner"><span class="route-label-pill">${escapeHtml(code)}</span><span class="route-label-pin"></span></span>`,
    iconSize: [0, 0],
    iconAnchor: [0, 0],
  });
}

/** One clickable label per road axis, like the axis names of a road map. */
function RouteLabels({ collection, onSelect }: { collection: SegmentCollection | null; onSelect: (code: string) => void }) {
  const points = useMemo(() => routeLabelPoints(collection), [collection]);
  return (
    <>
      {points.map(({ code, position }) => (
        <Marker
          key={code}
          position={position}
          icon={routeIcon(code)}
          title={`Afficher uniquement l'axe ${code}`}
          eventHandlers={{ click: () => onSelect(code) }}
        />
      ))}
    </>
  );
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
  const [selected, setSelected] = useState<Selection | null>(null);

  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // On narrow screens the side panel starts folded so the map is visible first.
  const [panelOpen, setPanelOpen] = useState(() => !window.matchMedia("(max-width: 1000px)").matches);

  const requestId = useRef(0);
  const shouldFit = useRef(true);
  const detailsRef = useRef<HTMLElement | null>(null);
  const selectedIdRef = useRef<number | null>(null);
  selectedIdRef.current = selected?.props.id ?? null;

  const layer = layers.find((item) => item.id === layerId) ?? null;
  const bboxFilter = visibleOnly ? bbox : null;
  const segmentCount = collection?.features.length ?? 0;

  // Layers (with legends) and axes are loaded once.
  useEffect(() => {
    let active = true;
    Promise.all([api.GET("/layers"), api.GET("/routes")])
      .then(([layersResult, routesResult]) => {
        if (!active) return;
        if (!layersResult.data) {
          setError(messageFromError(layersResult.error, "Impossible de charger les couches."));
          setLoading(false);
          return;
        }
        setLayers(layersResult.data.items);
        if (routesResult.data) setRoutes(routesResult.data.items);
      })
      .catch((exception) => {
        if (!active) return;
        setError(messageFromException(exception));
        setLoading(false);
      });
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

  // When the details panel sits under the map, bring it into view after a click.
  useEffect(() => {
    if (selected && window.matchMedia("(max-width: 1279px)").matches) {
      detailsRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }, [selected?.props.id]);

  const styleFeature = useCallback(
    (feature?: Feature) => {
      const props = feature?.properties as SegmentProps | undefined;
      return lineStyle(props, props !== undefined && props.id === selected?.props.id);
    },
    [selected?.props.id],
  );

  // Soft halo around each line: the colours glow on satellite imagery.
  const glowStyle = useCallback(
    (feature?: Feature): L.PathOptions => {
      const props = feature?.properties as SegmentProps | undefined;
      const isSelected = props !== undefined && props.id === selected?.props.id;
      return {
        color: isDark(props?.color) ? "#ffffff" : (props?.color ?? NO_DATA_COLOR),
        weight: isSelected ? 24 : 15,
        opacity: isSelected ? 0.45 : 0.22,
        lineCap: "round",
        lineJoin: "round",
      };
    },
    [selected?.props.id],
  );

  // Thin outline between the halo and the line: dark for bright colours, light for the "noir" class.
  const casingStyle = useCallback(
    (feature?: Feature): L.PathOptions => {
      const props = feature?.properties as SegmentProps | undefined;
      const isSelected = props !== undefined && props.id === selected?.props.id;
      return {
        color: isDark(props?.color) ? "#ffffff" : "#06121f",
        weight: isSelected ? 14 : 8,
        opacity: isDark(props?.color) ? 0.9 : 0.6,
        lineCap: "round",
        lineJoin: "round",
      };
    },
    [selected?.props.id],
  );

  const onEachFeature = useCallback((feature: Feature, featureLayer: L.Layer) => {
    const props = feature.properties as SegmentProps;
    featureLayer.bindTooltip(
      `<strong>${escapeHtml(props.route_code)}</strong>, PK ${escapeHtml(props.pk_debut)} à ${escapeHtml(props.pk_fin)}` +
        `<br/>${escapeHtml(props.classe_label)}`,
      { sticky: true, className: "segment-tooltip" },
    );
    featureLayer.on({
      mouseover: (event) => {
        (event.target as L.Path).setStyle(lineStyle(props, selectedIdRef.current === props.id, true));
      },
      mouseout: (event) => {
        (event.target as L.Path).setStyle(lineStyle(props, selectedIdRef.current === props.id));
      },
      click: () => setSelected({ props, positions: geometryToLatLngs(feature.geometry) }),
    });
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

  const classeLabel = layer?.legend.find((item) => item.classe_index === classe)?.label;
  const hasFilter = route !== "" || classe !== "" || visibleOnly;

  return (
    <div className="map-page">
      <div className="map-toolbar">
        <div className="map-toolbar-title">
          <h1>{layer?.nom ?? "Carte du réseau routier"}</h1>
          <p role="status" className="muted">
            {loading ? (
              <>
                <span className="spinner" aria-hidden="true" /> Chargement des segments
              </>
            ) : collection ? (
              segmentCount === 0 ? (
                "Aucun segment affiché"
              ) : (
                `${segmentCount} segment${segmentCount > 1 ? "s" : ""} affiché${segmentCount > 1 ? "s" : ""}`
              )
            ) : null}
          </p>
        </div>
        {hasFilter && (
          <ul className="chips" aria-label="Filtres actifs">
            {route && (
              <li>
                <button type="button" className="chip" onClick={() => changeRoute("")}>
                  Axe {route} <CloseIcon size={14} />
                  <span className="sr-only">Retirer le filtre</span>
                </button>
              </li>
            )}
            {classe !== "" && (
              <li>
                <button type="button" className="chip" onClick={() => setClasse("")}>
                  {classeLabel ?? `Classe ${classe}`} <CloseIcon size={14} />
                  <span className="sr-only">Retirer le filtre</span>
                </button>
              </li>
            )}
            {visibleOnly && (
              <li>
                <button type="button" className="chip" onClick={() => setVisibleOnly(false)}>
                  Zone visible <CloseIcon size={14} />
                  <span className="sr-only">Retirer le filtre</span>
                </button>
              </li>
            )}
          </ul>
        )}
        <div className="map-toolbar-actions">
          <button
            type="button"
            className="btn btn-secondary sidebar-toggle"
            onClick={() => setPanelOpen((open) => !open)}
            aria-expanded={panelOpen}
            aria-controls="map-sidebar"
          >
            <FilterIcon /> Couches et filtres
          </button>
          {isStaff && (
            <button type="button" className="btn btn-secondary" onClick={exportCsv} disabled={exporting}>
              {exporting ? <span className="spinner" aria-hidden="true" /> : <DownloadIcon />}
              Exporter en CSV
            </button>
          )}
        </div>
      </div>

      {error && <Alert variant="error">{error}</Alert>}

      <div className="map-workspace">
        <aside id="map-sidebar" className={panelOpen ? "map-sidebar is-open" : "map-sidebar"}>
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
            </>
          ) : (
            !error && (
              <div aria-busy="true" aria-label="Chargement des couches">
                <div className="skeleton" style={{ height: 180 }} />
                <div className="skeleton" style={{ height: 220, marginTop: 12 }} />
              </div>
            )
          )}
        </aside>

        <section className="map-main" aria-label="Carte">
          <div className="map-wrapper">
            {collection && !loading && segmentCount === 0 && (
              <div className="map-empty">
                <p>Aucun segment ne correspond à ces filtres.</p>
                <button type="button" className="btn btn-secondary btn-sm" onClick={resetFilters}>
                  Réinitialiser les filtres
                </button>
              </div>
            )}
            <MapContainer center={MEDENINE_CENTER} zoom={9} scrollWheelZoom>
              <LayersControl position="topright">
                <LayersControl.BaseLayer checked name="Satellite">
                  <TileLayer
                    className="tiles-satellite"
                    attribution="Imagerie &copy; Esri, Maxar, Earthstar Geographics"
                    url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
                    maxNativeZoom={18}
                    maxZoom={19}
                  />
                </LayersControl.BaseLayer>
                <LayersControl.BaseLayer name="Fond clair">
                  <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
                    url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
                    subdomains="abcd"
                    maxZoom={20}
                  />
                </LayersControl.BaseLayer>
                <LayersControl.BaseLayer name="OpenStreetMap">
                  <TileLayer
                    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                    url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
                  />
                </LayersControl.BaseLayer>
              </LayersControl>
              <ScaleControl position="bottomleft" imperial={false} />
              {collection && (
                <>
                  <GeoJSON
                    key={`glow-${dataVersion}`}
                    data={collection as unknown as GeoJsonObject}
                    style={glowStyle}
                    interactive={false}
                  />
                  <GeoJSON
                    key={`casing-${dataVersion}`}
                    data={collection as unknown as GeoJsonObject}
                    style={casingStyle}
                    interactive={false}
                  />
                  <GeoJSON
                    key={`line-${dataVersion}`}
                    data={collection as unknown as GeoJsonObject}
                    style={styleFeature}
                    onEachFeature={onEachFeature}
                  />
                  <RouteLabels collection={collection} onSelect={changeRoute} />
                </>
              )}
              <Marker position={MEDENINE_CITY} icon={cityIcon} interactive={false} keyboard={false} />
              <FitBounds collection={collection} token={fitToken} />
              <BoundsReporter onChange={setBbox} />
            </MapContainer>
          </div>
          {layerId === DEFAULT_LAYER && <ScoreMention />}
          {methodology && (
            <details className="disclosure">
              <summary>Pourquoi les accidents sont-ils sous-estimés ?</summary>
              <p>{methodology.note_sous_declaration}</p>
            </details>
          )}
        </section>

        <aside
          className="map-details"
          ref={(node) => {
            detailsRef.current = node;
          }}
        >
          <SegmentDetailsPanel
            segment={selected?.props ?? null}
            positions={selected?.positions ?? []}
            layerId={layerId}
            layerName={layer?.nom ?? "Classe"}
            isStaff={isStaff}
            onClose={() => setSelected(null)}
          />
        </aside>
      </div>
    </div>
  );
}
