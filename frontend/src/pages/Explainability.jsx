import React from "react";
import { Bar, BarChart, CartesianGrid, Cell, ErrorBar, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api.js";
import { num } from "../lib/format.js";
import useAsync from "../lib/useAsync.js";
import { Alert, Card, Skeleton } from "../components/ui.jsx";

export default function Explainability() {
  const imp = useAsync(() => api.importance(), []);
  if (imp.error) return <Alert tone="danger">{imp.error.message}</Alert>;
  if (imp.loading || !imp.data) return <Card><Skeleton lines={8} /></Card>;

  const top = imp.data.slice(0, 15).map((d) => ({
    name: d.feature,
    value: Math.max(d.importance_mean, 0),
    err: d.importance_std,
  }));
  const max = Math.max(...top.map((d) => d.value), 1e-9);

  return (
    <div className="grid assess-layout">
      <Card title="Top 15 features (permutation importance)"
            note="How much the held-out ROC-AUC drops when a feature’s values are shuffled. Bigger drop means the model relies on that feature more.">
        <div style={{ width: "100%", height: 480 }}>
          <ResponsiveContainer>
            <BarChart data={top} layout="vertical" margin={{ top: 4, right: 24, bottom: 4, left: 8 }}>
              <CartesianGrid horizontal={false} stroke="var(--border)" />
              <XAxis type="number" fontSize={11} stroke="var(--muted)" tickFormatter={(v) => v.toFixed(3)} />
              <YAxis type="category" dataKey="name" width={170} fontSize={12} stroke="var(--muted)" tickLine={false} />
              <Tooltip formatter={(v) => [num(v, 4), "ROC-AUC drop"]} contentStyle={{ borderRadius: 10, fontSize: 12 }} />
              <Bar dataKey="value" radius={4}>
                {top.map((d, i) => (
                  <Cell key={i} fill={`rgba(15,118,110,${0.35 + 0.65 * (d.value / max)})`} />
                ))}
                <ErrorBar dataKey="err" width={4} stroke="var(--text)" />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <div className="grid">
        <Card title="How to read these explanations">
          <div className="grid" style={{ gap: 12, fontSize: 13.5, lineHeight: 1.6, color: "var(--muted)" }}>
            <p><strong style={{ color: "var(--text)" }}>Global view (this page).</strong> Permutation importance is computed on the held-out test set. It answers “which measurements does the model depend on overall?”</p>
            <p><strong style={{ color: "var(--text)" }}>Per-patient view (Assess risk).</strong> Occlusion replaces one feature with a typical value and measures how the probability moves. It answers “why did this patient get this score?”</p>
            <p><strong style={{ color: "var(--text)" }}>Limits.</strong> Explanations describe the model, not biology. Correlated features (for example radius, perimeter and area) share credit, so individual rankings should be read as groups.</p>
          </div>
        </Card>
        <Card title="Method" note="Both methods are model-agnostic, so they apply unchanged to the calibrated stacking ensemble.">
          <dl className="kv">
            <dt>Global</dt><dd>Permutation, 10 repeats</dd>
            <dt>Per patient</dt><dd>Occlusion vs. median</dd>
            <dt>Features shown</dt><dd>{imp.data.length}</dd>
          </dl>
        </Card>
      </div>
    </div>
  );
}
