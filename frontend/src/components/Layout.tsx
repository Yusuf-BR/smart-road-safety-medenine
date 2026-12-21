import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { ShieldMark } from "./brand";
import { HomeIcon, InfoIcon, PinIcon, UserIcon, UserPlusIcon } from "./icons";

/** Shown under the header of the public pages (before login the API text is not reachable). */
const DEFAULT_BANNER = "Cette plateforme couvre le volet infrastructure du Système Sûr.";

const AUTH_PATHS = ["/login", "/register"];

/**
 * Frame of the pages open to everyone: sign-in, sign-up and the information pages.
 * After login, AppShell takes over.
 */
export function Layout() {
  const location = useLocation();
  const isAuthPage = AUTH_PATHS.includes(location.pathname);

  return (
    <div className="site">
      <a href="#contenu" className="skip-link">
        Aller au contenu
      </a>
      <header className="site-header">
        <div className="site-bar">
          <div className="brand-group">
            <Link to="/accueil" className="brand" aria-label="Smart Road Safety, Médenine : accueil">
              <ShieldMark size={44} />
              <span className="brand-text">
                <strong>SMART ROAD SAFETY</strong>
                <small>— MÉDENINE —</small>
              </span>
            </Link>
            <span className="brand-sep" aria-hidden="true" />
            <span className="brand-partner">
              <span className="partner-chip">
                <img
                  src="/logo-onsr-vert.png"
                  alt="Observatoire national de la sécurité routière"
                  height={40}
                  className="partner-logo"
                />
              </span>
            </span>
          </div>
                    <nav className="site-nav" aria-label="Navigation principale">
            <NavLink to="/accueil" className="nav-link">
              <HomeIcon size={20} />
              <span>Accueil</span>
            </NavLink>
            <Link to="/login" state={{ from: "/" }} className="nav-link">
              <PinIcon size={20} />
              <span>Carte</span>
            </Link>
            <NavLink to="/a-propos" className="nav-link">
              <InfoIcon size={20} />
              <span>À propos</span>
            </NavLink>
            {location.pathname === "/login" ? (
              <Link to="/register" className="btn-outline-light">
                <UserPlusIcon size={18} />
                <span>Créer un compte</span>
              </Link>
            ) : (
              <Link to="/login" className="btn-outline-light">
                <UserIcon size={18} />
                <span>Se connecter</span>
              </Link>
            )}
          </nav>
        </div>
        <p className="scope-bar" role="note">
          <InfoIcon size={16} />
          <span>{DEFAULT_BANNER}</span>
        </p>
      </header>
      <main id="contenu" tabIndex={-1} className={isAuthPage ? "site-main site-main--auth" : "site-main"}>
        <Outlet />
      </main>
      {!isAuthPage && (
        <footer className="site-footer">
          <p>
            Smart Road Safety, Médenine. Plateforme d'aide à la décision pour la sécurité routière, volet
            infrastructure, référentiel iRAP / ONSR 2022.
          </p>
        </footer>
      )}
    </div>
  );
}
