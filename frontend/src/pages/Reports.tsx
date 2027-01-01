import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import { AuthField } from "../components/auth/AuthField";
import { ArrowRightIcon, MegaphoneIcon } from "../components/icons";
import { Alert } from "../components/ui";
import "../styles/auth.css";
import "../styles/reports.css";

type Category = components["schemas"]["ReportCategoryOut"];
type Notice = components["schemas"]["ReportNoticeOut"];

export function Reports() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [categorie, setCategorie] = useState("");
  const [description, setDescription] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [photo, setPhoto] = useState<File | null>(null);
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    api.GET("/reports/categories").then(({ data }) => data && setCategories(data.items), () => {});
    api.GET("/reports/notice").then(({ data }) => data && setNotice(data), () => {});
  }, []);

  function locate() {
    if (!navigator.geolocation) return setError("Géolocalisation non disponible.");
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setLatitude(coords.latitude.toFixed(6));
        setLongitude(coords.longitude.toFixed(6));
      },
      () => setError("Position introuvable : saisissez les coordonnées."),
      { enableHighAccuracy: true, timeout: 10000 },
    );
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setError(null);
    setSuccess(null);
    if (!categorie || !description.trim() || !latitude || !longitude || !consent) {
      return setError("Remplissez la catégorie, la description, la position et le consentement.");
    }
    setSending(true);
    try {
      const body = {
        categorie,
        description: description.trim(),
        latitude: Number(latitude),
        longitude: Number(longitude),
        consentement: consent,
      };
      const { error } = await api.POST("/reports", {
        body,
        bodySerializer: () => {
          const data = new FormData();
          Object.entries(body).forEach(([key, value]) => data.append(key, String(value)));
          if (photo) data.append("photo", photo);
          return data;
        },
      });
      if (error) return setError(messageFromError(error));
      form.reset();
      setCategorie("");
      setDescription("");
      setPhoto(null);
      setConsent(false);
      setSuccess("Signalement envoyé.");
    } catch (exception) {
      setError(messageFromException(exception));
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="profile-page report-page">
      <div className="report-top">
        <Link to="/signalements/mes" className="btn btn-secondary btn-sm">Mes signalements →</Link>
      </div>
      <div className="auth2-card report-card">
        <header className="auth2-card-head">
          <span className="auth2-badge" aria-hidden="true"><MegaphoneIcon size={34} /></span>
          <div>
            <h1>Signaler un danger</h1>
            <p>Aidez-nous à rendre les routes de Médenine plus sûres.</p>
          </div>
        </header>
        <form onSubmit={onSubmit} noValidate>
          <p className="report-step">1. Le danger</p>
          <div className="afield">
            <span className="afield-icon" aria-hidden="true"><MegaphoneIcon size={20} /></span>
            <select aria-label="Catégorie" value={categorie} onChange={(e) => setCategorie(e.target.value)}>
              <option value="">Catégorie du danger</option>
              {categories.map((c) => (
                <option key={c.key} value={c.key}>{c.label}</option>
              ))}
            </select>
          </div>
          <div className="afield">
            <textarea aria-label="Description" placeholder="Décrivez le danger" rows={3} value={description} onChange={(e) => setDescription(e.target.value)} />
          </div>
          <p className="report-step">2. Le lieu</p>
          <div className="report-coords">
            <AuthField label="Latitude" icon="N" value={latitude} onChange={setLatitude} />
            <AuthField label="Longitude" icon="E" value={longitude} onChange={setLongitude} />
          </div>
          <button type="button" className="report-locate" onClick={locate}>Utiliser ma position</button>
          <p className="report-step">3. La photo (facultative)</p>
          <div className="afield">
            <input type="file" accept="image/*" aria-label="Photo (facultative)" onChange={(e) => setPhoto(e.target.files?.[0] ?? null)} />
          </div>
          {notice && <p className="field-hint">{notice.avertissement_photos}</p>}
          <label className="aterms">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
            <span>{notice?.consentement ?? "J'accepte le traitement de ces données."}</span>
          </label>
          {notice && <p className="field-hint">{notice.loi} {notice.donnees_minimales}</p>}
          {error && <Alert variant="error">{error}</Alert>}
          {success && <Alert variant="success">{success}</Alert>}
          <button type="submit" className="abtn" disabled={sending}>
            <MegaphoneIcon size={22} />
            <span>{sending ? "Envoi…" : "Envoyer le signalement"}</span>
            <ArrowRightIcon size={22} />
          </button>
        </form>
      </div>

    </div>
  );
}
