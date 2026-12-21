import { useId } from "react";
import type { Layer } from "../../api/types";

interface ScoreGaugeProps {
  /** Score out of 100. Null for a citizen: only the class is shown. */
  value: number | null;
  classIndex: number | null;
  classLabel: string;
  legend: Layer["legend"];
}

const CX = 100;
const CY = 100;
const R = 78;
const START = 145;
const SWEEP = 250;

function polar(angle: number): [number, number] {
  const radians = (angle * Math.PI) / 180;
  return [CX + R * Math.cos(radians), CY + R * Math.sin(radians)];
}

function arc(from: number, to: number): string {
  const [x1, y1] = polar(from);
  const [x2, y2] = polar(to);
  return `M${x1.toFixed(2)} ${y1.toFixed(2)} A${R} ${R} 0 ${to - from > 180 ? 1 : 0} 1 ${x2.toFixed(2)} ${y2.toFixed(2)}`;
}

/** Round gauge of the global score. Colours come from the legend of the score layer (CR-04). */
export function ScoreGauge({ value, classIndex, classLabel, legend }: ScoreGaugeProps) {
  const id = useId();
  const classes = [...legend].sort((a, b) => a.classe_index - b.classe_index);
  const fraction = value === null ? 0 : Math.min(1, Math.max(0.015, value / 100));
  const bandSweep = SWEEP / Math.max(1, classes.length);

  return (
    <div className="gauge">
      <svg viewBox="0 0 200 160" aria-hidden="true" focusable="false">
        <defs>
          <linearGradient id={`${id}-fill`} x1="0" y1="0" x2="1" y2="0">
            {classes.map((item, index) => (
              <stop key={item.classe_index} offset={`${(index / Math.max(1, classes.length - 1)) * 100}%`} stopColor={item.color} />
            ))}
          </linearGradient>
        </defs>
        {value !== null ? (
          <>
            <path d={arc(START, START + SWEEP)} className="gauge-track" />
            <path d={arc(START, START + SWEEP * fraction)} className="gauge-fill" stroke={`url(#${id}-fill)`} />
          </>
        ) : (
          classes.map((item, index) => (
            <path
              key={item.classe_index}
              d={arc(START + index * bandSweep + 2, START + (index + 1) * bandSweep - 2)}
              className="gauge-band"
              stroke={item.color}
              opacity={item.classe_index === classIndex ? 1 : 0.28}
            />
          ))
        )}
      </svg>
      <div className="gauge-center">
        {value !== null ? (
          <>
            <strong>{value}</strong>
            <span>/ 100</span>
          </>
        ) : (
          <strong className="gauge-class">{classLabel}</strong>
        )}
      </div>
    </div>
  );
}
