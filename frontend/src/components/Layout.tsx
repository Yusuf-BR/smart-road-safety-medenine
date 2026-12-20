import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { api } from "../api/generated-client";
import { useAuth } from "../auth/AuthContext";
import { ROLE_LABELS } from "../auth/roles";
import { ShieldMark } from "./brand";
import { InfoIcon, LogOutIcon, PinIcon, UserIcon, UserPlusIcon } from "./icons";
import { Badge, initials } from "./ui";

/** Shown while the API text is not available (for example before login). */
const DEFAULT_BANNER = "Cette plateforme couvre le volet infrastructure du Système Sûr.";

const AUTH_PATHS = ["/login", "/register"];

/**
 * Page frame: header, scope banner, page content and footer.
 * CR-10: the banner must stay visible on every page. Once logged in, its text
 * comes from GET /meta/methodology (that route needs a session).
 */
export function Layout() {
  const { user, logout } = useAuth();
  const location = useLocation();
  const [banner, setBanner] = useState(DEFAULT_BANNER);

  useEffect(() => {
    if (!user) {
      setBanner(DEFAULT_BANNER);
      return;
    }
    let active = true;
    api
      .GET("/meta/methodology")
      .then(({ data }) => {
        if (active && data) setBanner(data.bandeau_infrastructure);
      })
      .catch(() => {
        // Keep the default text if the API is unreachable.
      });
    return () => {
      active = false;
    };
  }, [user]);

  // The map needs the full width, the sign-in pages are full bleed;
  // other pages read better in a narrower column.
  const isAuthPage = AUTH_PATHS.includes(location.pathname);
  const wide = location.pathname === "/";
  const mainClass = isAuthPage ? "site-main site-main--auth" : wide ? "site-main site-main--wide" : "site-main";

  return (
    <div className={wide ? "site site--night" : "site"}>
      <a href="#contenu" className="skip-link">
        Aller au contenu
      </a>
      <header className="site-header">
        <div className="site-bar">
          <div className="brand-group">
            <Link to="/" className="brand" aria-label="Smart Road Safety, Médenine : accueil">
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
            <NavLink to="/" end className="nav-link">
              <PinIcon size={20} />
              <span>Carte</span>
            </NavLink>
            <NavLink to="/a-propos" className="nav-link">
              <InfoIcon size={20} />
              <span>À propos</span>
            </NavLink>
            {user ? (
              <>
                <NavLink to="/profile" className="nav-link">
                  <UserIcon size={20} />
                  <span>Profil</span>
                </NavLink>
                <span className="nav-sep" aria-hidden="true" />
                <div className="user-chip">
                  <span className="avatar avatar-sm" aria-hidden="true">
                    {initials(user.nom)}
                  </span>
                  <span className="user-chip-text">
                    <strong>{user.nom}</strong>
                    <Badge tone="accent">{ROLE_LABELS[user.role]}</Badge>
                  </span>
                </div>
                <button type="button" className="btn-outline-light" onClick={logout}>
                  <LogOutIcon size={18} />
                  <span>Se déconnecter</span>
                </button>
              </>
            ) : location.pathname === "/login" ? (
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
          <span>{banner}</span>
        </p>
      </header>
      <main id="contenu" tabIndex={-1} className={mainClass}>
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
