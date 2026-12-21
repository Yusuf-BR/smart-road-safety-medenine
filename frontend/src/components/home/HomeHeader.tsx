import { useEffect, useRef, useState } from "react";
import type { ComponentType } from "react";
import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import { ChevronDownIcon, HomeIcon, InfoIcon, MegaphoneIcon, PinIcon, ShieldCheckIcon, UserIcon, WarningIcon } from "../icons";
import { HomeLogos } from "./HomeLogos";

interface MenuItem {
  label: string;
  to: string;
}

const RISK_MENU: MenuItem[] = [
  { label: "La ceinture de sécurité", to: "/bientot/ceinture" },
  { label: "Le casque", to: "/bientot/casque" },
  { label: "Les passages piétons", to: "/bientot/pietons" },
];

const ABOUT_MENU: MenuItem[] = [
  { label: "À propos", to: "/a-propos" },
  { label: "Conditions d'utilisation", to: "/conditions" },
  { label: "Politique de confidentialité", to: "/confidentialite" },
];

function Dropdown({ label, icon: Icon, items }: { label: string; icon: ComponentType<{ size?: number }>; items: MenuItem[] }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const onDown = (event: MouseEvent) => {
      if (box.current && !box.current.contains(event.target as Node)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div className="home-dd" ref={box}>
      <button type="button" className="home-tab" aria-expanded={open} aria-haspopup="true" onClick={() => setOpen((v) => !v)}>
        <Icon size={22} />
        <span>{label}</span>
        <ChevronDownIcon size={14} />
      </button>
      {open && (
        <ul className="home-dd-menu">
          {items.map((item) => (
            <li key={item.to}>
              <Link to={item.to} onClick={() => setOpen(false)}>
                {item.label}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Header of the home page: logos, menu, sign-in and the "report a danger" button. */
export function HomeHeader() {
  const { user } = useAuth();
  // Visitors who ask for the map go through the sign-in page first.
  const mapLink = user ? { to: "/" } : { to: "/login", state: { from: "/" } };

  return (
    <header className="home-header">
      <Link to="/accueil" className="home-logos-card" aria-label="Smart Road Safety, Médenine : accueil">
        <HomeLogos />
      </Link>
      <nav className="home-nav" aria-label="Navigation principale">
        <NavLink to="/accueil" end className="home-tab">
          <HomeIcon size={22} />
          <span>Accueil</span>
        </NavLink>
        <Link {...mapLink} className="home-tab">
          <PinIcon size={22} />
          <span>Cartographie</span>
        </Link>
        <Dropdown label="Risques routiers" icon={ShieldCheckIcon} items={RISK_MENU} />
        <Link to="/bientot/signalements" className="home-tab">
          <MegaphoneIcon size={22} />
          <span>Signalements</span>
        </Link>
        <Dropdown label="À propos" icon={InfoIcon} items={ABOUT_MENU} />
      </nav>
      <div className="home-actions">
        {user ? (
          <Link to="/profile" className="home-pill home-pill-dark">
            <UserIcon size={20} />
            <span>{user.nom.split(" ")[0]}</span>
          </Link>
        ) : (
          <Link to="/login" className="home-pill home-pill-dark">
            <UserIcon size={20} />
            <span>Connexion</span>
          </Link>
        )}
        <Link to="/bientot/signalements" className="home-pill home-pill-orange">
          <WarningIcon size={20} />
          <span>Signaler un danger</span>
        </Link>
      </div>
    </header>
  );
}
