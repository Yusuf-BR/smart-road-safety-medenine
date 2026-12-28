import { Link } from "react-router-dom";
import type { components } from "../../api/generated";

export type Recommendation = components["schemas"]["RecommendationOut"];

export const STATUS: Record<string, string> = { proposee: "Proposée", validee: "Validée", rejetee: "Rejetée" };

interface Props {
  item: Recommendation;
  canDecide: boolean;
  onDecide: (id: number, statut: "validee" | "rejetee") => void;
  onCreate: (id: number) => void;
}

export function RecommendationCard({ item, canDecide, onDecide, onCreate }: Props) {
  return (
    <article className="reco-card" data-statut={item.statut}>
      <header>
        <strong>{item.route} · {item.segment_code}</strong>
        <span className="reco-status">{STATUS[item.statut] ?? item.statut}</span>
      </header>
      <h2>{item.contre_mesure?.libelle ?? "Contre-mesure à définir"}</h2>
      <p>{item.justification}</p>
      <p className="muted">
        Règle {item.regle}
        {item.cout_estime != null && ` · Coût estimé : ${item.cout_estime.toLocaleString("fr-FR")} TND`}
        {` · ${item.bcr_label}`}
        {item.bcr != null && ` : ${item.bcr}`}
      </p>
      <footer>
        <Link to={`/segments/${item.segment_id}`}>Voir le segment →</Link>
        {canDecide && item.statut === "proposee" && (
          <span>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => onDecide(item.id, "validee")}>Valider</button>{" "}
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => onDecide(item.id, "rejetee")}>Rejeter</button>
          </span>
        )}
        {canDecide && item.statut === "validee" && (
          <button type="button" className="btn btn-primary btn-sm" onClick={() => onCreate(item.id)}>Créer l'intervention</button>
        )}
      </footer>
    </article>
  );
}
