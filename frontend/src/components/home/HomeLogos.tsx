import "../../styles/home-logos.css";
import logoObservatory from "../../assets/logo.webp";
import { ShieldMark } from "../brand";

/** Project name and observatory logo side by side, placed directly on the page (no box behind them). */
export function HomeLogos({ onDark = false }: { onDark?: boolean }) {
  return (
    <span className={onDark ? "srs-lockup srs-lockup--foot" : "srs-lockup"}>
      <ShieldMark />
      <span className="srs-lockup-name">
        <strong>SMART ROAD SAFETY</strong>
        <em>— MÉDENINE —</em>
      </span>
      <span className="srs-lockup-sep" aria-hidden="true" />
      <img
        className="srs-lockup-obs"
        src={logoObservatory}
        alt="المرصد الوطني لسلامة المرور, Observatoire national de la sécurité routière"
      />
    </span>
  );
}
