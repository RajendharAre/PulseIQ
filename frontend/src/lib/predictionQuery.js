export function buildPredictionQuery({ limit, offset, riskBand, patientCode }) {
  const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
  if (riskBand) params.set("risk_band", riskBand);

  const search = patientCode?.trim();
  if (search) params.set("patient_code", search);

  return params.toString();
}
