import type { Layer, RouteItem } from "../../api/types";

interface MapFiltersProps {
  routes: RouteItem[];
  layer: Layer;
  route: string;
  classe: number | "";
  visibleOnly: boolean;
  onRouteChange: (route: string) => void;
  onClasseChange: (classe: number | "") => void;
  onVisibleOnlyChange: (value: boolean) => void;
  onReset: () => void;
}

/** Filters of the map: road axis, class of the active layer, visible area (bbox). */
export function MapFilters(props: MapFiltersProps) {
  const { routes, layer, route, classe, visibleOnly } = props;
  const hasFilter = route !== "" || classe !== "" || visibleOnly;

  return (
    <section className="side-section" aria-label="Filtres">
      <h2>Filtres</h2>
      <div className="field">
        <label htmlFor="filter-route">Axe routier</label>
        <select
          id="filter-route"
          className="input"
          value={route}
          onChange={(e) => props.onRouteChange(e.target.value)}
        >
          <option value="">Tous les axes</option>
          {routes.map((item) => (
            <option key={item.code} value={item.code}>
              {item.code}, {item.nom}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="filter-classe">Classe</label>
        <select
          id="filter-classe"
          className="input"
          value={classe}
          onChange={(e) => props.onClasseChange(e.target.value === "" ? "" : Number(e.target.value))}
        >
          <option value="">Toutes les classes</option>
          {layer.legend.map((item) => (
            <option key={item.classe_index} value={item.classe_index}>
              {item.label}
            </option>
          ))}
        </select>
      </div>
      <label className="check-row">
        <input
          type="checkbox"
          checked={visibleOnly}
          onChange={(e) => props.onVisibleOnlyChange(e.target.checked)}
        />
        <span>Seulement la zone visible de la carte</span>
      </label>
      <button type="button" className="btn btn-secondary btn-sm" onClick={props.onReset} disabled={!hasFilter}>
        Réinitialiser les filtres
      </button>
    </section>
  );
}
