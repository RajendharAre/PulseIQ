import React, { useCallback, useEffect, useState } from "react";
import Overview from "./pages/Overview.jsx";
import Assess from "./pages/Assess.jsx";
import BatchPredict from "./pages/BatchPredict.jsx";
import Patients from "./pages/Patients.jsx";
import Explainability from "./pages/Explainability.jsx";
import { api } from "./lib/api.js";
import { Chip } from "./components/ui.jsx";

const PAGES = [
  { id: "overview", label: "Overview", icon: "◎", eyebrow: "MODEL INTELLIGENCE", title: "Model overview", sub: "Validation results, calibration, and live assessment activity." },
  { id: "assess", label: "Assess risk", icon: "✚", eyebrow: "PATIENT WORKSPACE", title: "Assess patient risk", sub: "Enter measurements to get a calibrated estimate and patient-level explanation." },
  { id: "batch", label: "Batch CSV", icon: "⇧", eyebrow: "BATCH WORKSPACE", title: "Batch predictions", sub: "Validate a measurement CSV, score valid rows, and download the results." },
  { id: "patients", label: "Predictions", icon: "☰", eyebrow: "AUDIT LOG", title: "Assessment history", sub: "Review recorded predictions, measurements, and available explanations." },
  { id: "explain", label: "Explainability", icon: "⌕", eyebrow: "MODEL INTERPRETATION", title: "Feature importance", sub: "Understand which measurements influence model predictions overall." },
];

function currentPageId() {
  const id = window.location.hash.replace("#", "");
  return PAGES.some((p) => p.id === id) ? id : "overview";
}

export default function App() {
  const [page, setPage] = useState(currentPageId);
  const [health, setHealth] = useState({ state: "checking" });

  const checkHealth = useCallback(() => {
    setHealth({ state: "checking" });
    api.health()
      .then((h) => setHealth({ state: "ok", ...h }))
      .catch((e) => setHealth({ state: "down", message: e.message }));
  }, []);

  useEffect(() => {
    const onHash = () => setPage(currentPageId());
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    checkHealth();
  }, [checkHealth]);

  const current = PAGES.find((p) => p.id === page);
  const go = (id) => { window.location.hash = id; };

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <img className="brand-mark" src="/pulseiq-logo.png" alt="" aria-hidden="true" />
          <div>
            <div className="brand-name">PulseIQ</div>
            <div className="brand-sub">Clinical ML workspace</div>
          </div>
        </div>
        <nav className="nav" aria-label="Main">
          {PAGES.map((p) => (
            <button key={p.id} onClick={() => go(p.id)} aria-current={p.id === page ? "page" : undefined}>
              <span className="nav-icon" aria-hidden="true">{p.icon}</span>{p.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          Decision support only. Not a substitute for clinical judgement or diagnosis.
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div className="page-heading">
            <div className="eyebrow">{current.eyebrow}</div>
            <h1 className="page-title">{current.title}</h1>
            <p className="page-sub">{current.sub}</p>
          </div>
          <div className="pill-row">
            {health.state === "ok" && <Chip tone="success">API connected · v{health.model_version}</Chip>}
            {health.state === "checking" && <Chip>Checking API…</Chip>}
            {health.state === "down" && <Chip tone="danger">API unavailable</Chip>}
          </div>
        </header>

        {health.state === "down" && (
          <div className="alert alert-danger connection-alert" style={{ marginBottom: 20 }}>
            <span>{health.message} Check that the backend is running on port 8000.</span>
            <button type="button" className="btn btn-ghost btn-sm" onClick={checkHealth}>Try again</button>
          </div>
        )}

        {page === "overview" && <Overview />}
        {page === "assess" && <Assess />}
        {page === "batch" && <BatchPredict />}
        {page === "patients" && <Patients />}
        {page === "explain" && <Explainability />}
      </main>
    </div>
  );
}
