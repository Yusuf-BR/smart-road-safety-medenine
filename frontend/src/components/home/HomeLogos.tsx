import { ShieldMark } from "../brand";

/** The two logos of the platform, side by side: the project emblem and the observatory. */
export function HomeLogos({ onDark = false }: { onDark?: boolean }) {
  return (
    <span className={onDark ? "home-logos home-logos--dark" : "home-logos"}>
      <ShieldMark size={46} />
      <span className="home-logos-sep" aria-hidden="true" />
      <span className="home-logos-onsr">
        <img src="/logo-onsr-vert.png" alt="Observatoire national de la sécurité routière" height={44} />
      </span>
    </span>
  );
}
