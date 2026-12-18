import type { Layer } from "../../api/types";

/** Neutral grey for segments without a value (class "non_calcule"). Not a risk class. */
export const NO_DATA_COLOR = "#9AA5B1";

/**
 * Legend of the active layer. Colours and wording come from the API (CR-04).
 * The usage message keeps the two risk layers apart (CR-06).
 */
export function Legend({ layer }: { layer: Layer }) {
  return (
    <section className="map-panel" aria-label="Légende">
      <h2>{layer.nom}</h2>
      <p>{layer.description}</p>
      <p className="usage-message" role="note">
        {layer.message_usage}
      </p>
      <ul className="legend-list">
        {layer.legend.map((item) => (
          <li key={item.classe_index}>
            <span className="swatch" style={{ background: item.color }} aria-hidden="true" />
            <span>
              <strong>{item.label}</strong>
              <br />
              <small>{item.meaning}</small>
            </span>
          </li>
        ))}
        <li>
          <span className="swatch" style={{ background: NO_DATA_COLOR }} aria-hidden="true" />
          <span>
            <strong>Non calculé</strong>
            <br />
            <small>Aucune valeur pour ce segment</small>
          </span>
        </li>
      </ul>
      {layer.source && (
        <p className="muted">
          Source : {layer.source.nom}
          {layer.source.demo ? " (données de démonstration)" : ""}
        </p>
      )}
    </section>
  );
}
