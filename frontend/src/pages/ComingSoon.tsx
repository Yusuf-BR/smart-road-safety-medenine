import { Link, useParams } from "react-router-dom";
import { ArrowLeftIcon } from "../components/icons";

/** Pages announced on the home page and not built yet. */
const TITLES: Record<string, string> = {
  ceinture: "La ceinture de sécurité sauve des vies",
  casque: "Le casque, un réflexe vital",
  pietons: "Respecter les passages piétons",
  signalements: "Signaler un danger",
  analyse: "Analyse des risques",
  recommandations: "Recommandations de sécurité",
  interventions: "Suivi des interventions",
  mentions: "Mentions légales",
  contact: "Contact",
};

export function ComingSoon() {
  const { slug = "" } = useParams();
  const title = TITLES[slug] ?? "Page à venir";

  return (
    <article className="info-page">
      <Link to="/accueil" className="back-link">
        <ArrowLeftIcon /> Retour à l'accueil
      </Link>
      <h1>{title}</h1>
      <div className="panel">
        <p>Cette page sera disponible prochainement.</p>
      </div>
    </article>
  );
}
