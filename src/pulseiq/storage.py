"""SQLite persistence for prediction audit records. Swap for PostgreSQL by changing the connection layer."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS predictions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at      TEXT    NOT NULL,
    patient_code    TEXT,
    features_json   TEXT    NOT NULL,
    probability     REAL    NOT NULL,
    predicted_label INTEGER NOT NULL,
    risk_band       TEXT    NOT NULL,
    threshold       REAL    NOT NULL,
    model_version   TEXT    NOT NULL,
    explanation_json TEXT   NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_predictions_created ON predictions(created_at);
CREATE INDEX IF NOT EXISTS idx_predictions_band ON predictions(risk_band);
"""


class Storage:
    def __init__(self, db_path: Path | str):
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def init(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def save_prediction(self, *, patient_code: str | None, features: dict, result: dict) -> int:
        created = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                """INSERT INTO predictions (created_at, patient_code, features_json, probability,
                       predicted_label, risk_band, threshold, model_version, explanation_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (created, patient_code, json.dumps(features), result["probability"],
                 result["predicted_label"], result["risk_band"], result["threshold"],
                 result["model_version"], json.dumps(result.get("explanation", {}))),
            )
            return int(cur.lastrowid)

    @staticmethod
    def _row_to_dict(row: sqlite3.Row, include_detail: bool = False) -> dict:
        out = {
            "id": row["id"],
            "created_at": row["created_at"],
            "patient_code": row["patient_code"],
            "probability": row["probability"],
            "predicted_label": row["predicted_label"],
            "predicted_diagnosis": "malignant" if row["predicted_label"] else "benign",
            "risk_band": row["risk_band"],
            "threshold": row["threshold"],
            "model_version": row["model_version"],
        }
        if include_detail:
            out["features"] = json.loads(row["features_json"])
            out["explanation"] = json.loads(row["explanation_json"])
        return out

    def list_predictions(
        self,
        limit: int = 50,
        offset: int = 0,
        risk_band: str | None = None,
        patient_code: str | None = None,
    ) -> dict:
        conditions, params = [], []
        if risk_band:
            conditions.append("risk_band = ?")
            params.append(risk_band)
        if patient_code:
            conditions.append("instr(lower(COALESCE(patient_code, '')), lower(?)) > 0")
            params.append(patient_code)
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM predictions {where}", params).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM predictions {where} ORDER BY id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset]).fetchall()
        return {"total": total, "items": [self._row_to_dict(r) for r in rows]}

    def get_prediction(self, prediction_id: int) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM predictions WHERE id = ?", (prediction_id,)).fetchone()
        return self._row_to_dict(row, include_detail=True) if row else None

    def analytics_summary(self, days: int = 14) -> dict:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
        with self._connect() as conn:
            totals = conn.execute(
                """SELECT COUNT(*) AS n, COALESCE(AVG(probability), 0) AS mean_prob,
                          COALESCE(SUM(predicted_label), 0) AS n_positive FROM predictions""").fetchone()
            bands = conn.execute(
                "SELECT risk_band, COUNT(*) AS n FROM predictions GROUP BY risk_band").fetchall()
            daily = conn.execute(
                """SELECT substr(created_at, 1, 10) AS day, COUNT(*) AS n,
                          SUM(predicted_label) AS positives
                   FROM predictions WHERE substr(created_at, 1, 10) >= ?
                   GROUP BY day ORDER BY day""", (since,)).fetchall()
        n = totals["n"]
        band_counts = {b: 0 for b in ("low", "moderate", "high")}
        band_counts.update({r["risk_band"]: r["n"] for r in bands})
        return {
            "total_predictions": n,
            "mean_probability": round(float(totals["mean_prob"]), 4),
            "positive_rate": round(totals["n_positive"] / n, 4) if n else 0.0,
            "risk_band_counts": band_counts,
            "daily": [{"day": r["day"], "count": r["n"], "positives": r["positives"]} for r in daily],
        }
