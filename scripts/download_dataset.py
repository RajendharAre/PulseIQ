"""Fetch the Wisconsin Diagnostic Breast Cancer dataset and write data/wdbc.csv.

Source order:
  1. UCI Machine Learning Repository (official archive, dataset id 17)
  2. scikit-learn's bundled copy of the same dataset (offline fallback)

Usage:  python scripts/download_dataset.py [--force]
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pulseiq import config  # noqa: E402
from pulseiq.data import export_from_sklearn  # noqa: E402

UCI_ZIP = "https://archive.ics.uci.edu/static/public/17/breast+cancer+wisconsin+diagnostic.zip"
UCI_COLUMNS = (
    ["id", "diagnosis"]
    + [f"{stat} {feat}" for stat in ["mean", "se", "worst"] for feat in
       ["radius", "texture", "perimeter", "area", "smoothness", "compactness",
        "concavity", "concave points", "symmetry", "fractal dimension"]]
)


def fetch_uci(dest: Path, timeout: int = 30) -> Path:
    with urllib.request.urlopen(UCI_ZIP, timeout=timeout) as resp:
        payload = resp.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        raw_name = next(n for n in zf.namelist() if n.lower().endswith(("wdbc.data", "wdbc.csv")))
        text = zf.read(raw_name).decode("utf-8")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", newline="") as fh:
        writer = csv.writer(fh)
        # Drop the patient id: it is an identifier, not a clinical feature (and must never be a model input).
        writer.writerow(["diagnosis"] + UCI_COLUMNS[2:])
        for row in csv.reader(io.StringIO(text)):
            if row:
                writer.writerow([row[1]] + row[2:])
    return dest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="overwrite an existing data/wdbc.csv")
    args = parser.parse_args()
    dest = config.DATA_PATH
    if dest.exists() and not args.force:
        print(f"{dest} already exists (use --force to replace it)")
        return
    try:
        fetch_uci(dest)
        print(f"Downloaded UCI WDBC -> {dest}")
    except Exception as exc:  # network blocked, DNS failure, etc.
        print(f"UCI download unavailable ({exc}); using scikit-learn bundled copy.")
        export_from_sklearn(dest)
        print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
