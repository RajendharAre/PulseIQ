import React, { useRef, useState } from "react";
import { api } from "../lib/api.js";
import { createBatchResultsCsv, createBatchTemplateCsv } from "../lib/batchCsv.js";
import { bandMeta, pct } from "../lib/format.js";
import useAsync from "../lib/useAsync.js";
import { Alert, Card, Chip, Empty, Skeleton } from "../components/ui.jsx";

const MAX_FILE_BYTES = 2 * 1024 * 1024;
const PREVIEW_LIMIT = 12;

function downloadCsv(filename, contents) {
  const url = URL.createObjectURL(new Blob([contents], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function BatchPredict() {
  const catalog = useAsync(() => api.features(), []);
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [csv, setCsv] = useState("");
  const [validation, setValidation] = useState(null);
  const [result, setResult] = useState(null);
  const [validating, setValidating] = useState(false);
  const [scoring, setScoring] = useState(false);
  const [error, setError] = useState(null);

  const selectFile = async (event) => {
    const selected = event.target.files?.[0] ?? null;
    setFile(selected);
    setCsv("");
    setValidation(null);
    setResult(null);
    setError(null);
    if (!selected) return;
    if (!selected.name.toLowerCase().endsWith(".csv")) {
      setError("Choose a .csv file.");
      return;
    }
    if (selected.size > MAX_FILE_BYTES) {
      setError("CSV files must be 2 MB or smaller.");
      return;
    }

    setValidating(true);
    try {
      const contents = await selected.text();
      const checked = await api.validateBatch(contents);
      setCsv(contents);
      setValidation(checked);
    } catch (e) {
      setError(e.message);
    } finally {
      setValidating(false);
    }
  };

  const clear = () => {
    setFile(null);
    setCsv("");
    setValidation(null);
    setResult(null);
    setError(null);
    if (inputRef.current) inputRef.current.value = "";
  };

  const downloadTemplate = () => {
    if (!catalog.data) return;
    downloadCsv(
      "pulseiq-batch-template.csv",
      createBatchTemplateCsv(catalog.data.map((feature) => feature.name))
    );
  };

  const scoreBatch = async () => {
    setScoring(true);
    setError(null);
    try {
      setResult(await api.predictBatch(csv));
    } catch (e) {
      setError(e.message);
    } finally {
      setScoring(false);
    }
  };

  const downloadResults = () => {
    if (!result || !catalog.data) return;
    downloadCsv(
      "pulseiq-batch-results.csv",
      createBatchResultsCsv(result, catalog.data.map((feature) => feature.name))
    );
  };

  const previewRows = validation?.rows.slice(0, PREVIEW_LIMIT) ?? [];

  return (
    <div className="batch-page">
      <Alert tone="warning">
        Research decision support only, not a diagnosis. Upload measurements only when you are authorized to process them.
        The CSV file itself is not retained; successful rows are stored in assessment history with their measurements.
      </Alert>

      <Card
        title="Upload measurement CSV"
        note="Use the WDBC feature names exactly as the column headers. patient_code is optional; do not include names or other direct identifiers."
        action={
          <button type="button" className="btn btn-ghost btn-sm" onClick={downloadTemplate} disabled={!catalog.data}>
            Download CSV template
          </button>
        }
      >
        {catalog.loading && <Skeleton lines={2} />}
        {catalog.error && <Alert tone="danger">Could not load the feature list: {catalog.error.message}</Alert>}
        <div className="batch-upload">
          <div className="field">
            <label htmlFor="batch-file">CSV file · up to 500 records / 2 MB</label>
            <input
              ref={inputRef}
              id="batch-file"
              className="input batch-file-input"
              type="file"
              accept=".csv,text/csv"
              onChange={selectFile}
            />
            <span className="hint">UTF-8 CSV. Each data row needs all 30 measurement columns.</span>
          </div>
          {file && (
            <button type="button" className="btn btn-ghost btn-sm" onClick={clear}>
              Clear file
            </button>
          )}
        </div>
      </Card>

      {error && <Alert tone="danger">{error}</Alert>}

      {validating && <Card><Skeleton lines={3} /></Card>}

      {validation && (
        <Card
          title="Validation preview"
          note={`Showing ${Math.min(validation.total_rows, PREVIEW_LIMIT)} of ${validation.total_rows} CSV data rows.`}
          action={
            <div className="toolbar">
              <Chip tone="success">{validation.valid_rows} ready</Chip>
              {validation.invalid_rows > 0 && <Chip tone="danger">{validation.invalid_rows} with errors</Chip>}
            </div>
          }
        >
          <div className="batch-summary">
            <div><span>Total rows</span><strong>{validation.total_rows}</strong></div>
            <div><span>Ready to score</span><strong>{validation.valid_rows}</strong></div>
            <div><span>Rows to review</span><strong>{validation.invalid_rows}</strong></div>
          </div>
          <div className="table-wrap batch-table-wrap">
            <table>
              <thead>
                <tr><th>CSV row</th><th>Patient ref</th><th>Status</th><th>Validation</th></tr>
              </thead>
              <tbody>
                {previewRows.map((row) => (
                  <tr key={row.row_number} className="batch-row">
                    <td>{row.row_number}</td>
                    <td className="mono">{row.patient_code || "—"}</td>
                    <td><Chip tone={row.valid ? "success" : "danger"}>{row.valid ? "Ready" : "Invalid"}</Chip></td>
                    <td>{row.error || "All required measurements are valid."}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="toolbar batch-actions">
            <span className="card-note">Valid rows will be added to assessment history. Invalid rows are skipped.</span>
            <button
              type="button"
              className="btn btn-primary"
              onClick={scoreBatch}
              disabled={scoring || validation.valid_rows === 0}
            >
              {scoring ? "Scoring valid rows…" : `Score ${validation.valid_rows} valid rows`}
            </button>
          </div>
        </Card>
      )}

      {result && (
        <Card
          title="Batch results"
          note="Batch predictions are recorded in assessment history. Per-patient explanations are not calculated for batch runs."
          action={
            <button type="button" className="btn btn-ghost btn-sm" onClick={downloadResults}>
              Download results CSV
            </button>
          }
        >
          <div className="batch-summary">
            <div><span>Rows processed</span><strong>{result.total_rows}</strong></div>
            <div><span>Predictions saved</span><strong>{result.predicted_rows}</strong></div>
            <div><span>Rows skipped</span><strong>{result.invalid_rows}</strong></div>
          </div>
          <div className="table-wrap batch-table-wrap">
            <table>
              <thead>
                <tr>
                  <th>CSV row</th><th>Patient ref</th><th>Result</th>
                  <th className="num">Probability</th><th>Risk band</th><th>Details</th>
                </tr>
              </thead>
              <tbody>
                {result.rows.map((row) => (
                  <tr key={row.row_number} className="batch-row">
                    <td>{row.row_number}</td>
                    <td className="mono">{row.patient_code || "—"}</td>
                    <td>{row.predicted_diagnosis || "Not scored"}</td>
                    <td className="num">{row.probability === undefined ? "—" : pct(row.probability)}</td>
                    <td>
                      {row.risk_band
                        ? <Chip tone={bandMeta(row.risk_band).tone}>{bandMeta(row.risk_band).label}</Chip>
                        : "—"}
                    </td>
                    <td>{row.error || `Assessment #${row.assessment_id}`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {!file && !validation && !result && !error && !catalog.loading && (
        <Card><Empty title="Ready for a CSV">Download the template, fill in one row per record, and select the file to validate it.</Empty></Card>
      )}
    </div>
  );
}
