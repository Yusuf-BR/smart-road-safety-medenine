import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { SegmentProps } from "../api/types";
import { Alert, Spinner } from "../components/ui";
import "../styles/risk.css";

export function RiskAnalysis() {
  const [items, setItems] = useState<SegmentProps[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.GET("/segments", { params: { query: { layer: "score_risque" } } }).then(
      ({ data, error }) => (data ? setItems(data.features.map((f) => f.properties)) : setError(messageFromError(error))),
      (exception) => setError(messageFromException(exception)),
    );
  }, []);

  if (error) return <div className="risk-page"><Alert variant="error">{error}</Alert></div>;
  if (!items) return <Spinner />;

  const classes = [...new Map(items.map((s) => [String(s.classe), { key: String(s.classe), label: s.classe_label, color: s.color ?? "#94a3b8" }])).values()]
    .sort((a, b) => a.key.localeCompare(b.key));
  const routes = [...new Set(items.map((s) => s.route_code))].sort();
  const top = items.filter((s) => s.value != null).sort((a, b) => Number(b.value) - Number(a.value)).slice(0, 10);
  const source = items[0]?.source;

  return (
    <div className="risk-page">
      <h1>Analyse des risques</h1>
      <section className="risk-panel">
        <h2>Répartition des tronçons par route</h2>
        <ul className="risk-legend">
          {classes.map((c) => <li key={c.key}><i style={{ background: c.color }} />{c.label}</li>)}
        </ul>
        {routes.map((route) => {
          const segments = items.filter((s) => s.route_code === route);
          return (
            <div key={route} className="risk-route">
              <strong>{route}</strong>
              <div className="risk-stack">
                {classes.map((c) => {
                  const count = segments.filter((s) => String(s.classe) === c.key).length;
                  return count ? (
                    <span key={c.key} style={{ flexGrow: count, background: c.color }} title={`${c.label} : ${count} tronçons`} />
                  ) : null;
                })}
              </div>
              <small>{segments.length} tronçons · {classes.map((c) => `${c.label} : ${segments.filter((s) => String(s.classe) === c.key).length}`).join(" · ")}</small>
            </div>
          );
        })}
      </section>

      <section className="risk-panel">
        <h2>Les 10 tronçons les plus à risque</h2>
        <ol className="risk-top">
          {top.map((s) => (
            <li key={s.id}>
              <span className="risk-score" style={{ borderColor: s.color ?? "#94a3b8" }}>{s.value}</span>
              <div>
                <strong>{s.route_code} · PK {s.pk_debut} → {s.pk_fin}</strong>
                <small>{s.classe_label} · limite {s.vitesse_limite} km/h · V85 {s.v85} km/h</small>
              </div>
              <Link to={`/segments/${s.id}`}>Fiche →</Link>
            </li>
          ))}
        </ol>
      </section>
      <p className="muted">
        Indicateur d'aide à la décision, non une probabilité d'accident.
        {source && ` Source : ${source.nom} (${source.version})${source.demo ? " · DÉMO" : ""}.`}
      </p>
    </div>
  );
}
