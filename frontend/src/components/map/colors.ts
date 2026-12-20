/** Neutral grey for segments without a value (class "non_calcule"). Not a risk class. */
export const NO_DATA_COLOR = "#9AA5B1";

/** True for very dark colours (the "noir" class), which need a light outline. */
export function isDark(hex: string | null | undefined): boolean {
  if (!hex || !/^#[0-9a-f]{6}$/i.test(hex)) return false;
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 < 0.25;
}

/** Black or white text, whichever reads better on the given background colour. */
export function readableTextOn(hex: string | null | undefined): string {
  if (!hex || !/^#[0-9a-f]{6}$/i.test(hex)) return "#ffffff";
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 > 0.6 ? "#0b1b2e" : "#ffffff";
}
