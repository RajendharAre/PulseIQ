import React, { useMemo, useState } from "react";
import { api } from "../lib/api.js";
import { bandMeta, fieldLabel, groupFeatures, pct, sig } from "../lib/format.js";
import useAsync from "../lib/useAsync.js";
import ContributionChart from "../components/ContributionChart.jsx";
import RiskGauge from "../components/RiskGauge.jsx";
import { Alert, Card, Chip, Empty, Skeleton } from "../components/ui.jsx";

const PATIENT_CODE = /^[A-Za-z0-9_-]{0,64}$/;

export default function Assess() {
  const catalog = useAsync(() => api.features(), []);
  const [values, setValues] = useState({});
  const [patientCode, setPatientCode] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [touched, setTouched] = useState(false);

  const groups = useMemo(() => (catalog.data ? groupFeatures(catalog.data) : null), [catalog.data]);

  const invalid = (name) => {
    const v = values[name];
    if (v === undefined || v === "") return "Required";
    if (!Number.isFinite(Number(v)) || Number(v) < 0) return "Must be a non-negative number";
    return null;
  };
  const allFields = catalog.data ?? [];
  const errors = allFields.map((f) => invalid(f.name)).filter(Boolean);
  const filledCount = allFields.filter((f) => !invalid(f.name)).length;
  const codeOk = PATIENT_CODE.test(patientCode);

  const loadSample = async () => {
    setError(null);
    try {
      const s = await api.sample();
      setValues(Object.fromEntries(Object.entries(s.features).map(([k, v]) => [k, String(v)])));
      setResult(null);
    } catch (e) {
      setError(e.message);
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    setTouched(true);
    if (errors.length || !codeOk) return;
    setSubmitting(true);
    setError(null);
    try {
      const features = Object.fromEntries(allFields.map((f) => [f.name, Number(values[f.name])]));
      setResult(await api.predict(features, patientCode, true));
    } catch (e2) {
      setError(e2.message);
    } finally {
      setSubmitting(false);
    }
  };

  const clear = () => { setValues({}); setResult(null); setError(null); setTouched(false); setPatientCode(""); };

  return (
    <div className="grid assess-layout">
      <form onSubmit={submit} noValidate aria-label="Patient measurements">
        <Card
          title="Patient measurements"
          note="Enter the 30 cell-nucleus measurements from a digitised fine-needle aspirate. Load a real sample to try the model."
          action={
            <div className="toolbar">
              <button type="button" className="btn btn-ghost btn-sm" onClick={loadSample}>Load sample record</button>
              <button type="button" className="btn btn-ghost btn-sm" onClick={clear}>Clear</button>
            </div>
          }
        >
          <div className="field" style={{ maxWidth: 360, marginBottom: 22 }}>
            <label htmlFor="pcode">Patient reference code (optional)</label>
            <input id="pcode" className="input" placeholder="e.g. P-2041" value={patientCode}
                   onChange={(e) => setPatientCode(e.target.value)} aria-invalid={!codeOk}
                   maxLength={64} />
            {!codeOk
              ? <span className="error-text">Letters, digits, “-” and “_” only. Never enter a patient’s name.</span>
              : <span className="hint">Use an internal reference code, not personal identifiers.</span>}
          </div>

          {catalog.loading && <Skeleton lines={6} />}
          {catalog.error && <Alert tone="danger">Could not load the feature catalog: {catalog.error.message}</Alert>}

          {allFields.length > 0 && (
            <div className="assessment-progress">
              <div className="assessment-progress-label">
                <span>Measurement completeness</span>
                <strong>{filledCount} of {allFields.length} valid</strong>
              </div>
              <div
                className="progress-track"
                role="progressbar"
                aria-label="Valid measurements entered"
                aria-valuemin="0"
                aria-valuemax={allFields.length}
                aria-valuenow={filledCount}
              >
                <span style={{ width: `${(filledCount / allFields.length) * 100}%` }} />
              </div>
            </div>
          )}

          {groups && Object.entries(groups).map(([group, feats]) => (
            <div className="feature-group" key={group}>
              <div className="feature-group-title">{group}</div>
              <div className="feature-grid">
                {feats.map((f) => {
                  const id = `f-${f.name.replace(/\s+/g, "-")}`;
                  const err = touched || values[f.name] !== undefined ? invalid(f.name) : null;
                  return (
                    <div className="field" key={f.name}>
                      <label htmlFor={id}>{fieldLabel(f.name)}</label>
                      <input id={id} className="input" inputMode="decimal" type="number" step="any" min="0"
                             value={values[f.name] ?? ""} placeholder={sig(f.median)}
                             aria-invalid={Boolean(err)}
                             onChange={(e) => setValues((v) => ({ ...v, [f.name]: e.target.value }))} />
                      {err ? <span className="error-text">{err}</span>
                           : <span className="hint">Training range {sig(f.min)} – {sig(f.max)}</span>}
                    </div>
                  );
                })}
              </div>
            </div>
          ))}

          <div className="toolbar" style={{ marginTop: 24, justifyContent: "space-between" }}>
            <span className="card-note">
              {touched && errors.length > 0 ? `${errors.length} field(s) need attention.` : `${filledCount} of ${allFields.length} measurements ready.`}
            </span>
            <button className="btn btn-primary" type="submit" disabled={submitting || !catalog.data}>
              {submitting ? "Scoring…" : "Assess risk"}
            </button>
          </div>
        </Card>
      </form>

      <div className="sticky">
        {error && <Alert tone="danger">{error}</Alert>}
        {!result && !error && (
          <Card>
            <Empty title="No assessment yet">
              Fill in the measurements or load a sample, then press <strong>Assess risk</strong>. The result and its
              explanation appear here.
            </Empty>
          </Card>
        )}
        {result && (
          <div className="grid fade-in">
            <Card title="Result" action={<Chip tone={bandMeta(result.risk_band).tone}>{bandMeta(result.risk_band).label}</Chip>}>
              <RiskGauge probability={result.probability} band={result.risk_band} threshold={result.threshold} />
              <dl className="kv" style={{ marginTop: 20 }}>
                <dt>Model</dt><dd>{result.model_name.replace(/_/g, " ")} · v{result.model_version}</dd>
                <dt>Prediction</dt><dd style={{ textTransform: "capitalize" }}>{result.predicted_diagnosis}</dd>
                <dt>Assessment ID</dt><dd className="mono">#{result.id}</dd>
                {result.patient_code && <><dt>Patient ref</dt><dd className="mono">{result.patient_code}</dd></>}
              </dl>
            </Card>

            {result.explanation && (
              <Card title="Why this estimate?" note="Each bar shows how much this one feature moved the probability, compared with a typical (median) patient. Red raises risk, teal lowers it.">
                <div className="contrib-legend" style={{ marginBottom: 8 }}>
                  <span><span className="dot" style={{ background: "var(--up)" }} />Raises risk</span>
                  <span><span className="dot" style={{ background: "var(--down)" }} />Lowers risk</span>
                </div>
                <ContributionChart items={result.explanation.top_features} />
              </Card>
            )}

            <Alert tone="warning">
              This is a research-grade decision-support estimate trained on a public benchmark. It is not a diagnosis.
              Results must be reviewed by a qualified clinician alongside imaging and pathology.
            </Alert>
          </div>
        )}
      </div>
    </div>
  );
}
