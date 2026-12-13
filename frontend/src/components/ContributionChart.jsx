import React from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { shortFeature } from "../lib/format.js";

/** Diverging bars: red pushes the risk estimate up, teal pushes it down. */
export default function ContributionChart({ items }) {
  // Stored as probability deltas; shown as percentage points, which read more naturally for clinicians.
  const data = items.map((d) => ({
    name: shortFeature(d.feature),
    contribution: +(d.contribution * 100).toFixed(3),
    value: d.value,
    baseline: d.baseline,
  }));
  const height = Math.max(240, data.length * 30 + 40);
  return (
    <div style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 24, bottom: 4, left: 8 }}>
          <CartesianGrid horizontal={false} stroke="var(--border)" />
          <XAxis type="number" tickFormatter={(v) => `${v.toFixed(2)}`} stroke="var(--muted)" fontSize={11} label={{ value: "percentage points", position: "insideBottomRight", offset: -4, fontSize: 11, fill: "var(--muted)" }} />
          <YAxis type="category" dataKey="name" width={150} stroke="var(--muted)" fontSize={12} tickLine={false} />
          <Tooltip
            cursor={{ fill: "rgba(15,118,110,.06)" }}
            formatter={(v) => [`${v > 0 ? "+" : ""}${v.toFixed(3)} pp`, "Effect on risk estimate"]}
            labelFormatter={(l) => l}
            contentStyle={{ borderRadius: 10, border: "1px solid var(--border)", fontSize: 12 }}
          />
          <Bar dataKey="contribution" radius={4}>
            {data.map((d, i) => (
              <Cell key={i} fill={d.contribution >= 0 ? "var(--up)" : "var(--down)"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
