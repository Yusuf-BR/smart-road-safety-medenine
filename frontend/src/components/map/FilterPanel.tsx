import type { Layer, RouteItem } from "../../api/types";
import { DownloadIcon, FilterIcon, RefreshIcon } from "../icons";

interface FilterPanelProps {
  routes: RouteItem[];
  layer: Layer;
  route: string;
  classe: number | "";
  minLevel: number | "";
  visibleOnly: boolean;
  exporting: boolean;
  canExport: boolean;
  onRouteChange: (route: string) => void;
  onClasseChange: (classe: number | "") => void;
  onMinLevelChange: (level: number | "") => void;
  onVisibleOnlyChange: (value: boolean) => void;
  onReset: () => void;
  onExport: () => void;
}

const toNumber = (value: string): number | "" => (value === "" ? "" : Number(value));

/** Filters of the map: axis, class, minimum level and geographic zone. */
export function FilterPanel(props: FilterPanelProps) {
  const { routes, layer, route, classe, minLevel, visibleOnly } = props;
  const hasFilter = route !== "" || classe !== "" || minLevel !== "" || visibleOnly;
  const levels = layer.legend.slice(1); // "et plus" makes no sense for the lowest class

  return (
    <section className="ck-panel" aria-label="Filtres">
      <h2 className="ck-panel-title">
        <FilterIcon size={22} />
        <span>Filtres</span>
      </h2>

      <div className="ck-field">
        <label htmlFor="f-route">Axe routier</label>
        <select id="f-route" value={route} onChange={(e) => props.onRouteChange(e.target.value)}>
          <option value="">Tous les axes</option>
          {routes.map((item) => (
            <option key={item.code} value={item.code}>
              {item.code}, {item.nom}
            </option>
          ))}
        </select>
      </div>

      <div className="ck-field">
        <label htmlFor="f-classe">Classe de risque</label>
        <select id="f-classe" value={classe} onChange={(e) => props.onClasseChange(toNumber(e.target.value))}>
          <option value="">Toutes les classes</option>
          {layer.legend.map((item) => (
            <option key={item.classe_index} value={item.classe_index}>
              {item.label}
            </option>
          ))}
        </select>
      </div>

      <div className="ck-field">
        <label htmlFor="f-niveau">Niveau de risque</label>
        <select id="f-niveau" value={minLevel} onChange={(e) => props.onMinLevelChange(toNumber(e.target.value))}>
          <option value="">Tous les niveaux</option>
          {levels.map((item) => (
            <option key={item.classe_index} value={item.classe_index}>
              {item.label} et plus
            </option>
          ))}
        </select>
      </div>

      <div className="ck-field">
        <label htmlFor="f-zone">Zone géographique</label>
        <select id="f-zone" value={visibleOnly ? "visible" : ""} onChange={(e) => props.onVisibleOnlyChange(e.target.value === "visible")}>
          <option value="">Toutes les zones</option>
          <option value="visible">Zone visible de la carte</option>
        </select>
      </div>

      <button type="button" className="ck-button" onClick={props.onReset} disabled={!hasFilter}>
        <RefreshIcon size={18} /> Réinitialiser
      </button>
      {props.canExport && (
        <button type="button" className="ck-button ck-button-quiet" onClick={props.onExport} disabled={props.exporting}>
          {props.exporting ? <span className="spinner" aria-hidden="true" /> : <DownloadIcon size={18} />} Exporter en CSV
        </button>
      )}
    </section>
  );
}
