import type { Layer } from "../../api/types";

interface LayerSelectorProps {
  layers: Layer[];
  value: string;
  onChange: (layerId: string) => void;
}

/** One selectable option per layer returned by GET /layers. */
export function LayerSelector({ layers, value, onChange }: LayerSelectorProps) {
  return (
    <fieldset className="side-section">
      <legend>Couche affichée</legend>
      <div className="layer-options">
        {layers.map((layer) => (
          <label key={layer.id} className={layer.id === value ? "layer-option is-active" : "layer-option"}>
            <input
              type="radio"
              name="layer"
              value={layer.id}
              checked={layer.id === value}
              onChange={() => onChange(layer.id)}
            />
            <span>{layer.nom}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}
