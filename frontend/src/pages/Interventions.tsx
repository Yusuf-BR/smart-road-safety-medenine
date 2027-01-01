import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import { useAuth } from "../auth/AuthContext";
import { InterventionDetails } from "../components/interventions/InterventionDetails";
import { Alert, Spinner } from "../components/ui";
import "../styles/interventions.css";

type Item = components["schemas"]["InterventionOut"];
type Statut = "a_planifier" | "planifiee" | "en_cours" | "terminee";

const STATUS: Record<Statut, string> = { a_planifier: "À planifier", planifiee: "Planifiée", en_cours: "En cours", terminee: "Terminée" };
const NEXT: Record<string, Statut> = { a_planifier: "planifiee", planifiee: "en_cours", en_cours: "terminee" };
const PAGE = 20;

export function Interventions() {
  const { user } = useAuth();
  const canEdit = user?.role === "responsable";
  const [statut, setStatut] = useState<Statut | "">("");
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<Item[] | null>(null);
  const [total, setTotal] = useState(0);
  const [open, setOpen] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const { data, error } = await api.GET("/interventions", {
        params: { query: { statut: statut || undefined, limit: PAGE, offset } },
      });
      if (data) {
        setItems(data.items);
        setTotal(data.total);
      } else {
        setItems([]);
        setError(messageFromError(error));
      }
    } catch (exception) {
      setItems([]);
      setError(messageFromException(exception));
    }
  }, [statut, offset]);

  useEffect(() => {
    void load();
  }, [load]);

  async function advance(item: Item) {
    const next = NEXT[item.statut];
    if (!window.confirm(`Passer à « ${STATUS[next]} » ? Cette étape est définitive.`)) return;
    setError(null);
    try {
      const { error } = await api.PATCH("/interventions/{intervention_id}", {
        params: { path: { intervention_id: item.id } },
        body: { statut: next },
      });
      if (error) setError(messageFromError(error));
      setOpen(null);
      await load();
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  async function exportCsv() {
    setError(null);
    try {
      const { data, error } = await api.GET("/interventions/export.csv", {
        params: { query: { statut: statut || undefined } },
        parseAs: "blob",
      });
      if (error) return setError(messageFromError(error));
      const url = URL.createObjectURL(data as unknown as Blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "interventions.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  return (
    <div className="profile-page">
      <h1>Interventions</h1>
      <div className="inter-bar">
        {[["", "Toutes"], ...Object.entries(STATUS)].map(([value, text]) => (
          <button key={value} type="button" className="inter-filter" aria-pressed={statut === value}
            onClick={() => { setError(null); setOffset(0); setStatut(value as Statut | ""); }}>{text}</button>
        ))}
        <button type="button" className="btn btn-secondary btn-sm" onClick={exportCsv}>Exporter CSV</button>
      </div>
      {error && <Alert variant="error">{error}</Alert>}
      {!items ? (
        <Spinner />
      ) : items.length === 0 ? (
        <p className="muted">Aucune intervention.</p>
      ) : (
        items.map((item) => (
          <article key={item.id} className="inter-card">
            <header>
              <strong>{item.route} · {item.segment_code}</strong>
              <span className="inter-status">{STATUS[item.statut as Statut] ?? item.statut}</span>
            </header>
            <h2>{item.titre ?? item.contre_mesure?.libelle ?? "Intervention"}</h2>
            <p className="muted">
              Priorité : {item.priorite_label ?? item.priorite}
              {item.cout_estime != null && ` · ${item.cout_estime.toLocaleString("fr-FR")} TND`}
              {item.responsable && ` · ${item.responsable.nom}`}
            </p>
            <footer>
              <Link to={`/segments/${item.segment_id}`}>Voir le segment →</Link>
              <span>
                <button type="button" className="btn btn-secondary btn-sm" aria-expanded={open === item.id}
                  onClick={() => setOpen(open === item.id ? null : item.id)}>Détails</button>{" "}
                {canEdit && NEXT[item.statut] && (
                  <button type="button" className="btn btn-primary btn-sm" onClick={() => advance(item)}>→ {STATUS[NEXT[item.statut]]}</button>
                )}
              </span>
            </footer>
            {open === item.id && <InterventionDetails id={item.id} />}
          </article>
        ))
      )}
      {total > PAGE && (
        <div className="inter-bar">
          <button type="button" className="btn btn-secondary btn-sm" disabled={offset === 0} onClick={() => setOffset(offset - PAGE)}>Précédent</button>
          <span>{offset + 1}–{Math.min(offset + PAGE, total)} sur {total}</span>
          <button type="button" className="btn btn-secondary btn-sm" disabled={offset + PAGE >= total} onClick={() => setOffset(offset + PAGE)}>Suivant</button>
        </div>
      )}
    </div>
  );
}
