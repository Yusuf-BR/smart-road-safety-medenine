import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { LatLngTuple } from "leaflet";
import { api } from "../../api/generated-client";
import type { SegmentDetail, SegmentProps } from "../../api/types";
import { BOOLEAN_ATTRIBUTES } from "../../domain/attributes";
import { CloseIcon, PinIcon } from "../icons";
import { ScoreMention } from "../ScoreMention";
import { NO_DATA_COLOR } from "./Legend";
import { RoadBar } from "./RoadBar";
import { SegmentMiniMap } from "./SegmentMiniMap";

interface SegmentDetailsPanelProps {
  segment: SegmentProps | null;
  positions: LatLngTuple[];
  layerId: string;
  layerName: string;
  isStaff: boolean;
  onClose: () => void;
}

const formatCoord = ([lat, lon]: LatLngTuple) => `${lat.toFixed(5)}, ${lon.toFixed(5)}`;

/** "Détails du segment": what the person needs to know about the clicked segment. */
export function SegmentDetailsPanel({
  segment,
  positions,
  layerId,
  layerName,
  isStaff,
  onClose,
}: SegmentDetailsPanelProps) {
  const [detail, setDetail] = useState<SegmentDetail | null>(null);
  const [detailState, setDetailState] = useState<"idle" | "loading" | "error">("idle");

  // Infrastructure attributes of the segment (the "factors" found on site).
  useEffect(() => {
    if (!segment) {
      setDetail(null);
      setDetailState("idle");
      return;
    }
    let active = true;
    setDetail(null);
    setDetailState("loading");
    api
      .GET("/segments/{segment_id}", { params: { path: { segment_id: segment.id } } })
      .then(({ data }) => {
        if (!active) return;
        if (data) {
          setDetail(data);
          setDetailState("idle");
        } else {
          setDetailState("error");
        }
      })
      .catch(() => active && setDetailState("error"));
    return () => {
      active = false;
    };
  }, [segment?.id]);

  const title = (
    <div className="details-head">
      <h2>
        <PinIcon size={20} /> Détails du segment
      </h2>
      {segment && (
        <button type="button" className="icon-button" onClick={onClose} aria-label="Fermer les détails du segment">
          <CloseIcon />
        </button>
      )}
    </div>
  );

  if (!segment) {
    return (
      <section className="side-section details-panel" aria-label="Détails du segment">
        {title}
        <p className="details-empty">
          Cliquez sur un segment de la carte, ou sur le nom d'un axe, pour afficher ses détails.
        </p>
      </section>
    );
  }

  const isScoreLayer = layerId === "score_risque";
  // The score number is for staff only: a citizen sees the class and colour.
  const showValue = segment.value !== null && segment.value !== undefined && (!isScoreLayer || isStaff);
  const present = detail?.attributs
    ? BOOLEAN_ATTRIBUTES.filter(({ key }) => Boolean(detail.attributs?.[key]))
    : [];

  return (
    <section className="side-section details-panel" aria-label="Détails du segment" aria-live="polite">
      {title}
      <dl className="kv">
        <div>
          <dt>Route</dt>
          <dd className="accent">{segment.route_code}</dd>
        </div>
        <div>
          <dt>Segment</dt>
          <dd>
            Segment de {Math.round(segment.longueur_m)} m
            <small>
              du PK {segment.pk_debut} au PK {segment.pk_fin}
            </small>
          </dd>
        </div>
        <div>
          <dt>{isScoreLayer ? "Niveau de risque" : layerName}</dt>
          <dd>
            <span className="swatch" style={{ background: segment.color ?? NO_DATA_COLOR }} aria-hidden="true" />
            {segment.classe_label}
            {showValue && <small>Valeur : {segment.value}</small>}
          </dd>
        </div>
        <div>
          <dt>Vitesses</dt>
          <dd>
            Limite {segment.vitesse_limite} km/h, V85 {segment.v85} km/h
          </dd>
        </div>
        <div>
          <dt>Facteurs relevés</dt>
          <dd>
            {detailState === "loading" && <span className="muted">Chargement…</span>}
            {detailState === "error" && <span className="muted">Indisponibles pour le moment.</span>}
            {detailState === "idle" && detail && present.length === 0 && (
              <span className="muted">{detail.attributs ? "Aucun facteur relevé." : "Aucun attribut importé."}</span>
            )}
            {present.length > 0 && (
              <ul className="factor-list">
                {present.map(({ key, label }) => (
                  <li key={key}>{label}</li>
                ))}
              </ul>
            )}
          </dd>
        </div>
        <div>
          <dt>Informations géographiques</dt>
          <dd>
            {positions.length >= 2 ? (
              <>
                Début : {formatCoord(positions[0])}
                <small>Fin : {formatCoord(positions[positions.length - 1])}</small>
              </>
            ) : (
              <span className="muted">Coordonnées indisponibles.</span>
            )}
          </dd>
        </div>
      </dl>

      <SegmentMiniMap key={segment.id} positions={positions} color={segment.color} />
      <RoadBar color={segment.color} lengthM={segment.longueur_m} />

      {isScoreLayer && <ScoreMention />}
      {segment.source && (
        <p className="muted small">
          Source : {segment.source.nom}
          {segment.source.demo ? " (démo)" : ""}
        </p>
      )}
      <Link to={`/segments/${segment.id}`} className="btn btn-primary btn-sm btn-block">
        Ouvrir la fiche complète
      </Link>
    </section>
  );
}
