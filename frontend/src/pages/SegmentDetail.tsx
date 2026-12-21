import { useEffect, useMemo, useState } from "react";
import type { ComponentType, CSSProperties } from "react";
import { Link, useParams } from "react-router-dom";
import type { LatLngTuple } from "leaflet";
import type { Geometry } from "geojson";
import { api } from "../api/generated-client";
import { messageFromError, messageFromException } from "../api/errors";
import type {
  Layer,
  RecommendationItem,
  ReportItem,
  RiskDetail,
  SegmentDetail as SegmentDetailData,
  SegmentProps,
} from "../api/types";
import { useAuth } from "../auth/AuthContext";
import { FicheMap } from "../components/fiche/FicheMap";
import { ScoreGauge } from "../components/fiche/ScoreGauge";
import {
  ArrowLeftIcon,
  BarChartIcon,
  CarIcon,
  CheckCircleIcon,
  ConeIcon,
  DatabaseIcon,
  FileTextIcon,
  HistoryIcon,
  LightbulbIcon,
  PinIcon,
  RoadIcon,
  RouteIcon,
  RulerIcon,
  SearchIcon,
  ShieldCheckIcon,
  SpeedIcon,
  StarIcon,
  TrafficLightIcon,
  UsersIcon,
  WarningIcon,
} from "../components/icons";
import { geometryToLatLngs } from "../components/map/geometry";
import { isDark, NO_DATA_COLOR } from "../components/map/colors";
import { BOOLEAN_ATTRIBUTES } from "../domain/attributes";

type TabId = "attributs" | "etoiles" | "sources" | "historique" | "recommandations";

const TABS: { id: TabId; label: string; icon: ComponentType<{ size?: number }> }[] = [
  { id: "attributs", label: "Attributs routiers", icon: WarningIcon },
  { id: "etoiles", label: "Étoiles par usager", icon: StarIcon },
  { id: "sources", label: "Sources des données", icon: DatabaseIcon },
  { id: "historique", label: "Historique des signalements", icon: HistoryIcon },
  { id: "recommandations", label: "Recommandations proposées", icon: LightbulbIcon },
];

/** Short label and icon of each factor of the score, by the key the API sends. */
const FACTORS: Record<string, { label: string; icon: ComponentType<{ size?: number }>; color: string }> = {
  vitesse: { label: "Vitesse retenue", icon: SpeedIcon, color: "#ffb020" },
  obstacles: { label: "Obstacles latéraux", icon: ConeIcon, color: "#ff8a1f" },
  occupants_inverses: { label: "Étoiles occupants", icon: UsersIcon, color: "#3fd07a" },
  accidents: { label: "Densité d'accidents", icon: CarIcon, color: "#ff5252" },
  intersections: { label: "Intersections et piétons", icon: TrafficLightIcon, color: "#ffa534" },
  signalements: { label: "Signalements validés", icon: ShieldCheckIcon, color: "#3fd07a" },
};

const STATUS_LABELS: Record<string, string> = {
  proposee: "Proposée",
  validee: "Validée",
  rejetee: "Rejetée",
  en_attente: "En attente",
  valide: "Validé",
  rejete: "Rejeté",
  en_cours: "En cours",
  resolu: "Résolu",
};

const dateFormat = new Intl.DateTimeFormat("fr-FR", { day: "2-digit", month: "2-digit", year: "numeric" });
const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
const status = (value: string) => STATUS_LABELS[value] ?? value.replace(/_/g, " ");

function formatLength(meters: number): string {
  return meters >= 1000 ? `${(meters / 1000).toFixed(1).replace(".", ",")} km` : `${Math.round(meters)} m`;
}

/** Colour of a factor bar: the class colour of the score layer matching its value. */
function barColor(value: number, legend: Layer["legend"]): string {
  const sorted = [...legend].sort((a, b) => a.classe_index - b.classe_index);
  if (sorted.length === 0) return "#38bdf8";
  return sorted[Math.min(sorted.length - 1, Math.floor(value * sorted.length))].color;
}

function Kpi({ icon, label, value, tone }: { icon: React.ReactNode; label: string; value: string; tone?: string }) {
  return (
    <div className={tone ? "fkpi fkpi-tone" : "fkpi"} style={tone ? ({ "--tone": tone } as CSSProperties) : undefined}>
      <span className="fkpi-icon" aria-hidden="true">
        {icon}
      </span>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
      </div>
    </div>
  );
}

function Loading() {
  return (
    <div className="fiche-body" aria-busy="true" aria-label="Chargement de la fiche">
      <div className="fskeleton" style={{ height: "3.4em", width: "40%" }} />
      <div className="fiche-kpis">
        {[0, 1, 2, 3, 4].map((i) => (
          <div key={i} className="fskeleton" style={{ height: "5em" }} />
        ))}
      </div>
      <div className="fskeleton" style={{ height: "20em" }} />
    </div>
  );
}

/** "Fiche détaillée du segment": facts, map, global score, analysis of the six factors, tabs. */
export function SegmentDetail() {
  const { id } = useParams();
  const { hasRole } = useAuth();
  const isStaff = hasRole("admin", "responsable");

  const [segment, setSegment] = useState<SegmentDetailData | null>(null);
  const [layers, setLayers] = useState<Layer[]>([]);
  const [positions, setPositions] = useState<LatLngTuple[]>([]);
  const [risk, setRisk] = useState<RiskDetail | null>(null);
  const [recommendations, setRecommendations] = useState<RecommendationItem[] | null>(null);
  const [reports, setReports] = useState<ReportItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<TabId>("attributs");

  // The segment itself and the legends.
  useEffect(() => {
    const segmentId = Number(id);
    setSegment(null);
    setPositions([]);
    setRisk(null);
    setRecommendations(null);
    setReports(null);
    setTab("attributs");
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

  // What depends on the segment: its line, the factors, the recommendations and the reports.
  useEffect(() => {
    if (!segment) return;
    let active = true;
    const ignore = () => {
      // Each block shows its own "unavailable" message.
    };

    api
      .GET("/segments", { params: { query: { route: segment.route, layer: "score_risque" } } })
      .then(({ data }) => {
        if (!active || !data) return;
        const feature = data.features.find((item) => (item.properties as SegmentProps).id === segment.id);
        if (feature) setPositions(geometryToLatLngs(feature.geometry as unknown as Geometry));
      })
      .catch(ignore);

    if (isStaff) {
      api
        .GET("/risk/segments/{segment_id}", { params: { path: { segment_id: segment.id } } })
        .then(({ data }) => active && data && setRisk(data))
        .catch(ignore);
      api
        .GET("/recommendations", { params: { query: { segment_id: segment.id, limit: 20 } } })
        .then(({ data }) => active && data && setRecommendations(data.items))
        .catch(ignore);
      api
        .GET("/reports", { params: { query: { limit: 100 } } })
        .then(({ data }) => active && data && setReports(data.items.filter((item) => item.segment_id === segment.id)))
        .catch(ignore);
    } else {
      api
        .GET("/reports/mine", { params: { query: { limit: 100 } } })
        .then(({ data }) => active && data && setReports(data.items.filter((item) => item.segment_id === segment.id)))
        .catch(ignore);
    }
    return () => {
      active = false;
    };
  }, [segment, isStaff]);

  const scoreLayer = layers.find((layer) => layer.id === "score_risque");
  const legend = useMemo(() => scoreLayer?.legend ?? [], [scoreLayer]);
  const densityNote = layers.find((layer) => layer.id === "densite_risque")?.message_usage;
  const collectiveNote = layers.find((layer) => layer.id === "risque_collectif")?.message_usage;

  const backLink = (
    <Link to="/" className="fiche-back">
      <ArrowLeftIcon size={16} /> Retour à la carte
    </Link>
  );

  if (loading) return <Loading />;
  if (error || !segment) {
    return (
      <div className="fiche-body">
        <div className="fiche-title">
          <h1>
            <FileTextIcon size={30} /> Fiche détaillée du segment
          </h1>
          {backLink}
        </div>
        <p role="alert" className="fiche-alert">
          {error ?? "Segment introuvable."}
        </p>
      </div>
    );
  }

  const score = segment.score;
  const classColor = score.color ?? NO_DATA_COLOR;
  const tone = isDark(classColor) ? "#ffffff" : classColor;
  const classIndex = legend.find((item) => item.label === score.classe_label)?.classe_index ?? null;
  const attributes = segment.attributs;
  const present = attributes ? BOOLEAN_ATTRIBUTES.filter(({ key }) => Boolean(attributes[key])) : [];
  const centroid: LatLngTuple = [segment.centroid.lat, segment.centroid.lon];

  const attributeRows: [string, string][] = [
    ["Axe routier", segment.route],
    ["Vitesse limite", `${segment.vitesse_limite} km/h`],
    ["Vitesse V85", `${segment.v85} km/h`],
    ["Découpage", segment.segmente_100m ? "Segment de 100 m" : "Longueur variable"],
    ...BOOLEAN_ATTRIBUTES.map(({ key, label }): [string, string] => [label, attributes ? (attributes[key] ? "Oui" : "Non") : "—"]),
    [
      "Largeur de traversée piétonne",
      attributes && attributes.traversee_pieton_m !== null && attributes.traversee_pieton_m !== undefined
        ? `${attributes.traversee_pieton_m} m`
        : "Non renseignée",
    ],
  ];
  const mainRecommendations = (recommendations ?? []).slice(0, 3);

  return (
    <div className="fiche-body">
      <div className="fiche-title">
        <h1>
          <FileTextIcon size={30} /> Fiche détaillée du segment
        </h1>
        {backLink}
      </div>

      <div className="fiche-kpis">
        <Kpi icon={<RoadIcon size={40} />} label="Identifiant du segment" value={segment.code} />
        <Kpi icon={<RouteIcon size={40} />} label="Axe routier" value={segment.route} />
        <Kpi icon={<RulerIcon size={40} />} label="Longueur du segment" value={formatLength(segment.longueur_m)} />
        <Kpi
          icon={<SpeedIcon size={40} />}
          label="Vitesse retenue"
          value={segment.vitesse_retenue !== null && segment.vitesse_retenue !== undefined ? `${segment.vitesse_retenue} km/h` : "—"}
        />
        <Kpi icon={<WarningIcon size={40} />} label="Classe de risque" value={capitalize(score.classe_label)} tone={tone} />
      </div>

      <div className="fiche-panels">
        <section className="fcard fmap-card" aria-label="Aperçu géographique">
          <h2>
            <PinIcon size={22} /> Aperçu géographique
          </h2>
          <FicheMap positions={positions} center={centroid} />
        </section>

        <section className="fcard" aria-label="Score de risque global">
          <h2>
            <BarChartIcon size={22} /> Score de risque global
          </h2>
          <ScoreGauge value={score.valeur ?? null} classIndex={classIndex} classLabel={capitalize(score.classe_label)} legend={legend} />
          <p className="fscore-pill" style={{ background: classColor, color: isDark(classColor) ? "#ffffff" : "#1b0b0b" }}>
            <WarningIcon size={20} /> Risque {score.classe_label}
          </p>
          <ul className="fscore-legend">
            {legend.map((item) => (
              <li key={item.classe_index}>
                <span className="dot" style={{ background: item.color }} aria-hidden="true" />
                <span>
                  {capitalize(item.label)}
                  <small>{item.meaning}</small>
                </span>
              </li>
            ))}
          </ul>
        </section>

        <section className="fcard" aria-label="Analyse des risques">
          <h2>
            <SearchIcon size={22} /> Analyse des risques
          </h2>
          {risk ? (
            <ul className="ffactors">
              {risk.facteurs.map((factor) => {
                const meta = FACTORS[factor.key];
                const Icon = meta?.icon ?? BarChartIcon;
                const value = factor.valeur_normalisee;
                const percent = value === null || value === undefined ? null : Math.round(value * 100);
                return (
                  <li key={factor.key}>
                    <span className="ffactor-icon" style={{ color: meta?.color }} aria-hidden="true">
                      <Icon size={26} />
                    </span>
                    <span>{meta?.label ?? factor.libelle}</span>
                    <span className="ffactor-bar" aria-hidden="true">
                      {percent !== null && <i style={{ width: `${percent}%`, background: barColor(value as number, legend) }} />}
                    </span>
                    <strong>{percent === null ? "—" : `${percent} / 100`}</strong>
                  </li>
                );
              })}
            </ul>
          ) : isStaff ? (
            <p className="fmuted">Détail du score indisponible pour le moment.</p>
          ) : (
            <>
              <p className="fmuted">Le détail du score est réservé au personnel. Voici les facteurs relevés sur ce segment :</p>
              <ul className="fattrs">
                {present.length === 0 ? <li>Aucun facteur relevé.</li> : present.map(({ key, label }) => <li key={key}>{label}</li>)}
              </ul>
            </>
          )}
        </section>
      </div>

      <div className="ftabs" role="tablist" aria-label="Informations du segment">
        {TABS.map(({ id: tabId, label, icon: Icon }) => (
          <button
            key={tabId}
            type="button"
            role="tab"
            id={`tab-${tabId}`}
            aria-selected={tab === tabId}
            aria-controls={`panel-${tabId}`}
            className={tab === tabId ? "ftab-button is-active" : "ftab-button"}
            onClick={() => setTab(tabId)}
          >
            <Icon size={20} />
            <span>{label}</span>
          </button>
        ))}
      </div>

      <div className="fiche-lower">
        <section className="fcard fpanel" role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
          {tab === "attributs" && (
            <>
              <dl className="ftable">
                {attributeRows.map(([label, value]) => (
                  <div key={label}>
                    <dt>{label}</dt>
                    <dd>{value}</dd>
                  </div>
                ))}
              </dl>
              {attributes && (
                <div className="fmetrics">
                  <div>
                    <h3>Densité de risque (infrastructure)</h3>
                    <p>
                      <strong>{attributes.densite_accidents_fsi_km_an}</strong> F&amp;SI/km/an
                    </p>
                    {densityNote && <small>{densityNote}</small>}
                  </div>
                  <div>
                    <h3>Risque collectif (comportement)</h3>
                    <p>
                      <strong>{attributes.risque_collectif}</strong>
                    </p>
                    {collectiveNote && <small>{collectiveNote}</small>}
                  </div>
                </div>
              )}
              {!attributes && <p className="fmuted">Aucun attribut importé pour ce segment.</p>}
            </>
          )}

          {tab === "etoiles" && (
            <>
              <p className="fmuted">Star Rating importé, en lecture seule : la plateforme ne le recalcule jamais.</p>
              {segment.stars.length === 0 ? (
                <p>Aucun Star Rating importé pour ce segment.</p>
              ) : (
                <table className="fdata">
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
                          <span className="fstars" role="img" aria-label={`${row.nombre_etoiles} étoiles sur 5`}>
                            {"★".repeat(row.nombre_etoiles)}
                            <i>{"★".repeat(Math.max(0, 5 - row.nombre_etoiles))}</i>
                          </span>
                        </td>
                        <td>{row.source_donnee?.nom ?? row.source}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </>
          )}

          {tab === "sources" && (
            <ul className="fsources">
              {segment.sources.map((source) => (
                <li key={`${source.nom}-${source.version}`}>
                  <strong>{source.nom}</strong>
                  <span>
                    Version {source.version}
                    {source.date ? `, ${source.date}` : ""}
                    {source.demo ? ", données de démonstration" : ""}
                  </span>
                </li>
              ))}
              {segment.donnees_demo && <li className="fmuted">Les données de ce segment sont des données de démonstration.</li>}
            </ul>
          )}

          {tab === "historique" &&
            (reports === null ? (
              <p className="fmuted">Historique indisponible pour le moment.</p>
            ) : reports.length === 0 ? (
              <p>Aucun signalement sur ce segment{isStaff ? "" : " parmi les vôtres"}.</p>
            ) : (
              <ul className="fhistory">
                {reports.map((report) => (
                  <li key={report.id}>
                    <span className="fhistory-date">{report.created_at ? dateFormat.format(new Date(report.created_at)) : "—"}</span>
                    <span>
                      <strong>{capitalize(report.categorie.replace(/_/g, " "))}</strong>
                      <small>{report.description}</small>
                    </span>
                    <span className="fbadge">{status(report.statut)}</span>
                  </li>
                ))}
              </ul>
            ))}

          {tab === "recommandations" &&
            (!isStaff ? (
              <p className="fmuted">Les recommandations sont réservées au personnel.</p>
            ) : recommendations === null ? (
              <p className="fmuted">Recommandations indisponibles pour le moment.</p>
            ) : recommendations.length === 0 ? (
              <p>Aucune recommandation pour ce segment.</p>
            ) : (
              <ul className="freco-list">
                {recommendations.map((item) => (
                  <li key={item.id}>
                    <strong>{item.contre_mesure?.libelle ?? "Sans contre-mesure chiffrée"}</strong>
                    <small>{item.justification}</small>
                    <span>
                      <i className="fbadge">{status(item.statut)}</i>
                      <i className="fmuted">{item.bcr_label}</i>
                    </span>
                  </li>
                ))}
              </ul>
            ))}
        </section>

        <section className="fcard freco" aria-label="Recommandations principales">
          <h2>
            <LightbulbIcon size={22} /> Recommandations principales
          </h2>
          {!isStaff ? (
            <p className="fmuted">Les recommandations sont réservées au personnel.</p>
          ) : recommendations === null ? (
            <p className="fmuted">Indisponibles pour le moment.</p>
          ) : mainRecommendations.length === 0 ? (
            <p className="fmuted">Aucune recommandation générée pour ce segment.</p>
          ) : (
            <ul>
              {mainRecommendations.map((item) => (
                <li key={item.id}>
                  <CheckCircleIcon size={22} />
                  <span>{item.contre_mesure?.libelle ?? item.justification}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
