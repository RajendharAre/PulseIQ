/** Thin API client. Base URL is empty in dev (Vite proxies /api); set VITE_API_URL for production. */
import { buildPredictionQuery } from "./predictionQuery.js";

const BASE = import.meta.env.VITE_API_URL ?? "";
const API_KEY = import.meta.env.VITE_API_KEY;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, options = {}) {
  const headers = { "Content-Type": "application/json", ...(API_KEY ? { "X-API-Key": API_KEY } : {}) };
  let res;
  try {
    res = await fetch(`${BASE}/api/v1${path}`, { ...options, headers: { ...headers, ...(options.headers || {}) } });
  } catch {
    throw new ApiError("Cannot reach the PulseIQ API. Is the backend running on port 8000?", 0);
  }
  if (!res.ok) {
    let message = res.statusText || "Request failed";
    try {
      const body = await res.json();
      message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(message, res.status);
  }
  return res.json();
}

export const api = {
  health: () => request("/health"),
  features: () => request("/features"),
  model: () => request("/model"),
  importance: () => request("/model/importance"),
  sample: () => request("/samples/random"),
  predict: (features, patientCode, explain = true) =>
    request(`/predict?explain=${explain}`, {
      method: "POST",
      body: JSON.stringify({ features, patient_code: patientCode || null }),
    }),
  validateBatch: (csv) =>
    request("/predict/batch/validate", {
      method: "POST",
      body: csv,
      headers: { "Content-Type": "text/csv" },
    }),
  predictBatch: (csv) =>
    request("/predict/batch", {
      method: "POST",
      body: csv,
      headers: { "Content-Type": "text/csv" },
    }),
  predictions: (params) => request(`/predictions?${buildPredictionQuery(params)}`),
  prediction: (id) => request(`/predictions/${id}`),
  analytics: (days = 14) => request(`/analytics/summary?days=${days}`),
};
