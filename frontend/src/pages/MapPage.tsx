import "leaflet/dist/leaflet.css";
import "../styles/map.css";
import * as L from "leaflet";
import type { LatLngTuple } from "leaflet";
import type { Feature, GeoJsonObject } from "geojson";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { GeoJSON, MapContainer, Marker, ScaleControl, TileLayer, useMap, useMapEvents } from "react-leaflet";
import { api } from "../api/generated-client";
import { saveBlob } from "../api/download";
import { ApiError, messageFromError, messageFromException } from "../api/errors";
import type { Layer, RouteItem, SegmentCollection, SegmentProps } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { CrosshairIcon, MinusIcon, PlusIcon, ShieldCheckIcon } from "../components/icons";
import { isDark, NO_DATA_COLOR } from "../components/map/colors";
import { DetailsPanel } from "../components/map/DetailsPanel";
import { FilterPanel } from "../components/map/FilterPanel";
import { geometryToLatLngs, routeLabelPoints } from "../components/map/geometry";
import { KpiStrip } from "../components/map/KpiStrip";
import { LayerPanel } from "../components/map/LayerPanel";
import { LegendOverlay } from "../components/map/LegendOverlay";
import { Alert } from "../components/ui";
import { useNetworkStats } from "../hooks/useNetworkStats";

const MEDENINE_CENTER: LatLngTuple = [33.35, 10.5];
const DEFAULT_LAYER = "score_risque";

/** Landmarks of the governorate, shown as labels (reference points, not data). */
const MEDENINE_CITY: LatLngTuple = [33.3549, 10.5055];
const PLACES: { name: string; position: LatLngTuple }[] = [
  { name: "Beni Khedache", position: [33.2494, 10.2269] },
  { name: "Djerba", position: [33.8756, 10.8575] },
  { name: "Zarzis", position: [33.5037, 11.112] },
  { name: "Tataouine", position: [32.9297, 10.4518] },
];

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

const labelIcon = (className: string, html: string) =>
  L.divIcon({ className, html, iconSize: [0, 0], iconAnchor: [0, 0] });

const cityIcon = labelIcon("city-label", '<span class="city-tag"><i class="city-pin"></i>Médenine</span>');

/** One clickable label per road axis, like the axis names of a road map. */
function RouteLabels({ collection, onSelect }: { collection: SegmentCollection | null; onSelect: (code: string) => void }) {
  const points = useMemo(() => routeLabelPoints(collection), [collection]);
  return (
    <>
      {points.map(({ code, position }) => (
        <Marker
          key={code}
          position={position}
          icon={labelIcon("route-label", `<span class="route-tag">${escapeHtml(code)}</span>`)}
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

/** Zoom buttons and "recentre on the network" button, top left of the map. */
function MapControls({ onRecenter }: { onRecenter: () => void }) {
  const map = useMap();
  const box = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (box.current) {
      L.DomEvent.disableClickPropagation(box.current);
      L.DomEvent.disableScrollPropagation(box.current);
    }
  }, []);
  return (
    <div className="ck-controls" ref={box}>
      <button type="button" onClick={() => map.zoomIn()} aria-label="Zoom avant">
        <PlusIcon size={20} />
      </button>
      <button type="button" onClick={() => map.zoomOut()} aria-label="Zoom arrière">
        <MinusIcon size={20} />
      </button>
      <button type="button" onClick={onRecenter} aria-label="Recentrer sur le réseau">
        <CrosshairIcon size={20} />
      </button>
    </div>
  );
}

export function MapPage() {
  const { hasRole } = useAuth();
  const isStaff = hasRole("admin", "responsable");
  const stats = useNetworkStats(isStaff);

  const [layers, setLayers] = useState<Layer[]>([]);
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [layerId, setLayerId] = useState(DEFAULT_LAYER);
  const [route, setRoute] = useState("");
  const [classe, setClasse] = useState<number | "">("");
  const [minLevel, setMinLevel] = useState<number | "">("");
  const [visibleOnly, setVisibleOnly] = useState(false);
  const [bbox, setBbox] = useState<string | null>(null);

  const [collection, setCollection] = useState<SegmentCollection | null>(null);
  const [dataVersion, setDataVersion] = useState(0);
  const [fitToken, setFitToken] = useState(0);
  const [selected, setSelected] = useState<Selection | null>(null);
  const [detailsOpen, setDetailsOpen] = useState(true);

  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const requestId = useRef(0);
  const shouldFit = useRef(true);
  const selectedIdRef = useRef<number | null>(null);
  selectedIdRef.current = selected?.props.id ?? null;

  const layer = layers.find((item) => item.id === layerId) ?? null;
  const scoreLegend = layers.find((item) => item.id === DEFAULT_LAYER)?.legend ?? [];
  const bboxFilter = visibleOnly ? bbox : null;

  // "Niveau de risque" keeps the segments of a class at or above the chosen one.
  const shown = useMemo<SegmentCollection | null>(() => {
    if (!collection || minLevel === "") return collection;
    const features = collection.features.filter((feature) => {
      const value = (feature.properties as SegmentProps).classe;
      return typeof value === "number" && value >= minLevel;
    });
    return { ...collection, features } as SegmentCollection;
  }, [collection, minLevel]);
  const segmentCount = shown?.features.length ?? 0;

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

  // Segments are reloaded whenever the layer or a server-side filter changes.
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
      click: () => {
        setSelected({ props, positions: geometryToLatLngs(feature.geometry) });
        setDetailsOpen(true);
      },
    });
  }, []);

  function changeLayer(id: string) {
    setLayerId(id);
    setClasse(""); // class numbers belong to one layer's legend
    setMinLevel("");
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
    setMinLevel("");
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
    <div className="ck">
      <aside className="ck-left" aria-label="Couches et filtres">
        {layers.length > 0 && layer ? (
          <>
            <LayerPanel layers={layers} value={layerId} onChange={changeLayer} />
            <FilterPanel
              routes={routes}
              layer={layer}
              route={route}
              classe={classe}
              minLevel={minLevel}
              visibleOnly={visibleOnly}
              exporting={exporting}
              canExport={isStaff}
              onRouteChange={changeRoute}
              onClasseChange={setClasse}
              onMinLevelChange={setMinLevel}
              onVisibleOnlyChange={setVisibleOnly}
              onReset={resetFilters}
              onExport={exportCsv}
            />
          </>
        ) : (
          !error && (
            <div aria-busy="true" aria-label="Chargement des couches">
              <div className="skeleton" style={{ height: "17em" }} />
              <div className="skeleton" style={{ height: "19em", marginTop: ".7em" }} />
            </div>
          )
        )}
      </aside>

      <section className="ck-center" aria-label="Carte">
        <div className="ck-title">
          <span className="ck-title-icon" aria-hidden="true">
            <ShieldCheckIcon size={30} />
          </span>
          <h1>Analyse du risque – Volet infrastructure du Système Sûr</h1>
        </div>

        {error && <Alert variant="error">{error}</Alert>}

        <div className="ck-map">
          <div className="ck-frame">
          <MapContainer center={MEDENINE_CENTER} zoom={9} scrollWheelZoom zoomControl={false} attributionControl={false}>
            <TileLayer
              className="tiles-satellite"
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
              maxNativeZoom={18}
              maxZoom={19}
            />
            <ScaleControl position="bottomright" imperial={false} />
            {shown && (
              <>
                <GeoJSON
                  key={`glow-${dataVersion}-${minLevel}`}
                  data={shown as unknown as GeoJsonObject}
                  style={glowStyle}
                  interactive={false}
                />
                <GeoJSON
                  key={`casing-${dataVersion}-${minLevel}`}
                  data={shown as unknown as GeoJsonObject}
                  style={casingStyle}
                  interactive={false}
                />
                <GeoJSON
                  key={`line-${dataVersion}-${minLevel}`}
                  data={shown as unknown as GeoJsonObject}
                  style={styleFeature}
                  onEachFeature={onEachFeature}
                />
                <RouteLabels collection={shown} onSelect={changeRoute} />
              </>
            )}
            {PLACES.map((place) => (
              <Marker
                key={place.name}
                position={place.position}
                icon={labelIcon("place-label", `<span class="place-tag">${escapeHtml(place.name)}</span>`)}
                interactive={false}
                keyboard={false}
              />
            ))}
            <Marker position={MEDENINE_CITY} icon={cityIcon} interactive={false} keyboard={false} />
            <MapControls onRecenter={() => setFitToken((token) => token + 1)} />
            <FitBounds collection={shown} token={fitToken} />
            <BoundsReporter onChange={setBbox} />
          </MapContainer>

          <p className="ck-status" role="status">
            {loading ? (
              <>
                <span className="spinner" aria-hidden="true" /> Chargement des segments
              </>
            ) : shown ? (
              segmentCount === 0 ? (
                "Aucun segment ne correspond à ces filtres"
              ) : (
                `${segmentCount} segment${segmentCount > 1 ? "s" : ""} affiché${segmentCount > 1 ? "s" : ""}`
              )
            ) : null}
          </p>

          {layer && <LegendOverlay layer={layer} />}
          <span className="ck-credit">Imagerie © Esri, Maxar, Earthstar Geographics</span>
          </div>

          {detailsOpen && (
            <DetailsPanel
              segment={selected?.props ?? null}
              positions={selected?.positions ?? []}
              isStaff={isStaff}
              scoreLegend={scoreLegend}
              onClose={() => {
                setSelected(null);
                setDetailsOpen(false);
              }}
            />
          )}
        </div>

        <KpiStrip
          axes={routes.length > 0 ? routes.length : null}
          segments={stats.segments}
          reports={stats.reports}
          share3Stars={stats.share3Stars}
          showReports={isStaff}
        />
      </section>
    </div>
  );
}
