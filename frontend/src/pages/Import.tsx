import { useState } from "react";
import type { FormEvent } from "react";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import { Alert } from "../components/ui";
import "../styles/import.css";

type Result = components["schemas"]["ImportOut"];

const KINDS = {
  "/import/segments": "Segments",
  "/import/segment-attributes": "Attributs de segments",
} as const;
type Kind = keyof typeof KINDS;

export function Import() {
  const [kind, setKind] = useState<Kind>("/import/segments");
  const [file, setFile] = useState<File | null>(null);
  const [nom, setNom] = useState("");
  const [date, setDate] = useState("");
  const [version, setVersion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setResult(null);
    if (!file || !nom.trim() || !date || !version.trim()) {
      return setError("Choisissez un fichier et renseignez la source, sa date et sa version.");
    }
    if (!window.confirm(`Importer « ${file.name} » dans la base ?`)) return;
    setSending(true);
    try {
      const fields = { source_nom: nom.trim(), source_date: date, source_version: version.trim() };
      const { data, error } = await api.POST(kind, {
        body: { ...fields, file: file.name },
        bodySerializer: () => {
          const form = new FormData();
          form.append("file", file);
          Object.entries(fields).forEach(([key, value]) => form.append(key, value));
          return form;
        },
      });
      if (data) setResult(data);
      else setError(messageFromError(error));
    } catch (exception) {
      setError(messageFromException(exception));
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="import-page">
      <h1>Import de données</h1>
      <form className="import-panel" onSubmit={onSubmit} noValidate>
        <div className="import-kinds">
          {(Object.keys(KINDS) as Kind[]).map((key) => (
            <button key={key} type="button" aria-pressed={kind === key} onClick={() => { setKind(key); setResult(null); }}>{KINDS[key]}</button>
          ))}
        </div>
        <label className="import-drop">
          <input type="file" accept=".csv,.geojson,.json" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          <strong>{file ? file.name : "📂 Choisir un fichier"}</strong>
          <small>CSV ou GeoJSON</small>
        </label>
        <label>Nom de la source<input className="input" value={nom} onChange={(e) => setNom(e.target.value)} /></label>
        <label>Date de la source<input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} /></label>
        <label>Version<input className="input" placeholder="1.0" value={version} onChange={(e) => setVersion(e.target.value)} /></label>
        {error && <Alert variant="error">{error}</Alert>}
        <button type="submit" className="btn btn-primary" disabled={sending}>{sending ? "Import en cours…" : "Importer"}</button>
      </form>

      {result && (
        <section className="import-panel">
          <h2>Résultat</h2>
          <div className="import-stats">
            <div data-tone="ok"><strong>{result.inserted}</strong>ajoutées</div>
            <div><strong>{result.updated}</strong>mises à jour</div>
            <div data-tone="bad"><strong>{result.rejected}</strong>rejetées</div>
          </div>
          {result.recompute_required && <Alert variant="success">Un recalcul des scores est nécessaire.</Alert>}
          {result.errors.length > 0 && (
            <div className="table-scroll">
              <table className="table">
                <thead><tr><th>Ligne</th><th>Raison</th></tr></thead>
                <tbody>
                  {result.errors.map((e, i) => (
                    <tr key={i}><td>{e.ligne}</td><td>{e.raison}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
