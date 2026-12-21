import { Link } from "react-router-dom";
import { FacebookIcon, LinkedinIcon, YoutubeIcon } from "../icons";
import { Skyline } from "../shell/Skyline";
import { HomeLogos } from "./HomeLogos";

const LINKS = [
  { label: "À propos", to: "/a-propos" },
  { label: "Mentions légales", to: "/bientot/mentions" },
  { label: "Confidentialité", to: "/confidentialite" },
  { label: "Contact", to: "/bientot/contact" },
];

/** Footer of the home page. The social accounts are not created yet: icons are shown, not linked. */
export function HomeFooter() {
  return (
    <footer className="home-foot">
      <HomeLogos onDark />
      <span className="home-foot-sep" aria-hidden="true" />
      <nav aria-label="Liens du pied de page">
        <ul className="home-foot-links">
          {LINKS.map((link) => (
            <li key={link.to}>
              <Link to={link.to}>{link.label}</Link>
            </li>
          ))}
        </ul>
      </nav>
      <p className="home-copy">Smart Road Safety – Médenine © {new Date().getFullYear()}. Tous droits réservés.</p>
      <div className="home-social">
        <span>Suivez-nous :</span>
        {[
          { label: "Facebook", icon: <FacebookIcon size={20} /> },
          { label: "YouTube", icon: <YoutubeIcon size={20} /> },
          { label: "LinkedIn", icon: <LinkedinIcon size={20} /> },
        ].map((network) => (
          <span key={network.label} className="home-social-icon" title={`${network.label} : bientôt disponible`} role="img" aria-label={`${network.label}, bientôt disponible`}>
            {network.icon}
          </span>
        ))}
      </div>
      <Skyline />
    </footer>
  );
}
