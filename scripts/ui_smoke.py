"""Browser smoke test: every dashboard page loads with no console errors and the assessment flow works.

Prerequisites: API on :8000 (make api) and dashboard on :5173 (make web) or a production build served on :4173.
Usage:  python scripts/ui_smoke.py --base http://127.0.0.1:5173 --shots docs/screenshots
Requires: pip install playwright && python -m playwright install chromium
"""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright


async def run(base: str, shots: Path | None) -> int:
    errors: list[str] = []
    shots and shots.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1440, "height": 1000})
        page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)

        await page.goto(f"{base}/#overview")
        await page.wait_for_selector("text=Recall (test)", timeout=20000)
        shots and await page.screenshot(path=str(shots / "overview.png"), full_page=True)

        await page.goto(f"{base}/#assess")
        await page.wait_for_selector("text=Load sample record", timeout=20000)
        await page.click("text=Load sample record")
        await page.click("button[type=submit]")
        await page.wait_for_selector("text=Why this estimate?", timeout=20000)
        shots and await page.screenshot(path=str(shots / "assess.png"), full_page=True)

        await page.goto(f"{base}/#patients")
        await page.wait_for_selector("table", timeout=20000)
        await page.click("tbody tr >> nth=0")
        await page.wait_for_selector("role=dialog", timeout=20000)
        await page.keyboard.press("Escape")

        await page.goto(f"{base}/#explain")
        await page.wait_for_selector("text=Top 15 features", timeout=20000)
        shots and await page.screenshot(path=str(shots / "explainability.png"), full_page=True)

        await browser.close()

    if errors:
        print("FAILED with console/page errors:")
        for e in errors:
            print(" -", e[:300])
        return 1
    print("UI smoke test passed: 4 pages, assessment flow, detail drawer, zero console errors.")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:5173")
    ap.add_argument("--shots", default=None, help="directory to save screenshots")
    a = ap.parse_args()
    raise SystemExit(asyncio.run(run(a.base, Path(a.shots) if a.shots else None)))
