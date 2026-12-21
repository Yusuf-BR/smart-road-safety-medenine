/** Small shared UI pieces: spinner, alert, badge. */
import type { ReactNode } from "react";
import { CheckIcon, InfoIcon, WarningIcon } from "./icons";

export function Spinner({ label = "Chargement" }: { label?: string }) {
  return <span className="spinner" role="status" aria-label={label} />;
}

type AlertVariant = "error" | "success" | "info";

const ALERT_ICONS = {
  error: WarningIcon,
  success: CheckIcon,
  info: InfoIcon,
} as const;

/** Message box. Errors are announced at once, other variants politely. */
export function Alert({ variant, children }: { variant: AlertVariant; children: ReactNode }) {
  const Icon = ALERT_ICONS[variant];
  return (
    <div className={`alert alert-${variant}`} role={variant === "error" ? "alert" : "status"}>
      <Icon size={18} />
      <div>{children}</div>
    </div>
  );
}

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "accent"; children: ReactNode }) {
  return <span className={`badge badge-${tone}`}>{children}</span>;
}

/** Two-letter initials of a full name, for avatars. */
export function initials(name: string): string {
  return (
    name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((word) => word[0].toUpperCase())
      .join("") || "?"
  );
}
