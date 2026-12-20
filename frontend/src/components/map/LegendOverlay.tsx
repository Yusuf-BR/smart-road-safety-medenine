import type { Layer } from "../../api/types";
import { NO_DATA_COLOR } from "./colors";

/**
 * Legend on the map. Colours and wording come from the API (CR-04), and the
 * usage message of the layer keeps the two risk layers apart (CR-06).
 */
export function LegendOverlay({ layer }: { layer: Layer }) {
  return (
    <section className="ck-legend" aria-label="Légende">
      <h2>{layer.id === "score_risque" ? "Légende du risque" : `Légende : ${layer.nom}`}</h2>
      <ul>
        {layer.legend.map((item) => (
          <li key={item.classe_index} title={item.meaning}>
            <span className="dot" style={{ background: item.color }} aria-hidden="true" />
            {item.label}
          </li>
        ))}
        <li title="Aucune valeur pour ce segment">
          <span className="dot" style={{ background: NO_DATA_COLOR }} aria-hidden="true" />
          Non calculé
        </li>
      </ul>
      <p>{layer.message_usage}</p>
    </section>
  );
}
