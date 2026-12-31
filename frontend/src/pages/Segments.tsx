import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { RouteItem, SegmentProps } from "../api/types";
import { Alert, Spinner } from "../components/ui";
import "../styles/segments.css";

const PAGE = 25;

export function Segments() {
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [route, setRoute] = useState("");
  const [classe, setClasse] = useState("");
  const [sort, setSort] = useState("risque");
  const [items, setItems] = useState<SegmentProps[] | null>(null);
  const [page, setPage] = useState(0);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.GET("/routes").then(({ data }) => data && setRoutes(data.items), () => {});
  }, []);

  useEffect(() => {
    let current = true;
    setItems(null);
    setError(null);
    setPage(0);
    api.GET("/segments", { params: { query: { layer: "score_risque", route: route || undefined, classe: classe ? Number(classe) : undefined } } }).then(
      ({ data, error }) => {
        if (!current) return;
        setItems(data ? data.features.map((f) => f.properties) : []);
        if (!data) setError(messageFromError(error));
      },
      (exception) => {
        if (!current) return;
        setItems([]);
        setError(messageFromException(exception));
      },
    );
    return () => {
      current = false;
    };
  }, [route, classe]);

  async function exportCsv() {
    try {
      const { data, error } = await api.GET("/segments/export.csv", {
        params: { query: { layer: "score_risque", route: route || undefined, classe: classe ? Number(classe) : undefined } },
        parseAs: "blob",
      });
      if (error) return setError(messageFromError(error));
      const url = URL.createObjectURL(data as unknown as Blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "segments.csv";
      link.click();
      URL.revokeObjectURL(url);
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  const sorted = [...(items ?? [])];
  if (sort === "risque") sorted.sort((a, b) => Number(b.value ?? -1) - Number(a.value ?? -1));
  const shown = sorted.slice(page * PAGE, (page + 1) * PAGE);

  return (
    <div className="seg-page">
      <h1>Segments routiers</h1>
      <div className="seg-filters">
        <select className="input" aria-label="Route" value={route} onChange={(e) => setRoute(e.target.value)}>
          <option value="">Toutes les routes</option>
          {routes.map((r) => <option key={r.code} value={r.code}>{r.code} – {r.nom}</option>)}
        </select>
        <select className="input" aria-label="Classe de risque" value={classe} onChange={(e) => setClasse(e.target.value)}>
          <option value="">Toutes les classes</option>
          {[1, 2, 3, 4, 5].map((c) => <option key={c} value={c}>Classe {c}</option>)}
        </select>
        <select className="input" aria-label="Tri" value={sort} onChange={(e) => { setSort(e.target.value); setPage(0); }}>
          <option value="risque">Risque décroissant</option>
          <option value="ordre">Ordre de la route</option>
        </select>
        <button type="button" className="btn btn-secondary" onClick={exportCsv}>Exporter CSV</button>
      </div>
      {error && <Alert variant="error">{error}</Alert>}
      <section className="seg-panel">
        {!items ? (
          <Spinner />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead><tr><th>Route</th><th>PK</th><th>Longueur</th><th>Vitesse limite</th><th>V85</th><th>Score</th><th>Classe</th><th></th></tr></thead>
              <tbody>
                {shown.map((s) => (
                  <tr key={s.id}>
                    <td><strong>{s.route_code}</strong></td>
                    <td>{s.pk_debut} → {s.pk_fin}</td>
                    <td>{Math.round(s.longueur_m)} m</td>
                    <td>{s.vitesse_limite} km/h</td>
                    <td>{s.v85} km/h</td>
                    <td>{s.value ?? "—"}</td>
                    <td><span className="seg-class"><i style={{ background: s.color ?? "#94a3b8" }} />{s.classe_label}</span></td>
                    <td><Link to={`/segments/${s.id}`}>Fiche →</Link></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {items?.length === 0 && <p className="muted">Aucun segment.</p>}
        {sorted.length > PAGE && (
          <div className="seg-pages">
            <button type="button" className="btn btn-secondary btn-sm" disabled={page === 0} onClick={() => setPage(page - 1)}>Précédent</button>
            <span>{page * PAGE + 1}–{Math.min((page + 1) * PAGE, sorted.length)} sur {sorted.length}</span>
            <button type="button" className="btn btn-secondary btn-sm" disabled={(page + 1) * PAGE >= sorted.length} onClick={() => setPage(page + 1)}>Suivant</button>
          </div>
        )}
      </section>
      {items?.[0]?.source && <p className="muted">Source : {items[0].source.nom} ({items[0].source.version}){items[0].source.demo && " · DÉMO"}. Indicateur d'aide à la décision, non une probabilité d'accident.</p>}
    </div>
  );
}
