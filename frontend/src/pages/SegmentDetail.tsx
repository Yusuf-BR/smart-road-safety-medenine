import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/generated-client";
import { messageFromError, messageFromException } from "../api/errors";
import type { Layer, SegmentDetail as SegmentDetailData } from "../api/types";
import { ArrowLeftIcon, CheckIcon, CloseIcon } from "../components/icons";
import { BOOLEAN_ATTRIBUTES } from "../domain/attributes";
import { ScoreMention } from "../components/ScoreMention";
import { NO_DATA_COLOR } from "../components/map/colors";
import { Alert, Badge } from "../components/ui";
import "../styles/map.css";

function Stars({ count }: { count: number }) {
  return (
    <span className="stars" role="img" aria-label={`${count} étoile${count > 1 ? "s" : ""} sur 5`}>
      {"★".repeat(count)}
      <span className="stars-off">{"★".repeat(Math.max(0, 5 - count))}</span>
    </span>
  );
}

function DetailSkeleton() {
  return (
    <div aria-busy="true" aria-label="Chargement de la fiche">
      <div className="skeleton" style={{ height: 44, width: "55%" }} />
      <div className="kpi-grid" style={{ marginTop: 16 }}>
        {[0, 1, 2, 3].map((i) => (
          <div key={i} className="skeleton" style={{ height: 76 }} />
        ))}
      </div>
      <div className="skeleton" style={{ height: 220, marginTop: 16 }} />
    </div>
  );
}

/** Segment sheet: stars per user, attributes, sources and score class (CR-02, CR-03, CR-06, CR-09). */
export function SegmentDetail() {
  const { id } = useParams();
  const [segment, setSegment] = useState<SegmentDetailData | null>(null);
  const [layers, setLayers] = useState<Layer[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const segmentId = Number(id);
    if (!Number.isInteger(segmentId)) {
      setError("Identifiant de segment invalide.");
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    Promise.all([
      api.GET("/segments/{segment_id}", { params: { path: { segment_id: segmentId } } }),
      api.GET("/layers"),
    ])
      .then(([segmentResult, layersResult]) => {
        if (!active) return;
        if (!segmentResult.data) {
          setError(messageFromError(segmentResult.error, "Segment introuvable."));
          return;
        }
        setSegment(segmentResult.data);
        if (layersResult.data) setLayers(layersResult.data.items);
      })
      .catch((exception) => active && setError(messageFromException(exception)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [id]);

  const backLink = (
    <Link to="/" className="back-link">
      <ArrowLeftIcon /> Retour à la carte
    </Link>
  );

  if (loading) {
    return (
      <div className="detail-page">
        {backLink}
        <DetailSkeleton />
      </div>
    );
  }
  if (error || !segment) {
    return (
      <div className="detail-page">
        {backLink}
        <Alert variant="error">{error ?? "Segment introuvable."}</Alert>
      </div>
    );
  }

  const attributes = segment.attributs;
  const messageOf = (layerId: string) => layers.find((layer) => layer.id === layerId)?.message_usage;
  const hasScoreValue = segment.score.valeur !== null && segment.score.valeur !== undefined;

  return (
    <div className="detail-page">
      {backLink}

      <header className="detail-head">
        <div>
          <h1>
            {segment.route}, du PK {segment.pk_debut} au PK {segment.pk_fin}
          </h1>
          <p className="muted">
            Segment {segment.code}
            {segment.donnees_demo && (
              <>
                {" "}
                <Badge>Données de démonstration</Badge>
              </>
            )}
          </p>
        </div>
        <div className="score-pill">
          <span
            className="swatch swatch-lg"
            style={{ background: segment.score.color ?? NO_DATA_COLOR }}
            aria-hidden="true"
          />
          <div>
            <strong>{segment.score.classe_label}</strong>
            <small>{hasScoreValue ? `${segment.score.valeur} sur 100` : "Indicateur d'aide à la décision"}</small>
          </div>
        </div>
      </header>
      <ScoreMention />

      <dl className="kpi-grid">
        <div className="kpi">
          <dt>Longueur</dt>
          <dd>
            {Math.round(segment.longueur_m)} <span>m</span>
          </dd>
        </div>
        <div className="kpi">
          <dt>Vitesse limite</dt>
          <dd>
            {segment.vitesse_limite} <span>km/h</span>
          </dd>
        </div>
        <div className="kpi">
          <dt>V85</dt>
          <dd>
            {segment.v85} <span>km/h</span>
          </dd>
        </div>
        <div className="kpi">
          <dt>Vitesse retenue</dt>
          <dd>
            {segment.vitesse_retenue ?? "—"} <span>km/h</span>
          </dd>
        </div>
      </dl>

      <div className="detail-columns">
        <div className="detail-col">
          <section className="panel">
            <h2>Star Rating importé</h2>
            <p className="muted small">
              Valeurs importées de VIDA, en lecture seule. La plateforme ne les recalcule jamais.
            </p>
            {segment.stars.length === 0 ? (
              <p>Aucun Star Rating importé pour ce segment.</p>
            ) : (
              <div className="table-scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th scope="col">Usager</th>
                      <th scope="col">Période</th>
                      <th scope="col">Étoiles</th>
                      <th scope="col">Source</th>
                    </tr>
                  </thead>
                  <tbody>
                    {segment.stars.map((row) => (
                      <tr key={`${row.usager}-${row.periode}`}>
                        <td>{row.usager}</td>
                        <td>{row.periode}</td>
                        <td>
                          <Stars count={row.nombre_etoiles} />
                        </td>
                        <td>{row.source_donnee?.nom ?? row.source}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="panel">
            <h2>Attributs de l'infrastructure</h2>
            {attributes ? (
              <>
                <ul className="attr-grid">
                  {BOOLEAN_ATTRIBUTES.map(({ key, label }) => {
                    const present = Boolean(attributes[key]);
                    return (
                      <li key={key} className={present ? "attr is-present" : "attr"}>
                        <span className="attr-icon" aria-hidden="true">
                          {present ? <CheckIcon size={14} /> : <CloseIcon size={14} />}
                        </span>
                        <span>{label}</span>
                        <strong>{present ? "Oui" : "Non"}</strong>
                      </li>
                    );
                  })}
                  <li className="attr attr-wide">
                    <span>Largeur de traversée piétonne</span>
                    <strong>
                      {attributes.traversee_pieton_m !== null && attributes.traversee_pieton_m !== undefined
                        ? `${attributes.traversee_pieton_m} m`
                        : "Non renseignée"}
                    </strong>
                  </li>
                </ul>
                {attributes.source && (
                  <p className="muted small">
                    Source : {attributes.source.nom}
                    {attributes.source.demo ? " (démo)" : ""}
                  </p>
                )}
              </>
            ) : (
              <p>Aucun attribut importé pour ce segment.</p>
            )}
          </section>
        </div>

        <div className="detail-col">
          {attributes && (
            <>
              <section className="panel">
                <h2>Densité de risque (infrastructure)</h2>
                <p className="metric">
                  {attributes.densite_accidents_fsi_km_an} <span>F&amp;SI/km/an</span>
                </p>
                {messageOf("densite_risque") && <p className="usage-message">{messageOf("densite_risque")}</p>}
              </section>
              <section className="panel">
                <h2>Risque collectif (comportement)</h2>
                <p className="metric">{attributes.risque_collectif}</p>
                {messageOf("risque_collectif") && <p className="usage-message">{messageOf("risque_collectif")}</p>}
              </section>
            </>
          )}
          <section className="panel">
            <h2>Sources des données</h2>
            <ul className="source-list">
              {segment.sources.map((source) => (
                <li key={`${source.nom}-${source.version}`}>
                  <strong>{source.nom}</strong>
                  <span className="muted small">
                    Version {source.version}
                    {source.date ? `, ${source.date}` : ""}
                    {source.demo ? ", démonstration" : ""}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}
