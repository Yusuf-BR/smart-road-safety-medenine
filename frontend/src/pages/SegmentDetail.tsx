import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/generated-client";
import { messageFromError, messageFromException } from "../api/errors";
import type { Layer, SegmentDetail as SegmentDetailData } from "../api/types";
import { ScoreMention } from "../components/ScoreMention";
import { NO_DATA_COLOR } from "../components/map/Legend";

type Attributes = NonNullable<SegmentDetailData["attributs"]>;
type BooleanKey = Exclude<
  keyof Attributes,
  "source" | "traversee_pieton_m" | "densite_accidents_fsi_km_an" | "risque_collectif"
>;

const BOOLEAN_ATTRIBUTES: { key: BooleanKey; label: string }[] = [
  { key: "obstacle_lateral_lt5m", label: "Obstacle latéral à moins de 5 m" },
  { key: "courbe_vitesse_gt80", label: "Courbe abordée à plus de 80 km/h" },
  { key: "accotement_non_revetu", label: "Accotement non revêtu" },
  { key: "glissiere_queue_de_carpe", label: "Extrémité de glissière en queue de carpe" },
  { key: "carrefour_T_tag_droite", label: "Carrefour en T avec tourne-à-gauche depuis la droite" },
  { key: "pieton_sans_trottoir_gt40", label: "Piétons exposés à plus de 40 km/h sans trottoir" },
  { key: "zone_urbaine_etroite", label: "Zone urbaine étroite" },
  { key: "marquage_degrade", label: "Marquage ou signalisation dégradés" },
  { key: "passage_pieton_non_eclaire", label: "Passage piéton non éclairé" },
  { key: "route_3_voies_illisible", label: "Route à 3 voies illisible" },
];

function stars(count: number): string {
  return "★".repeat(count) + "☆".repeat(Math.max(0, 5 - count));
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

  if (loading) return <p>Chargement de la fiche…</p>;
  if (error || !segment) {
    return (
      <section className="card">
        <p role="alert" className="form-error">
          {error ?? "Segment introuvable."}
        </p>
        <Link to="/">← Retour à la carte</Link>
      </section>
    );
  }

  const attributes = segment.attributs;
  const messageOf = (layerId: string) => layers.find((layer) => layer.id === layerId)?.message_usage;

  return (
    <div className="detail-page">
      <p>
        <Link to="/">← Retour à la carte</Link>
      </p>
      <h1>
        {segment.route} · PK {segment.pk_debut} → {segment.pk_fin}
      </h1>
      {segment.donnees_demo && (
        <p className="note-box" role="note">
          Données de démonstration.
        </p>
      )}

      <section className="card">
        <h2>Caractéristiques</h2>
        <dl className="segment-info">
          <dt>Code</dt>
          <dd>{segment.code}</dd>
          <dt>Longueur</dt>
          <dd>
            {Math.round(segment.longueur_m)} m{segment.segmente_100m ? " (segment de 100 m)" : ""}
          </dd>
          <dt>Vitesse limite</dt>
          <dd>{segment.vitesse_limite} km/h</dd>
          <dt>V85</dt>
          <dd>{segment.v85} km/h</dd>
          <dt>Vitesse retenue</dt>
          <dd>{segment.vitesse_retenue ?? "—"} km/h</dd>
        </dl>
      </section>

      <section className="card">
        <h2>Indicateur d'aide à la décision</h2>
        <p>
          <span
            className="swatch"
            style={{ background: segment.score.color ?? NO_DATA_COLOR }}
            aria-hidden="true"
          />
          <strong>{segment.score.classe_label}</strong>
          {segment.score.valeur !== null && segment.score.valeur !== undefined && (
            <> — {segment.score.valeur} / 100</>
          )}
        </p>
        <ScoreMention />
      </section>

      <section className="card">
        <h2>Star Rating (importé)</h2>
        <p className="muted">Valeurs importées de VIDA, en lecture seule : la plateforme ne les recalcule jamais.</p>
        {segment.stars.length === 0 ? (
          <p>Aucun Star Rating importé pour ce segment.</p>
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Usager</th>
                  <th>Période</th>
                  <th>Étoiles</th>
                  <th>Source</th>
                </tr>
              </thead>
              <tbody>
                {segment.stars.map((row) => (
                  <tr key={`${row.usager}-${row.periode}`}>
                    <td>{row.usager}</td>
                    <td>{row.periode}</td>
                    <td>
                      <span aria-label={`${row.nombre_etoiles} étoiles`}>{stars(row.nombre_etoiles)}</span>
                    </td>
                    <td>{row.source_donnee?.nom ?? row.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card">
        <h2>Attributs de l'infrastructure</h2>
        {attributes ? (
          <>
            <ul className="attribute-list">
              {BOOLEAN_ATTRIBUTES.map(({ key, label }) => (
                <li key={key}>
                  <span>{label}</span>
                  <strong>{attributes[key] ? "Oui" : "Non"}</strong>
                </li>
              ))}
              <li>
                <span>Traversée piétonne</span>
                <strong>
                  {attributes.traversee_pieton_m !== null && attributes.traversee_pieton_m !== undefined
                    ? `${attributes.traversee_pieton_m} m`
                    : "—"}
                </strong>
              </li>
            </ul>
            {attributes.source && (
              <p className="muted">
                Source : {attributes.source.nom}
                {attributes.source.demo ? " (démo)" : ""}
              </p>
            )}
          </>
        ) : (
          <p>Aucun attribut importé pour ce segment.</p>
        )}
      </section>

      {attributes && (
        <div className="two-columns">
          <section className="card">
            <h2>Densité de risque (infrastructure)</h2>
            <p>
              <strong>{attributes.densite_accidents_fsi_km_an}</strong> F&amp;SI/km/an
            </p>
            {messageOf("densite_risque") && <p className="usage-message">{messageOf("densite_risque")}</p>}
          </section>
          <section className="card">
            <h2>Risque collectif (comportement)</h2>
            <p>
              <strong>{attributes.risque_collectif}</strong>
            </p>
            {messageOf("risque_collectif") && <p className="usage-message">{messageOf("risque_collectif")}</p>}
          </section>
        </div>
      )}

      <section className="card">
        <h2>Sources des données</h2>
        <ul>
          {segment.sources.map((source) => (
            <li key={`${source.nom}-${source.version}`}>
              {source.nom} — version {source.version}
              {source.date ? ` (${source.date})` : ""}
              {source.demo ? " · démo" : ""}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
