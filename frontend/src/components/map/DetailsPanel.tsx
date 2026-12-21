import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import type { LatLngTuple } from "leaflet";
import { api } from "../../api/generated-client";
import type { Layer, RiskDetail, SegmentDetail, SegmentProps } from "../../api/types";
import { BOOLEAN_ATTRIBUTES } from "../../domain/attributes";
import { CheckCircleIcon, CloseIcon, InfoIcon, RoadIcon, RulerIcon, TrophyIcon, WarningIcon } from "../icons";
import { NO_DATA_COLOR, readableTextOn } from "./colors";
import { SegmentMiniMap } from "./SegmentMiniMap";

interface DetailsPanelProps {
  segment: SegmentProps | null;
  positions: LatLngTuple[];
  isStaff: boolean;
  /** Legend of the score layer: its colours paint the factor bars (CR-04). */
  scoreLegend: Layer["legend"];
  onClose: () => void;
}

function formatLength(meters: number): string {
  return meters >= 1000 ? `${(meters / 1000).toFixed(1).replace(".", ",")} km` : `${Math.round(meters)} m`;
}

/** Colour of a factor bar: the class colour of the score layer matching its value. */
function barColor(value: number, legend: Layer["legend"]): string {
  const sorted = [...legend].sort((a, b) => a.classe_index - b.classe_index);
  if (sorted.length === 0) return "#38bdf8";
  return sorted[Math.min(sorted.length - 1, Math.floor(value * sorted.length))].color;
}

function Row({ icon, label, children }: { icon: ReactNode; label: string; children: ReactNode }) {
  return (
    <div className="ck-row">
      <span className="ck-row-icon" aria-hidden="true">
        {icon}
      </span>
      <dt>{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}

/** "Détails du segment": the facts, the class and the six factors of the score. */
export function DetailsPanel({ segment, positions, isStaff, scoreLegend, onClose }: DetailsPanelProps) {
  const [detail, setDetail] = useState<SegmentDetail | null>(null);
  const [risk, setRisk] = useState<RiskDetail | null>(null);
  const [state, setState] = useState<"idle" | "loading" | "error">("idle");

  useEffect(() => {
    if (!segment) {
      setDetail(null);
      setRisk(null);
      setState("idle");
      return;
    }
    let active = true;
    setDetail(null);
    setRisk(null);
    setState("loading");
    const detailRequest = api.GET("/segments/{segment_id}", { params: { path: { segment_id: segment.id } } });
    // The explanation of the score is for staff only.
    const riskRequest = isStaff
      ? api.GET("/risk/segments/{segment_id}", { params: { path: { segment_id: segment.id } } })
      : Promise.resolve(null);
    Promise.all([detailRequest, riskRequest])
      .then(([detailResult, riskResult]) => {
        if (!active) return;
        if (detailResult.data) setDetail(detailResult.data);
        if (riskResult && riskResult.data) setRisk(riskResult.data);
        setState(detailResult.data ? "idle" : "error");
      })
      .catch(() => active && setState("error"));
    return () => {
      active = false;
    };
  }, [segment?.id, isStaff]);

  const header = (
    <div className="ck-details-head">
      <h2>
        <InfoIcon size={22} /> Détails du segment
      </h2>
      <button type="button" className="ck-close" onClick={onClose} aria-label="Fermer les détails du segment">
        <CloseIcon size={20} />
      </button>
    </div>
  );

  if (!segment) {
    return (
      <section className="ck-details" aria-label="Détails du segment">
        {header}
        <p className="ck-details-empty">
          Cliquez sur un segment de la carte, ou sur le nom d'un axe, pour afficher ses détails.
        </p>
      </section>
    );
  }

  const scoreClass = detail?.score;
  const classColor = scoreClass?.color ?? segment.color ?? NO_DATA_COLOR;
  const presentAttributes = detail?.attributs
    ? BOOLEAN_ATTRIBUTES.filter(({ key }) => Boolean(detail.attributs?.[key]))
    : [];

  return (
    <section className="ck-details" aria-label="Détails du segment" aria-live="polite">
      {header}
      <div className="ck-details-body">
        <SegmentMiniMap key={segment.id} positions={positions} color={segment.color} />

        <dl className="ck-rows">
          <Row icon={<CheckCircleIcon size={18} />} label="Identifiant du segment">
            {detail?.code ?? `#${segment.id}`}
          </Row>
          <Row icon={<RoadIcon size={18} />} label="Axe routier">
            {segment.route_code}
          </Row>
          <Row icon={<RulerIcon size={18} />} label="Longueur">
            {formatLength(segment.longueur_m)}
          </Row>
          <Row icon={<WarningIcon size={18} />} label="Classe de risque">
            {scoreClass ? (
              <span className="ck-pill" style={{ background: classColor, color: readableTextOn(classColor) }}>
                {scoreClass.classe_label}
              </span>
            ) : (
              <span className="muted">{state === "loading" ? "Chargement…" : "—"}</span>
            )}
          </Row>
          {scoreClass && scoreClass.valeur !== null && scoreClass.valeur !== undefined && (
            <Row icon={<TrophyIcon size={18} />} label="Score de risque">
              {scoreClass.valeur} / 100
            </Row>
          )}
        </dl>

        <h3 className="ck-factors-title">{risk ? "Facteurs de risque" : "Facteurs relevés"}</h3>
        {state === "error" && <p className="ck-details-empty">Détails indisponibles pour le moment.</p>}
        {risk ? (
          <ul className="ck-factors">
            {risk.facteurs.map((factor) => {
              const value = factor.valeur_normalisee;
              const percent = value === null || value === undefined ? null : Math.round(value * 100);
              return (
                <li key={factor.key}>
                  <span>{factor.libelle}</span>
                  <span className="ck-bar" aria-hidden="true">
                    {percent !== null && (
                      <i style={{ width: `${percent}%`, background: barColor(value as number, scoreLegend) }} />
                    )}
                  </span>
                  <strong>{percent === null ? "—" : `${percent} %`}</strong>
                </li>
              );
            })}
          </ul>
        ) : (
          state !== "error" &&
          (presentAttributes.length > 0 ? (
            <ul className="ck-attrs">
              {presentAttributes.map(({ key, label }) => (
                <li key={key}>{label}</li>
              ))}
            </ul>
          ) : (
            <p className="ck-details-empty">{state === "loading" ? "Chargement…" : "Aucun facteur relevé."}</p>
          ))
        )}

        <Link to={`/segments/${segment.id}`} className="ck-link">
          Ouvrir la fiche complète
        </Link>
      </div>
    </section>
  );
}
