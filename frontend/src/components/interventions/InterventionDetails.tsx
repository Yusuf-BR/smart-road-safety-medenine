import { useEffect, useState } from "react";
import { api } from "../../api/generated-client";
import type { components } from "../../api/generated";

type History = components["schemas"]["HistoryEntryOut"];
type Compare = components["schemas"]["AvantApresOut"];

export function InterventionDetails({ id }: { id: number }) {
  const [history, setHistory] = useState<History[]>([]);
  const [compare, setCompare] = useState<Compare | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const params = { path: { intervention_id: id } };
    api.GET("/interventions/{intervention_id}/history", { params }).then(({ data }) => (data ? setHistory(data.items) : setFailed(true)), () => setFailed(true));
    api.GET("/interventions/{intervention_id}/avant-apres", { params }).then(({ data }) => (data ? setCompare(data) : setFailed(true)), () => setFailed(true));
  }, [id]);

  return (
    <div className="inter-details">
      {failed && <p className="muted">Certains détails n'ont pas pu être chargés.</p>}
      {compare && (
        <section>
          <h3>Avant / après</h3>
          <p>Score : {compare.score_avant ?? "—"} → {compare.score_actuel ?? "—"}</p>
          <ul>
            {compare.stars.map((s) => (
              <li key={s.usager}>{s.usager} : {s.avant?.nombre_etoiles ?? "—"} ★ → {s.apres?.nombre_etoiles ?? "—"} ★</li>
            ))}
          </ul>
          <p className="muted">{compare.mention} {compare.note}</p>
        </section>
      )}
      <section>
        <h3>Historique</h3>
        <ul>
          {history.map((h) => (
            <li key={h.id}>
              {h.date ? new Date(h.date).toLocaleString("fr-FR") : ""} · {h.utilisateur_nom ?? "Système"} : {h.nouvelle_valeur}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
