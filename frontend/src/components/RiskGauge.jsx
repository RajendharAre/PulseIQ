import React from "react";
import { bandMeta, pct } from "../lib/format.js";

/** Circular gauge: arc length is the calibrated probability; colour is the risk band. */
export default function RiskGauge({ probability, band, threshold }) {
  const r = 58;
  const c = 2 * Math.PI * r;
  const meta = bandMeta(band);
  const thresholdAngle = threshold * 360 - 90;
  const tx = 80 + r * Math.cos((thresholdAngle * Math.PI) / 180);
  const ty = 80 + r * Math.sin((thresholdAngle * Math.PI) / 180);
  return (
    <div className="gauge">
      <svg width="160" height="160" viewBox="0 0 160 160" role="img"
           aria-label={`Predicted probability ${pct(probability)}, ${meta.label}`}>
        <circle cx="80" cy="80" r={r} fill="none" stroke="var(--border)" strokeWidth="14" />
        <circle cx="80" cy="80" r={r} fill="none" stroke={meta.color} strokeWidth="14" strokeLinecap="round"
                strokeDasharray={`${probability * c} ${c}`} transform="rotate(-90 80 80)"
                style={{ transition: "stroke-dasharray .6s ease" }} />
        <circle cx={tx} cy={ty} r="5" fill="var(--text)" />
        <text x="80" y="86" textAnchor="middle" fontSize="24" fontWeight="800" fill="var(--text)">
          {pct(probability, 1)}
        </text>
      </svg>
      <div>
        <div className="gauge-value" style={{ color: meta.color }}>{meta.label}</div>
        <div className="gauge-caption">
          Decision threshold {pct(threshold, 0)}. Dark marker shows where it sits on the ring.
        </div>
      </div>
    </div>
  );
}
