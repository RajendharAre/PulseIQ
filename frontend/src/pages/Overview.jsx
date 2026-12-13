import React from "react";
import {
  Bar, BarChart, CartesianGrid, ErrorBar, Legend, Line, LineChart, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import { api } from "../lib/api.js";
import { pct, num } from "../lib/format.js";
import useAsync from "../lib/useAsync.js";
import ConfusionMatrix from "../components/ConfusionMatrix.jsx";
import { Alert, Card, Kpi, Skeleton } from "../components/ui.jsx";

const tooltipStyle = { borderRadius: 10, border: "1px solid var(--border)", fontSize: 12 };

function confidenceHint(metrics, name, format) {
  const interval = metrics.confidence_intervals_95?.[name];
  return interval ? `95% CI ${format(interval.lower)}–${format(interval.upper)}` : "95% CI unavailable";
}

export default function Overview() {
  const model = useAsync(() => api.model(), []);
  const analytics = useAsync(() => api.analytics(14), []);

  if (model.error) return <Alert tone="danger">Could not load the model card: {model.error.message}</Alert>;
  if (model.loading || !model.data) {
    return <div className="grid grid-kpi">{Array.from({ length: 4 }).map((_, i) => <Card key={i}><Skeleton lines={2} /></Card>)}</div>;
  }

  const m = model.data;
  const t = m.test.calibrated_at_threshold;
  const uncal = m.test["uncalibrated_at_0.5"];
  const selectedProcedureAuc = m.nested_cv.selected_procedure_outer_metrics.roc_auc;

  const cvData = Object.entries(m.cv_comparison).map(([name, r]) => ({
    model: name.replace(/_/g, " "),
    "ROC-AUC": +r.roc_auc.mean.toFixed(4),
    "PR-AUC": +r.pr_auc.mean.toFixed(4),
    "ROC-AUC-error": [
      Math.max(0, r.roc_auc.mean - r.roc_auc.ci_95.lower),
      Math.max(0, r.roc_auc.ci_95.upper - r.roc_auc.mean),
    ],
    "PR-AUC-error": [
      Math.max(0, r.pr_auc.mean - r.pr_auc.ci_95.lower),
      Math.max(0, r.pr_auc.ci_95.upper - r.pr_auc.mean),
    ],
  }));

  const reliability = m.reliability.calibrated.mean_predicted.map((p, i) => ({
    predicted: +p.toFixed(3),
    calibrated: +m.reliability.calibrated.observed_frequency[i].toFixed(3),
    uncalibrated: +m.reliability.uncalibrated.observed_frequency[i].toFixed(3),
  }));

  const sweep = m.threshold_sweep.filter((_, i) => i % 2 === 0);

  return (
    <div className="overview-page">
      <section className="model-banner">
        <div className="model-banner-copy">
          <div className="eyebrow">VALIDATION SNAPSHOT</div>
          <h2>Performance on unseen data</h2>
          <p>
            Metrics use the held-out test set. The decision threshold was selected on training data,
            not tuned against these test results.
          </p>
        </div>
        <div className="model-banner-facts">
          <div>
            <span>Selected model</span>
            <strong>{m.model_name.replace(/_/g, " ")}</strong>
          </div>
          <div>
            <span>Test records</span>
            <strong>{m.split.test_rows}</strong>
          </div>
          <div>
            <span>Recall target</span>
            <strong>{pct(m.target_recall, 0)}</strong>
          </div>
        </div>
      </section>

      <div className="section-heading">
        <div>
          <h2>Performance snapshot</h2>
          <p>Discrimination, calibration, operating point, and usage.</p>
        </div>
        <span className="section-meta">Held-out test evaluation</span>
      </div>

      <div className="grid grid-kpi">
        <Kpi label="Recall (test)" value={pct(t.recall)} hint={`${confidenceHint(t, "recall", (v) => pct(v))} · ${t.confusion_matrix.tp} of ${t.confusion_matrix.tp + t.confusion_matrix.fn} malignant cases caught`} />
        <Kpi label="Precision (test)" value={pct(t.precision)} hint={`${confidenceHint(t, "precision", (v) => pct(v))} · ${t.confusion_matrix.fp} false alarms`} />
        <Kpi label="ROC-AUC (test)" value={num(t.roc_auc, 3)} hint={`${confidenceHint(t, "roc_auc", (v) => num(v, 3))} · ranking quality`} />
        <Kpi label="Brier score" value={num(t.brier, 4)} hint={`${confidenceHint(t, "brier", (v) => num(v, 4))} · uncalibrated ${num(uncal.brier, 4)}`} />
        <Kpi label="Decision threshold" value={pct(m.threshold, 0)} hint={`Targets recall ≥ ${pct(m.target_recall, 0)}`} />
        <Kpi label="Predictions logged" value={analytics.data ? analytics.data.total_predictions : "—"} hint="Stored in the audit database" />
      </div>

      <div className="grid grid-2 section">
        <Card title="Model comparison (nested CV)" note={`Selected: ${m.model_name.replace(/_/g, " ")}. Inner-selected procedure ROC-AUC ${num(selectedProcedureAuc.estimate, 3)} (95% CI ${num(selectedProcedureAuc.ci_95.lower, 3)}–${num(selectedProcedureAuc.ci_95.upper, 3)}). ${m.nested_cv.outer_folds}-fold outer evaluation with ${m.nested_cv.inner_folds}-fold tuning.`}>
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <BarChart data={cvData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
                <CartesianGrid vertical={false} stroke="var(--border)" />
                <XAxis dataKey="model" fontSize={11} stroke="var(--muted)" interval={0} tickFormatter={(v) => v.split(" ")[0]} />
                <YAxis domain={[0.9, 1]} fontSize={11} stroke="var(--muted)" />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="ROC-AUC" fill="var(--brand)" radius={[6, 6, 0, 0]}>
                  <ErrorBar dataKey="ROC-AUC-error" direction="y" width={5} strokeWidth={1.5} />
                </Bar>
                <Bar dataKey="PR-AUC" fill="#7dd3c7" radius={[6, 6, 0, 0]}>
                  <ErrorBar dataKey="PR-AUC-error" direction="y" width={5} strokeWidth={1.5} />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Calibration (reliability diagram)" note="A calibrated model's points sit on the diagonal: a predicted 70% should be malignant about 70% of the time.">
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <LineChart data={reliability} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid stroke="var(--border)" />
                <XAxis type="number" dataKey="predicted" domain={[0, 1]} fontSize={11} stroke="var(--muted)" name="Predicted" />
                <YAxis type="number" domain={[0, 1]} fontSize={11} stroke="var(--muted)" name="Observed" />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <ReferenceLine segment={[{ x: 0, y: 0 }, { x: 1, y: 1 }]} stroke="var(--muted)" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="calibrated" name="Calibrated" stroke="var(--brand)" strokeWidth={2.5} dot={{ r: 4 }} />
                <Line type="monotone" dataKey="uncalibrated" name="Uncalibrated" stroke="#94a3b8" strokeWidth={2} strokeDasharray="5 4" dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid grid-2 section">
        <Card title="Threshold trade-off" note={`Chosen at ${pct(m.threshold, 0)}: highest precision that still keeps recall at or above target, chosen on training data only.`}>
          <div style={{ width: "100%", height: 280 }}>
            <ResponsiveContainer>
              <LineChart data={sweep} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid stroke="var(--border)" />
                <XAxis dataKey="threshold" fontSize={11} stroke="var(--muted)" />
                <YAxis domain={[0, 1]} fontSize={11} stroke="var(--muted)" />
                <Tooltip contentStyle={tooltipStyle} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <ReferenceLine x={m.threshold} stroke="var(--band-high)" strokeDasharray="4 4" label={{ value: "threshold", fontSize: 11, fill: "var(--band-high)" }} />
                <Line type="monotone" dataKey="recall" stroke="var(--brand)" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="precision" stroke="var(--accent)" strokeWidth={2.5} dot={false} />
                <Line type="monotone" dataKey="f1" stroke="#a855f7" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="Held-out test confusion matrix" note={`${m.split.test_rows} unseen records, threshold ${pct(m.threshold, 0)}. Specificity ${pct(t.specificity)}.`}>
          <ConfusionMatrix cm={t.confusion_matrix} />
          <p className="card-note" style={{ marginTop: 16 }}>
            Dataset: {m.dataset.n_rows} records, {m.dataset.n_features} features, {pct(m.dataset.positive_rate, 0)} malignant.
            Split {m.split.train_rows}/{m.split.test_rows} stratified, seed {m.seed}.
          </p>
        </Card>
      </div>

      <div className="section">
        <div className="section-title">Live usage</div>
        <div className="grid grid-2">
          <Card title="Predictions per day" note="Last 14 days from the audit log.">
            {analytics.loading && <Skeleton />}
            {analytics.data && analytics.data.daily.length === 0 && <p className="card-note">No assessments yet. Run one from “Assess risk”.</p>}
            {analytics.data && analytics.data.daily.length > 0 && (
              <div style={{ width: "100%", height: 220 }}>
                <ResponsiveContainer>
                  <BarChart data={analytics.data.daily} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="var(--border)" />
                    <XAxis dataKey="day" fontSize={11} stroke="var(--muted)" />
                    <YAxis fontSize={11} stroke="var(--muted)" allowDecimals={false} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="count" name="Assessments" fill="var(--brand)" radius={[6, 6, 0, 0]} maxBarSize={44} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
          <Card title="Risk band distribution" note="Low below 25%, moderate up to the threshold, high at or above it.">
            {analytics.loading && <Skeleton />}
            {analytics.data && (
              <div style={{ width: "100%", height: 220 }}>
                <ResponsiveContainer>
                  <BarChart data={Object.entries(analytics.data.risk_band_counts).map(([band, n]) => ({ band, n }))}
                            margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="var(--border)" />
                    <XAxis dataKey="band" fontSize={12} stroke="var(--muted)" />
                    <YAxis fontSize={11} stroke="var(--muted)" allowDecimals={false} />
                    <Tooltip contentStyle={tooltipStyle} />
                    <Bar dataKey="n" name="Assessments" radius={[8, 8, 0, 0]}
                         fill="var(--brand)" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
}
