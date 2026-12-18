import type { Layer } from "../../api/types";

interface LayerSelectorProps {
  layers: Layer[];
  value: string;
  onChange: (layerId: string) => void;
}

/** One radio button per layer returned by GET /layers. */
export function LayerSelector({ layers, value, onChange }: LayerSelectorProps) {
  return (
    <fieldset className="map-panel">
      <legend>Couche affichée</legend>
      {layers.map((layer) => (
        <label key={layer.id} className="radio-row">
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
    </fieldset>
  );
}
