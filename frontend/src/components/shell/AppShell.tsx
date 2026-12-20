import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import "../../styles/cockpit.css";
import { useAuth } from "../../auth/AuthContext";
import { ROLE_LABELS } from "../../auth/roles";
import { useMethodology } from "../../hooks/useMethodology";
import { ChevronDownIcon, InfoIcon, LogOutIcon, MegaphoneIcon, PinIcon, ShieldCheckIcon, UserIcon, HomeIcon, RoadIcon } from "../icons";
import { initials } from "../ui";
import { AlertsBell } from "./AlertsBell";
import { NAV_ITEMS } from "./nav";
import { Skyline } from "./Skyline";

const DISABLED_HINT = "Bientôt disponible";

function UserMenu() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent | KeyboardEvent) => {
      if (event instanceof KeyboardEvent) {
        if (event.key === "Escape") setOpen(false);
      } else if (box.current && !box.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  if (!user) return null;
  return (
    <div className="user-menu" ref={box}>
      <button type="button" className="user-menu-button" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        <span className="avatar" aria-hidden="true">
          {initials(user.nom)}
        </span>
        <span className="user-menu-name">{user.nom}</span>
        <ChevronDownIcon size={16} />
      </button>
      {open && (
        <div className="user-menu-popover">
          <p>
            {user.email}
            <small>{ROLE_LABELS[user.role]}</small>
          </p>
          <Link to="/profile" onClick={() => setOpen(false)}>
            <UserIcon size={16} /> Mon profil
          </Link>
          <button type="button" onClick={logout}>
            <LogOutIcon size={16} /> Se déconnecter
          </button>
        </div>
      )}
    </div>
  );
}

/**
 * Frame of every page for a logged-in person: left menu, top tabs, content and
 * the footer bar with the CR-03 mention and the CR-10 banner.
 */
export function AppShell() {
  const { user } = useAuth();
  const location = useLocation();
  const methodology = useMethodology();
  const isMap = location.pathname === "/";

  return (
    <div className="shell">
      <a href="#contenu" className="skip-link">
        Aller au contenu
      </a>

      <aside className="shell-side">
        <div className="side-brand">
          <div className="side-logo">
            <img src="/logo-onsr-vert.png" alt="Observatoire national de la sécurité routière" />
          </div>
          <p>
            SMART ROAD SAFETY
            <br />– MÉDENINE
          </p>
        </div>
        <nav aria-label="Menu principal">
          <ul className="side-nav">
            {NAV_ITEMS.filter((item) => user && item.roles.includes(user.role)).map((item) => {
              const Icon = item.icon;
              return (
                <li key={item.label}>
                  {item.to ? (
                    <NavLink to={item.to} end className="side-link">
                      <Icon size={22} />
                      <span>{item.label}</span>
                    </NavLink>
                  ) : (
                    <span className="side-link is-disabled" aria-disabled="true" title={DISABLED_HINT}>
                      <Icon size={22} />
                      <span>{item.label}</span>
                    </span>
                  )}
                </li>
              );
            })}
          </ul>
        </nav>
        <img src="/ksar-medenine.jpg" alt="" className="side-photo" />
      </aside>

      <div className="shell-main">
        <header className="shell-top">
          <nav className="tabs" aria-label="Navigation principale">
            <Link to="/accueil" className="tab">
              <HomeIcon size={22} />
              <span>Accueil</span>
            </Link>
            <NavLink to="/" end className="tab">
              <PinIcon size={22} />
              <span>Carte interactive</span>
            </NavLink>
            <span className="tab is-disabled" aria-disabled="true" title={DISABLED_HINT}>
              <RoadIcon size={22} />
              <span>Risques routiers</span>
            </span>
            <span className="tab is-disabled" aria-disabled="true" title={DISABLED_HINT}>
              <MegaphoneIcon size={22} />
              <span>Signalements</span>
            </span>
            <NavLink to="/a-propos" className="tab">
              <InfoIcon size={22} />
              <span>À propos</span>
            </NavLink>
          </nav>
          <div className="top-right">
            <AlertsBell />
            <UserMenu />
          </div>
        </header>

        <main id="contenu" tabIndex={-1} className={isMap ? "shell-content" : "shell-content shell-paper"}>
          <Outlet />
        </main>
      </div>

      <footer className="shell-foot">
        <span className="foot-icon" aria-hidden="true">
          <InfoIcon size={26} />
        </span>
        <span className="foot-sep" aria-hidden="true" />
        {methodology && (
          <p>
            Le score est un <mark>{methodology.mention}</mark>.
          </p>
        )}
        {methodology && (
          <p className="foot-scope">
            <ShieldCheckIcon size={16} /> {methodology.bandeau_infrastructure}
          </p>
        )}
        <Skyline />
      </footer>
    </div>
  );
}
