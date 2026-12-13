function csvCell(value) {
  let text = String(value ?? "");
  if (/^[\t\r ]*[=+\-@]/.test(text)) text = `'${text}`;
  return `"${text.replace(/"/g, '""')}"`;
}

function serializeRows(rows) {
  return `\uFEFF${rows.map((row) => row.map(csvCell).join(",")).join("\r\n")}\r\n`;
}

export function createBatchTemplateCsv(featureNames) {
  return serializeRows([["patient_code", ...featureNames]]);
}

export function createBatchResultsCsv(result, featureNames) {
  const headers = [
    "source_row", "patient_code", ...featureNames, "status", "predicted_diagnosis",
    "probability", "risk_band", "assessment_id", "error",
  ];
  const rows = result.rows.map((row) => [
    row.row_number,
    row.patient_code,
    ...featureNames.map((feature) => row.input?.[feature]),
    row.status,
    row.predicted_diagnosis,
    row.probability,
    row.risk_band,
    row.assessment_id,
    row.error,
  ]);
  return serializeRows([headers, ...rows]);
}
