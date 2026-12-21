import "../styles/home.css";
import type { ComponentType } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { HomeFooter } from "../components/home/HomeFooter";
import { HomeHeader } from "../components/home/HomeHeader";
import {
  ArrowRightIcon,
  HelmetIcon,
  HighwayIcon,
  LightbulbIcon,
  MapFoldIcon,
  MegaphoneIcon,
  PedestrianIcon,
  PinIcon,
  RoadIcon,
  SeatbeltIcon,
  ShieldCheckIcon,
  TrendingIcon,
  UsersIcon,
  WarningIcon,
} from "../components/icons";
import ceintureImg from "../assets/ceinture.jpg";
import casqueImg from "../assets/casque.jpg";
import pietonsImg from "../assets/pietons.jpg";
import { useNetworkStats } from "../hooks/useNetworkStats";

/**
 * Figures of the demo data set, shown to visitors: the API needs a session to
 * give live figures. Once logged in, the page shows the real ones.
 */
const PUBLIC_FIGURES = { segments: 641, axes: 6 };

const number = new Intl.NumberFormat("fr-FR");

interface AwarenessCard {
  slug: string;
  lines: [string, string];
  accentSecondLine: boolean;
  icon: ComponentType<{ size?: number }>;
  photo: string;
}

const AWARENESS: AwarenessCard[] = [
  { slug: "ceinture", lines: ["La ceinture de sécurité", "sauve des vies"], accentSecondLine: false, icon: SeatbeltIcon, photo: ceintureImg },
  { slug: "casque", lines: ["Le casque,", "un réflexe vital"], accentSecondLine: true, icon: HelmetIcon, photo: casqueImg },
  { slug: "pietons", lines: ["Respecter les", "passages piétons"], accentSecondLine: true, icon: PedestrianIcon, photo: pietonsImg },
];

interface Feature {
  lines: [string, string];
  icon: ComponentType<{ size?: number }>;
  to: string;
  /** The map is the only finished page: visitors reach it through the sign-in page. */
  isMap?: boolean;
}

const FEATURES: Feature[] = [
  { lines: ["Cartographie", "des routes"], icon: MapFoldIcon, to: "/", isMap: true },
  { lines: ["Analyse", "des risques"], icon: ShieldCheckIcon, to: "/bientot/analyse" },
  { lines: ["Signalements", "citoyens"], icon: MegaphoneIcon, to: "/bientot/signalements" },
  { lines: ["Recommandations", "de sécurité"], icon: LightbulbIcon, to: "/bientot/recommandations" },
  { lines: ["Suivi des", "interventions"], icon: TrendingIcon, to: "/bientot/interventions" },
];

function Arrow() {
  return (
    <span className="home-arrow" aria-hidden="true">
      <ArrowRightIcon size={16} />
    </span>
  );
}

/** Landing page, open to everyone. */
export function Home() {
  const { user, hasRole } = useAuth();
  const isStaff = hasRole("admin", "responsable");
  const live = useNetworkStats(isStaff, user !== null);

  const segments = user ? live.segments : PUBLIC_FIGURES.segments;
  const axes = user ? live.axes : PUBLIC_FIGURES.axes;
  const reports = user && isStaff ? live.reports : null;

  // Visitors who ask for the map go through the sign-in page first.
  const mapLink = user ? { to: "/" } : { to: "/login", state: { from: "/" } };
  const show = (value: number | null) => (value === null ? "—" : number.format(value));

  return (
    <div className="home">
      <a href="#accueil-contenu" className="skip-link">
        Aller au contenu
      </a>
      <HomeHeader />

      <main id="accueil-contenu" tabIndex={-1}>
        <section className="home-hero" aria-labelledby="home-title">
          <div className="home-hero-text">
            <h1 id="home-title">
              Ensemble, rendons
              <br />
              nos routes{" "}
              <span className="home-accent">
                plus sûres.
                <svg className="home-brush" viewBox="0 0 300 14" aria-hidden="true" focusable="false" preserveAspectRatio="none">
                  <path d="M3 10C70 3 170 2 297 7" stroke="#f59a1c" strokeWidth="5" fill="none" strokeLinecap="round" />
                </svg>
              </span>
            </h1>
            <p>
              Une plateforme intelligente pour comprendre les risques routiers, identifier les zones dangereuses et agir
              pour sauver des vies à Médenine.
            </p>
            <div className="home-cta">
              <Link {...mapLink} className="home-button home-button-cyan">
                <PinIcon size={20} />
                <span>Explorer la carte interactive</span>
                <ArrowRightIcon size={16} />
              </Link>
              <Link to="/bientot/signalements" className="home-button home-button-orange">
                <WarningIcon size={20} />
                <span>Signaler un danger</span>
                <ArrowRightIcon size={16} />
              </Link>
            </div>
          </div>
        </section>

        <section className="home-cards" aria-label="Conseils de prévention">
          {AWARENESS.map((card) => {
            const Icon = card.icon;
            return (
              <Link key={card.slug} to={`/bientot/${card.slug}`} className="home-card">
                <span className="home-card-photo" style={{ backgroundImage: `url(${card.photo})` }} aria-hidden="true" />
                <span className="home-card-badge" aria-hidden="true">
                  <Icon size={30} />
                </span>
                <span className="home-card-title">
                  {card.lines[0]}
                  <br />
                  <span className={card.accentSecondLine ? "home-accent-text" : undefined}>{card.lines[1]}</span>
                </span>
                <Arrow />
              </Link>
            );
          })}
        </section>

        <p className="home-alert">
          <span className="home-alert-icon" aria-hidden="true">
            <WarningIcon size={44} />
          </span>
          <span>
            Une seconde d'inattention peut changer une vie. <strong>Sur la route, chaque geste compte.</strong>
          </span>
        </p>

        <section className="home-platform" aria-labelledby="home-platform-title">
          <div className="home-platform-intro">
            <p>Notre plateforme</p>
            <h2 id="home-platform-title">
              Un outil complet
              <br />
              pour une route plus sûre
            </h2>
          </div>
          {FEATURES.map((feature) => {
            const Icon = feature.icon;
            const target = feature.isMap && !user ? { to: "/login", state: { from: "/" } } : { to: feature.to };
            return (
              <Link key={feature.lines.join(" ")} {...target} className="home-feature">
                <span className="home-feature-icon" aria-hidden="true">
                  <Icon size={40} />
                </span>
                <span>
                  {feature.lines[0]}
                  <br />
                  {feature.lines[1]}
                </span>
                <Arrow />
              </Link>
            );
          })}
        </section>

        <section className="home-stats" aria-label="Chiffres clés">
          <div className="home-stat">
            <span className="home-stat-icon" aria-hidden="true">
              <RoadIcon size={38} />
            </span>
            <p>
              <strong>+ {show(segments)}</strong>
              <span>Segments routiers analysés</span>
            </p>
          </div>
          <span className="home-stat-sep" aria-hidden="true" />
          <div className="home-stat">
            <span className="home-stat-icon" aria-hidden="true">
              <HighwayIcon size={38} />
            </span>
            <p>
              <strong>+ {show(axes)}</strong>
              <span>Axes routiers couverts</span>
            </p>
          </div>
          {reports !== null && (
            <>
              <span className="home-stat-sep" aria-hidden="true" />
              <div className="home-stat">
                <span className="home-stat-icon" aria-hidden="true">
                  <UsersIcon size={38} />
                </span>
                <p>
                  <strong>+ {show(reports)}</strong>
                  <span>Signalements citoyens</span>
                </p>
              </div>
            </>
          )}
          <p className="home-stat-badge">
            <ShieldCheckIcon size={34} />
            <span>
              Ensemble pour des routes
              <br />
              plus sûres à Médenine
              <svg className="home-brush home-brush--small" viewBox="0 0 200 10" aria-hidden="true" focusable="false" preserveAspectRatio="none">
                <path d="M3 7C50 2 120 2 197 5" stroke="#f59a1c" strokeWidth="3.5" fill="none" strokeLinecap="round" />
              </svg>
            </span>
          </p>
        </section>
      </main>

      <HomeFooter />
    </div>
  );
}
