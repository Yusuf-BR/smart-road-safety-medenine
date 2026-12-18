import { useEffect, useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";
import { api } from "../api/generated-client";
import { useAuth } from "../auth/AuthContext";
import { ROLE_LABELS } from "../auth/roles";

/** Shown while the API text is not available (for example before login). */
const DEFAULT_BANNER = "Cette plateforme couvre le volet infrastructure du Système Sûr.";

/**
 * Page frame: header with the scope banner, navigation, then the current page.
 * CR-10: the banner must stay visible on every page. Once logged in, its text
 * comes from GET /meta/methodology (that route needs a session).
 */
export function Layout() {
  const { user, logout } = useAuth();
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

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-bar">
          <Link to="/" className="app-title">
            Smart Road Safety — Médenine
          </Link>
          <nav className="app-nav" aria-label="Navigation principale">
            <NavLink to="/" end>
              Accueil
            </NavLink>
            {user ? (
              <>
                <NavLink to="/profile">Profil</NavLink>
                <span className="user-badge">
                  {user.nom} · {ROLE_LABELS[user.role]}
                </span>
                <button type="button" className="link-button" onClick={logout}>
                  Déconnexion
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login">Connexion</NavLink>
                <NavLink to="/register">Inscription</NavLink>
              </>
            )}
          </nav>
        </div>
        <p className="scope-banner" role="note">
          {banner}
        </p>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
