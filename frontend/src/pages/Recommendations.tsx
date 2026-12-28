import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import { useAuth } from "../auth/AuthContext";
import { RecommendationCard, STATUS } from "../components/recommendations/RecommendationCard";
import type { Recommendation } from "../components/recommendations/RecommendationCard";
import { Alert, Spinner } from "../components/ui";
import "../styles/recommendations.css";

const PAGE = 20;

export function Recommendations() {
  const { user } = useAuth();
  const canDecide = user?.role === "responsable";
  const navigate = useNavigate();
  const [statut, setStatut] = useState("proposee");
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<Recommendation[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setItems(null);
    try {
      const { data, error } = await api.GET("/recommendations", {
        params: { query: { statut: statut || undefined, sort: "priorite", limit: PAGE, offset } },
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

  async function decide(id: number, next: "validee" | "rejetee") {
    const motif = next === "rejetee" ? window.prompt("Motif du rejet :")?.trim() : undefined;
    if (next === "rejetee" && !motif) return;
    setError(null);
    try {
      const { error } = await api.PATCH("/recommendations/{recommendation_id}", {
        params: { path: { recommendation_id: id } },
        body: { statut: next, motif },
      });
      if (error) setError(messageFromError(error));
      await load();
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  async function create(id: number) {
    setError(null);
    try {
      const { error } = await api.POST("/interventions", { body: { recommandation_id: id } });
      if (error) setError(messageFromError(error));
      else navigate("/interventions");
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  function filter(value: string) {
    setError(null);
    setOffset(0);
    setStatut(value);
  }

  return (
    <div className="profile-page">
      <h1>Recommandations de sécurité</h1>
      <div className="reco-filters">
        {[["", "Toutes"], ...Object.entries(STATUS)].map(([value, text]) => (
          <button key={value} type="button" aria-pressed={statut === value} onClick={() => filter(value)}>{text}</button>
        ))}
      </div>
      {error && <Alert variant="error">{error}</Alert>}
      {!items ? (
        <Spinner />
      ) : items.length === 0 ? (
        <p className="muted">Aucune recommandation.</p>
      ) : (
        items.map((item) => <RecommendationCard key={item.id} item={item} canDecide={canDecide} onDecide={decide} onCreate={create} />)
      )}
      {total > PAGE && (
        <div className="reco-pages">
          <button type="button" className="btn btn-secondary btn-sm" disabled={offset === 0} onClick={() => setOffset(offset - PAGE)}>Précédent</button>
          <span>{offset + 1}–{Math.min(offset + PAGE, total)} sur {total}</span>
          <button type="button" className="btn btn-secondary btn-sm" disabled={offset + PAGE >= total} onClick={() => setOffset(offset + PAGE)}>Suivant</button>
        </div>
      )}
    </div>
  );
}
