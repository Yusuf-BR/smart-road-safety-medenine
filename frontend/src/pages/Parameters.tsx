import { useCallback, useEffect, useState } from "react";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import { Alert, Spinner } from "../components/ui";
import "../styles/parameters.css";

type Param = components["schemas"]["ParameterOut"];

export function Parameters() {
  const [items, setItems] = useState<Param[] | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const { data, error } = await api.GET("/parameters");
      if (data) setItems(data.items);
      else {
        setItems([]);
        setError(messageFromError(error));
      }
    } catch (exception) {
      setItems([]);
      setError(messageFromException(exception));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function save(param: Param) {
    const valeur = drafts[param.cle]?.trim();
    if (!valeur) return;
    if (!window.confirm(`Remplacer « ${param.valeur} » par « ${valeur} » pour ${param.cle} ?`)) return;
    setError(null);
    setSuccess(null);
    try {
      const { data, error } = await api.PATCH("/parameters/{cle}", { params: { path: { cle: param.cle } }, body: { valeur } });
      if (!data) return setError(messageFromError(error));
      setSuccess(`${data.cle} enregistré (version ${data.version}).${data.recompute_required ? " Un recalcul des scores est nécessaire pour l'appliquer." : ""}`);
      setDrafts(({ [param.cle]: _, ...rest }) => rest);
      await load();
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  const shown = items?.filter((p) => p.cle.toLowerCase().includes(search.toLowerCase())) ?? [];

  return (
    <div className="param-page">
      <h1>Paramètres</h1>
      <input className="input param-search" type="search" aria-label="Rechercher" placeholder="Rechercher un paramètre…" value={search} onChange={(e) => setSearch(e.target.value)} />
      <div className="param-messages">
        {error && <Alert variant="error">{error}</Alert>}
        {success && <Alert variant="success">{success}</Alert>}
      </div>
      {!items ? (
        <Spinner />
      ) : (
        <div className="param-grid">
          {shown.map((p) => {
            const draft = drafts[p.cle] ?? p.valeur;
            return (
              <form key={p.cle} className="param-card" onSubmit={(e) => { e.preventDefault(); void save(p); }}>
                <label htmlFor={p.cle}>{p.cle}</label>
                <small>Version {p.version}{p.date && ` · ${new Date(p.date).toLocaleDateString("fr-FR")}`}</small>
                <div>
                  <input id={p.cle} className="input" value={draft} onChange={(e) => setDrafts({ ...drafts, [p.cle]: e.target.value })} />
                  <button type="submit" className="btn btn-primary btn-sm" disabled={!draft.trim() || draft === p.valeur}>Enregistrer</button>
                </div>
              </form>
            );
          })}
          {shown.length === 0 && <p className="muted">Aucun paramètre.</p>}
        </div>
      )}
    </div>
  );
}
