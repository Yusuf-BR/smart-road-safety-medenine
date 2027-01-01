import { useEffect, useState } from "react";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import { BarList } from "../components/dashboard/BarList";
import { Donut } from "../components/dashboard/Donut";
import { Alert, Spinner } from "../components/ui";
import "../styles/dashboard.css";

type Data = components["schemas"]["DashboardOut"];

const PALETTE = ["#2563eb", "#f59e0b", "#10b981", "#ef4444", "#8b5cf6", "#06b6d4", "#ec4899", "#84cc16"];
const STATUS_COLORS: Record<string, string> = { a_planifier: "#f59e0b", planifiee: "#2563eb", en_cours: "#8b5cf6", terminee: "#10b981" };

export function Dashboard() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.GET("/dashboard/kpis").then(
      ({ data, error }) => (data ? setData(data) : setError(messageFromError(error))),
      (exception) => setError(messageFromException(exception)),
    );
  }, []);

  if (error) return <div className="profile-page"><Alert variant="error">{error}</Alert></div>;
  if (!data) return <Spinner />;

  const k = data.indicateurs;
  const cards: [string, number][] = [
    ["Segments analysés", k.segments_analyses],
    ["Segments à risque élevé", k.segments_risque_eleve],
    ["Signalements reçus", k.signalements_recus],
    ["Signalements validés ou résolus", k.signalements_valides_ou_resolus],
    ["Interventions", k.interventions_total],
  ];
  const pct = (v?: number | null) => (v == null ? "—" : `${v.toLocaleString("fr-FR")} %`);

  return (
    <div className="dash">
      <h1>Tableau de bord</h1>
      <div className="dash-kpis">
        {cards.map(([label, value], index) => (
          <div key={label} className={`dash-kpi dash-kpi-${index}`}>
            <strong>{value.toLocaleString("fr-FR")}</strong>
            <span>{label}</span>
          </div>
        ))}
      </div>
      <div className="dash-grid">
        <Donut title="Segments par classe de risque" items={data.graphiques.segments_par_classe} />
        <Donut title="Interventions par statut" items={data.graphiques.interventions_par_statut.map((s) => ({ label: s.statut_label, count: s.count, color: STATUS_COLORS[s.statut] ?? "#64748b" }))} />
        <BarList title="Signalements par catégorie" items={data.graphiques.signalements_par_categorie.map((c, i) => ({ label: c.label, count: c.count, color: PALETTE[i % PALETTE.length] }))} />
      </div>
      <section className="dash-panel">
        <h2>Étoiles par route</h2>
        <div className="table-scroll">
          <table className="table">
            <thead><tr><th>Route</th><th>Avant</th><th>Après</th><th>Unité</th><th>Source</th></tr></thead>
            <tbody>
              {data.etoiles_par_route.map((r) => (
                <tr key={r.route}>
                  <td>{r.route}</td>
                  <td>{pct(r.avant_pct)}</td>
                  <td>{pct(r.apres_pct)}</td>
                  <td>{r.unite}</td>
                  <td>{r.source ? `${r.source.nom} (${r.source.version})${r.source.demo ? " · DÉMO" : ""}` : "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <p className="muted">{data.mention}</p>
      <p className="muted">
        Sources : {data.sources.map((s) => `${s.nom} (${s.version})${s.demo ? " · DÉMO" : ""}`).join(" ; ")}
      </p>
    </div>
  );
}
