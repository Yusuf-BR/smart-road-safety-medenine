import { Link } from "react-router-dom";
import type { SegmentProps } from "../../api/types";
import { ScoreMention } from "../ScoreMention";
import { NO_DATA_COLOR } from "./Legend";

interface SegmentSummaryProps {
  segment: SegmentProps;
  layerId: string;
  isStaff: boolean;
}

/** Short card shown when a segment is clicked on the map. */
export function SegmentSummary({ segment, layerId, isStaff }: SegmentSummaryProps) {
  const isScoreLayer = layerId === "score_risque";
  // The score number is for staff only: a citizen sees the class and colour.
  const showValue = segment.value !== null && segment.value !== undefined && (!isScoreLayer || isStaff);

  return (
    <section className="map-panel" aria-label="Segment sélectionné">
      <h2>
        {segment.route_code} · PK {segment.pk_debut} → {segment.pk_fin}
      </h2>
      <dl className="segment-info">
        <dt>Classe</dt>
        <dd>
          <span
            className="swatch"
            style={{ background: segment.color ?? NO_DATA_COLOR }}
            aria-hidden="true"
          />
          {segment.classe_label}
        </dd>
        {showValue && (
          <>
            <dt>Valeur</dt>
            <dd>{segment.value}</dd>
          </>
        )}
        <dt>Longueur</dt>
        <dd>{Math.round(segment.longueur_m)} m</dd>
        <dt>Vitesse limite / V85</dt>
        <dd>
          {segment.vitesse_limite} / {segment.v85} km/h
        </dd>
        {segment.source && (
          <>
            <dt>Source</dt>
            <dd>
              {segment.source.nom}
              {segment.source.demo ? " (démo)" : ""}
            </dd>
          </>
        )}
      </dl>
      {isScoreLayer && <ScoreMention />}
      <Link to={`/segments/${segment.id}`}>Voir la fiche complète</Link>
    </section>
  );
}
