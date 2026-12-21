import "../../styles/fiche.css";
import { NavLink, Outlet } from "react-router-dom";
import logoUrl from "../../assets/logo.webp";
import { useAuth } from "../../auth/AuthContext";
import { useMethodology } from "../../hooks/useMethodology";
import { ShieldMark } from "../brand";
import { BarChartIcon, BellIcon, CogIcon, FileTextIcon, InfoIcon, PinIcon } from "../icons";
import { Skyline } from "../shell/Skyline";
import { UserMenu } from "../shell/UserMenu";

const SOON = "Bientôt disponible";

/**
 * Frame of the segment sheet: brand and logos, top tabs, content, and the footer
 * bar with the CR-03 mention (wording from the API).
 */
export function FicheShell() {
  const { hasRole } = useAuth();
  const methodology = useMethodology();

  return (
    <div className="fiche">
      <a href="#contenu" className="skip-link">
        Aller au contenu
      </a>

      <header className="fiche-top">
        <div className="fiche-brand">
          <ShieldMark size={46} />
          <p>
            <strong>SMART ROAD SAFETY</strong>
            <span>— MÉDENINE —</span>
          </p>
          <span className="fiche-brand-sep" aria-hidden="true" />
          <img src={logoUrl} alt="Logo de l'Observatoire national de la sécurité routière" className="fiche-logo" />
        </div>

        <nav className="fiche-tabs" aria-label="Navigation principale">
          <span className="ftab is-current" aria-current="page">
            <BarChartIcon size={20} />
            <span>Analyse</span>
          </span>
          <span className="ftab is-disabled" aria-disabled="true" title={SOON}>
            <BellIcon size={20} />
            <span>Signalements</span>
          </span>
          <NavLink to="/" end className="ftab">
            <PinIcon size={20} />
            <span>Carte</span>
          </NavLink>
          {hasRole("admin", "responsable") && (
            <span className="ftab is-disabled" aria-disabled="true" title={SOON}>
              <FileTextIcon size={20} />
              <span>Rapports</span>
            </span>
          )}
          {hasRole("admin") && (
            <span className="ftab is-disabled" aria-disabled="true" title={SOON}>
              <CogIcon size={20} />
              <span>Administration</span>
            </span>
          )}
        </nav>

        <div className="fiche-user">
          <UserMenu />
        </div>
      </header>

      <main id="contenu" tabIndex={-1} className="fiche-main">
        <Outlet />
      </main>

      <footer className="fiche-foot">
        <span className="fiche-foot-icon" aria-hidden="true">
          <InfoIcon size={24} />
        </span>
        {methodology && (
          <p>{methodology.mention.charAt(0).toUpperCase() + methodology.mention.slice(1)}.</p>
        )}
        <Skyline />
      </footer>
    </div>
  );
}
