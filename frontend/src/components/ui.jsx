import React from "react";

export function Card({ title, note, action, children, className = "" }) {
  return (
    <section className={`card fade-in ${className}`}>
      {(title || action) && (
        <header className="card-header">
          <div>
            {title && <h3 className="card-title">{title}</h3>}
            {note && <p className="card-note">{note}</p>}
          </div>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Kpi({ label, value, hint }) {
  return (
    <div className="card kpi fade-in">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  );
}

export function Chip({ tone = "neutral", children }) {
  const cls = tone === "neutral" ? "chip" : `chip chip-${tone}`;
  return <span className={cls}>{children}</span>;
}

export function Skeleton({ lines = 3 }) {
  return (
    <div style={{ display: "grid", gap: 10 }} aria-busy="true" aria-label="Loading">
      {Array.from({ length: lines }).map((_, i) => (
        <div key={i} className="skeleton" style={{ width: `${90 - i * 12}%` }} />
      ))}
    </div>
  );
}

export function Alert({ tone = "info", children }) {
  return <div role={tone === "danger" ? "alert" : "status"} className={`alert alert-${tone}`}>{children}</div>;
}

export function Empty({ title, children }) {
  return (
    <div className="empty">
      <div className="empty-title">{title}</div>
      <div>{children}</div>
    </div>
  );
}
