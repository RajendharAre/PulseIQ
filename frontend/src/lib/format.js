/** Pure presentation helpers (unit-tested in src/lib/format.test.js). */

export function pct(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return `${(value * 100).toFixed(digits)}%`;
}

export function num(value, digits = 3) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return Number(value).toFixed(digits);
}

export const BAND_META = {
  low: { label: "Low risk", color: "var(--band-low)", tone: "success" },
  moderate: { label: "Moderate risk", color: "var(--band-moderate)", tone: "warning" },
  high: { label: "High risk", color: "var(--band-high)", tone: "danger" },
};

export function bandMeta(band) {
  return BAND_META[band] ?? { label: band, color: "var(--muted)", tone: "neutral" };
}

/** Groups the 30 WDBC features into the three families used in the input form. */
export function groupFeatures(features) {
  const groups = { Mean: [], "Standard error": [], Worst: [] };
  for (const f of features) {
    if (f.name.startsWith("mean ")) groups.Mean.push(f);
    else if (f.name.endsWith(" error")) groups["Standard error"].push(f);
    else if (f.name.startsWith("worst ")) groups.Worst.push(f);
  }
  return groups;
}

export function shortFeature(name) {
  return name.replace(/^(mean|worst) /, "").replace(/ error$/, " (SE)");
}

export function fieldLabel(name) {
  return name.replace(/^(mean|worst) /, "").replace(/ error$/, "");
}

/** Feature values span 0.0001 to 4000, so ranges use significant figures rather than fixed decimals. */
export function sig(value) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  const v = Number(value);
  if (v === 0) return "0";
  return Math.abs(v) < 1 ? v.toPrecision(3) : v.toFixed(1);
}
