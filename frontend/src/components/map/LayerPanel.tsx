import { useState } from "react";
import type { ComponentType } from "react";
import type { Layer } from "../../api/types";
import {
  BarChartIcon,
  CheckIcon,
  ChevronDownIcon,
  ChevronUpIcon,
  ConeIcon,
  LayersIcon,
  PinIcon,
  SpeedIcon,
  StarIcon,
  TrophyIcon,
  WarningIcon,
} from "../icons";

interface LayerPanelProps {
  layers: Layer[];
  value: string;
  onChange: (layerId: string) => void;
}

const LAYER_ICONS: Record<string, { icon: ComponentType<{ size?: number }>; color: string }> = {
  etoiles_occupant: { icon: StarIcon, color: "#ffc933" },
  densite_risque: { icon: BarChartIcon, color: "#2aa7ff" },
  risque_collectif: { icon: WarningIcon, color: "#ff9f1a" },
  vitesse_v85: { icon: SpeedIcon, color: "#dbe7f5" },
  score_risque: { icon: TrophyIcon, color: "#ffc933" },
  signalements: { icon: PinIcon, color: "#ff5252" },
  interventions: { icon: ConeIcon, color: "#ff8a1f" },
};

/**
 * "Couches d'affichage". One layer at a time: each layer colours the same
 * segments in its own way, and the two risk layers must stay apart (CR-06).
 */
export function LayerPanel({ layers, value, onChange }: LayerPanelProps) {
  const [open, setOpen] = useState(true);

  return (
    <section className="ck-panel" aria-label="Couches d'affichage">
      <h2 className="ck-panel-title">
        <LayersIcon size={22} />
        <span>Couches d'affichage</span>
        <button
          type="button"
          className="ck-fold"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-label={open ? "Replier les couches" : "Déplier les couches"}
        >
          {open ? <ChevronUpIcon size={18} /> : <ChevronDownIcon size={18} />}
        </button>
      </h2>
      {open && (
        <ul className="ck-layers" aria-label="Couche affichée">
          {layers.map((layer) => {
            const meta = LAYER_ICONS[layer.id];
            const Icon = meta?.icon ?? LayersIcon;
            const active = layer.id === value;
            return (
              <li key={layer.id}>
                <label className={active ? "ck-layer is-active" : "ck-layer"}>
                  <input type="radio" name="layer" value={layer.id} checked={active} onChange={() => onChange(layer.id)} />
                  <span className="ck-check" aria-hidden="true">
                    {active && <CheckIcon size={14} />}
                  </span>
                  <span className="ck-layer-icon" style={{ color: meta?.color }} aria-hidden="true">
                    <Icon size={22} />
                  </span>
                  <span>{layer.nom}</span>
                </label>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
