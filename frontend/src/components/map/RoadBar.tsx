import { NO_DATA_COLOR } from "./Legend";

interface RoadBarProps {
  color: string | null | undefined;
  lengthM: number;
}

/**
 * A strip of road with its centre line, painted in the class colour of the
 * segment, and a dimension line with the length underneath.
 */
export function RoadBar({ color, lengthM }: RoadBarProps) {
  return (
    <figure className="road-bar">
      <div className="road-strip" style={{ background: color ?? NO_DATA_COLOR }} role="presentation">
        <span className="road-centre" />
      </div>
      <div className="road-dim" aria-hidden="true">
        <span />
        <strong>{Math.round(lengthM)} m</strong>
        <span />
      </div>
      <figcaption className="sr-only">Longueur du segment : {Math.round(lengthM)} mètres</figcaption>
    </figure>
  );
}
