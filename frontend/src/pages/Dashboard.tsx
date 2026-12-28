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
  /** Five stars filled in proportion to the percentage, with the exact value beside them. */
  const pct = (v?: number | null) =>
    v == null ? "—" : (
      <span className="dash-rating">
        <span className="dash-stars" aria-hidden="true">
          ★★★★★<span style={{ width: `${Math.min(100, Math.max(0, v))}%` }}>★★★★★</span>
        </span>
        {v.toLocaleString("fr-FR")} %
      </span>
    );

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
        <p className="muted">Le remplissage des étoiles représente le pourcentage (5 étoiles = 100 %), pas une note de la route.</p>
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
      <aside className="dash-mention">
        <span aria-hidden="true">⚠️</span>
        <p><strong>À retenir :</strong> {data.mention}</p>
      </aside>
      <section className="dash-panel">
        <h2>Sources des données</h2>
        <ul className="dash-sources">
          {data.sources.map((s) => (
            <li key={`${s.nom}-${s.version}`} data-demo={s.demo}>
              <span className="dash-tag">{s.demo ? "DÉMO" : "Référence"}</span>
              <strong>{s.nom}</strong>
              <small>Version {s.version}</small>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
