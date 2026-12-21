import { useMethodology } from "../hooks/useMethodology";
import { WarningIcon } from "./icons";

/**
 * CR-03: the mention that must appear wherever a risk score is shown.
 * The wording comes from the API, never from this file.
 */
export function ScoreMention() {
  const methodology = useMethodology();
  if (!methodology) return null;
  const text = methodology.mention;
  return (
    <p className="callout" role="note">
      <WarningIcon size={18} />
      <span>{text.charAt(0).toUpperCase() + text.slice(1)}.</span>
    </p>
  );
}
