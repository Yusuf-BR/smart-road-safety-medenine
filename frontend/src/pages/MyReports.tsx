import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import type { ReportItem } from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { Alert, Badge, Spinner } from "../components/ui";
import "../styles/reports.css";

type Category = components["schemas"]["ReportCategoryOut"];

const STATUS: Record<string, string> = {
  en_attente: "En attente",
  valide: "Validé",
  rejete: "Rejeté",
  en_cours: "En cours",
  resolu: "Résolu",
};

export function MyReports() {
  const { user } = useAuth();
  const staff = user?.role === "responsable";
  const [categories, setCategories] = useState<Category[]>([]);
  const [items, setItems] = useState<ReportItem[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const options = { params: { query: { limit: 100 } } };
      const { data, error } = staff
        ? await api.GET("/reports", options)
        : await api.GET("/reports/mine", options);
      if (data) {
        setItems(data.items);
        setTotal(data.total);
      } else setError(messageFromError(error));
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }, [staff]);

  useEffect(() => {
    void load();
    api.GET("/reports/categories").then(({ data }) => data && setCategories(data.items), () => {});
  }, [load]);

  const label = (key: string) => categories.find((c) => c.key === key)?.label ?? key;

  async function decide(id: number, statut: "valide" | "rejete") {
    const motif = statut === "rejete" ? window.prompt("Motif du rejet :")?.trim() : undefined;
    if (statut === "rejete" && !motif) return;
    setError(null);
    try {
      const { error } = await api.PATCH("/reports/{report_id}/status", {
        params: { path: { report_id: id } },
        body: { statut, motif },
      });
      if (error) setError(messageFromError(error));
      await load();
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  return (
    <div className="profile-page">
      <p><Link to="/signalements" className="report-link">+ Nouveau signalement</Link></p>
      {error && <Alert variant="error">{error}</Alert>}
      <section className="panel">
        <h2>{staff ? "Tous les signalements" : "Mes signalements"} ({total})</h2>
        {!items ? (
          !error && <Spinner />
        ) : items.length === 0 ? (
          <p className="muted">Aucun signalement.</p>
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead>
                <tr><th>N°</th><th>Catégorie</th><th>Description</th><th>Segment</th><th>Statut</th>{staff && <th>Action</th>}</tr>
              </thead>
              <tbody>
                {items.map((r) => (
                  <tr key={r.id}>
                    <td>{r.id}</td>
                    <td>{label(r.categorie)}</td>
                    <td>{r.description}</td>
                    <td>{r.segment_code ?? "—"}</td>
                    <td>
                      <Badge>{STATUS[r.statut] ?? r.statut}</Badge>
                      {r.motif_rejet && <p className="field-hint">{r.motif_rejet}</p>}
                    </td>
                    {staff && (
                      <td>
                        {r.statut === "en_attente" && (
                          <>
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => decide(r.id, "valide")}>Valider</button>{" "}
                            <button type="button" className="btn btn-secondary btn-sm" onClick={() => decide(r.id, "rejete")}>Rejeter</button>
                          </>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
