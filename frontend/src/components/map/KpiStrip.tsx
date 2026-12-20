import type { ReactNode } from "react";
import { LayersIcon, RoadIcon, ShieldCheckIcon, WarningIcon } from "../icons";

interface KpiStripProps {
  axes: number | null;
  segments: number | null;
  reports: number | null;
  share3Stars: number | null;
  showReports: boolean;
}

function Kpi({ icon, color, value, label }: { icon: ReactNode; color: string; value: string; label: string }) {
  return (
    <div className="ck-kpi">
      <span className="ck-kpi-icon" style={{ color }} aria-hidden="true">
        {icon}
      </span>
      <div>
        <strong>{value}</strong>
        <span>{label}</span>
      </div>
    </div>
  );
}

const show = (value: number | null, suffix = "") => (value === null ? "—" : `${value}${suffix}`);

/** Four figures under the map. Reports are for staff only. */
export function KpiStrip({ axes, segments, reports, share3Stars, showReports }: KpiStripProps) {
  return (
    <div className="ck-kpis" role="group" aria-label="Chiffres clés du réseau">
      <Kpi icon={<RoadIcon size={38} />} color="#3db8ff" value={show(axes)} label="Axes routiers" />
      <Kpi icon={<LayersIcon size={38} />} color="#3db8ff" value={show(segments)} label="Segments analysés" />
      {showReports && (
        <Kpi icon={<WarningIcon size={38} />} color="#ffb020" value={show(reports)} label="Signalements citoyens" />
      )}
      <Kpi icon={<ShieldCheckIcon size={38} />} color="#3db8ff" value={show(share3Stars, " %")} label="Voies à 3 étoiles et +" />
    </div>
  );
}
