import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ArrowLeftIcon } from "../components/icons";

function InfoPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <article className="info-page">
      <Link to="/" className="back-link">
        <ArrowLeftIcon /> Retour
      </Link>
      <h1>{title}</h1>
      <div className="panel">{children}</div>
    </article>
  );
}

export function About() {
  return (
    <InfoPage title="À propos">
      <p>
        Smart Road Safety est une plateforme d'aide à la décision pour la sécurité routière du gouvernorat de
        Médenine. Elle centralise les données, les affiche sur une carte, permet aux citoyens de signaler des
        dangers de terrain et propose des contre-mesures iRAP qu'un responsable doit valider.
      </p>
      <p>
        Elle couvre uniquement le volet infrastructure du Système Sûr et suit la méthodologie iRAP de l'étude
        ONSR/iRAP 2022.
      </p>
      <p>
        Le score de risque est une somme pondérée de six facteurs, calculée de façon transparente et
        reproductible. C'est un indicateur d'aide à la décision, non une probabilité d'accident. Aucun
        apprentissage automatique n'est utilisé.
      </p>
    </InfoPage>
  );
}

export function Terms() {
  return (
    <InfoPage title="Conditions d'utilisation">
      <p className="muted small">Version provisoire, à valider par l'équipe du projet.</p>
      <ul>
        <li>
          La plateforme est un outil d'aide à la décision. Le score de risque n'est pas une probabilité
          d'accident.
        </li>
        <li>
          Les signalements citoyens sont examinés par un responsable avant d'être pris en compte. Une limite
          quotidienne de signalements s'applique et les doublons sont détectés.
        </li>
        <li>Les Star Ratings affichés sont importés d'iRAP : la plateforme ne les recalcule jamais.</li>
      </ul>
    </InfoPage>
  );
}

export function Privacy() {
  return (
    <InfoPage title="Politique de confidentialité">
      <p className="muted small">Version provisoire, à valider par l'équipe du projet.</p>
      <ul>
        <li>Compte : nom, adresse e-mail et mot de passe, conservé uniquement sous forme hachée.</li>
        <li>Signalements : catégorie, description, position GPS et photo facultative.</li>
        <li>Un journal d'audit enregistre les actions sensibles effectuées sur la plateforme.</li>
      </ul>
    </InfoPage>
  );
}
