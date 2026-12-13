import React, { useEffect, useState } from "react";
import { api } from "../lib/api.js";
import { bandMeta, fieldLabel, num, pct } from "../lib/format.js";
import useAsync from "../lib/useAsync.js";
import ContributionChart from "../components/ContributionChart.jsx";
import RiskGauge from "../components/RiskGauge.jsx";
import { Alert, Card, Chip, Empty, Skeleton } from "../components/ui.jsx";

const PAGE_SIZE = 15;

export default function Patients() {
  const [band, setBand] = useState("");
  const [patientCode, setPatientCode] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [offset, setOffset] = useState(0);
  const [selectedId, setSelectedId] = useState(null);
  useEffect(() => {
    const timer = setTimeout(() => setSearchTerm(patientCode.trim()), 250);
    return () => clearTimeout(timer);
  }, [patientCode]);

  const list = useAsync(
    () => api.predictions({ limit: PAGE_SIZE, offset, riskBand: band, patientCode: searchTerm }),
    [band, offset, searchTerm]
  );

  const total = list.data?.total ?? 0;
  const from = total ? offset + 1 : 0;
  const to = Math.min(offset + PAGE_SIZE, total);
  const hasFilters = Boolean(band || searchTerm);

  return (
    <>
      <Card
        className="predictions-card"
        title="Assessments"
        note="Every prediction is stored with its inputs, probability, threshold and model version for audit."
        action={
          <div className="predictions-filters">
            <input
              className="input predictions-search"
              type="search"
              aria-label="Search patient reference"
              placeholder="Search patient ref"
              maxLength={64}
              value={patientCode}
              onChange={(e) => {
                setPatientCode(e.target.value);
                setOffset(0);
              }}
            />
            <select className="select" aria-label="Filter by risk band" value={band}
                    onChange={(e) => {
                      setBand(e.target.value);
                      setOffset(0);
                    }}>
              <option value="">All risk bands</option>
              <option value="high">High risk</option>
              <option value="moderate">Moderate risk</option>
              <option value="low">Low risk</option>
            </select>
          </div>
        }
      >
        {list.loading && <Skeleton lines={5} />}
        {list.error && <Alert tone="danger">{list.error.message}</Alert>}
        {list.data && list.data.items.length === 0 && (
          <Empty title={hasFilters ? "No matching assessments" : "No assessments yet"}>
            {hasFilters
              ? "Try a different patient reference or risk band, or clear the active filters."
              : "Run one from “Assess risk” and it will appear here."}
          </Empty>
        )}
        {list.data && list.data.items.length > 0 && (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th><th>Time (UTC)</th><th>Patient ref</th><th>Diagnosis</th>
                    <th>Band</th><th className="num">Probability</th>
                  </tr>
                </thead>
                <tbody>
                  {list.data.items.map((p) => (
                    <tr key={p.id} className={p.id === selectedId ? "selected" : ""}
                        onClick={() => setSelectedId(p.id)} tabIndex={0}
                        onKeyDown={(e) => e.key === "Enter" && setSelectedId(p.id)}>
                      <td className="mono">#{p.id}</td>
                      <td>{p.created_at.replace("T", " ").replace("+00:00", "")}</td>
                      <td className="mono">{p.patient_code || "—"}</td>
                      <td style={{ textTransform: "capitalize" }}>{p.predicted_diagnosis}</td>
                      <td><Chip tone={bandMeta(p.risk_band).tone}>{bandMeta(p.risk_band).label}</Chip></td>
                      <td className="num">{pct(p.probability)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="toolbar" style={{ justifyContent: "space-between", marginTop: 14 }}>
              <span className="card-note">Showing {from}–{to} of {total}</span>
              <div className="toolbar">
                <button className="btn btn-ghost btn-sm" disabled={offset === 0}
                        onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>Previous</button>
                <button className="btn btn-ghost btn-sm" disabled={offset + PAGE_SIZE >= total}
                        onClick={() => setOffset(offset + PAGE_SIZE)}>Next</button>
              </div>
            </div>
          </>
        )}
      </Card>

      {selectedId && <DetailDrawer id={selectedId} onClose={() => setSelectedId(null)} />}
    </>
  );
}

function DetailDrawer({ id, onClose }) {
  const detail = useAsync(() => api.prediction(id), [id]);
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="drawer-overlay" onClick={onClose} role="presentation">
      <aside className="drawer" role="dialog" aria-modal="true" aria-label="Assessment detail"
             onClick={(e) => e.stopPropagation()}>
        <div className="toolbar" style={{ justifyContent: "space-between", marginBottom: 16 }}>
          <h2 style={{ fontSize: 20 }}>Assessment #{id}</h2>
          <button className="btn btn-ghost btn-sm" onClick={onClose}>Close</button>
        </div>
        {detail.loading && <Skeleton lines={6} />}
        {detail.error && <Alert tone="danger">{detail.error.message}</Alert>}
        {detail.data && (
          <div className="grid fade-in">
            <Card>
              <RiskGauge probability={detail.data.probability} band={detail.data.risk_band} threshold={detail.data.threshold} />
              <dl className="kv" style={{ marginTop: 18 }}>
                <dt>Recorded</dt><dd>{detail.data.created_at.replace("T", " ").replace("+00:00", " UTC")}</dd>
                <dt>Patient ref</dt><dd className="mono">{detail.data.patient_code || "—"}</dd>
                <dt>Model version</dt><dd>{detail.data.model_version}</dd>
              </dl>
            </Card>
            {detail.data.explanation?.top_features?.length > 0
              ? (
                <Card title="Explanation" note="Top features by effect on this patient’s probability.">
                  <ContributionChart items={detail.data.explanation.top_features} />
                </Card>
              )
              : <Alert>Per-patient explanations are not calculated for batch predictions.</Alert>}
            <Card title="Recorded measurements">
              <div className="table-wrap" style={{ maxHeight: 340, overflowY: "auto" }}>
                <table>
                  <tbody>
                    {Object.entries(detail.data.features).map(([k, v]) => (
                      <tr key={k} style={{ cursor: "default" }}>
                        <td>{fieldLabel(k)} <span className="hint">({k.startsWith("worst") ? "worst" : k.endsWith("error") ? "SE" : "mean"})</span></td>
                        <td className="num">{num(v, 3)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}
      </aside>
    </div>
  );
}
