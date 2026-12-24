#!/usr/bin/env python3
"""Record figure file presence. Visual inspection status is filled after opening proofs."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import csv
import json
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART, RUN  # noqa: E402

STEMS = [
    "A01_directional_access",
    "A02_coverage_dispatch",
    "A03_mission_matrix",
    "A04_margin_without_delay",
    "A05_terrain_speed",
    "A06_refrigeration",
    "A07_portfolio_comparison",
    "S01_charging_envelope",
    "S02_u2_u4_soc_strips",
    "S03_u2_energy_components",
    "S04_grade_diagnostics",
    "S05_payload_matrix",
    "S06_charge_versus_wait",
    "S07_ablation_gains",
    "S08_solver_limits",
]


def main() -> int:
    fig = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    rows = []
    for stem in STEMS:
        png = fig / f"{stem}.png"
        pdf = fig / f"{stem}.pdf"
        svg = fig / f"{stem}.svg"
        preview = fig / f"{stem}_preview1600.png"
        gray = fig / f"{stem}_gray_preview.png"
        sidecar = fig / f"{stem}.json"
        plot_csv = data / f"{stem}.csv"
        if not plot_csv.is_file():
            matches = list(data.glob(f"{stem[:3]}*.csv"))
            plot_csv = matches[0] if matches else plot_csv
        width = None
        if png.is_file():
            from PIL import Image

            width = Image.open(png).size[0]
        rows.append(
            {
                "asset": stem,
                "png": png.is_file(),
                "pdf": pdf.is_file(),
                "svg": svg.is_file(),
                "preview1600": preview.is_file(),
                "grayscale": gray.is_file(),
                "sidecar": sidecar.is_file(),
                "plot_csv": plot_csv.is_file(),
                "width_px": width,
                "width_ok": width in {4251, 4252} if width else False,
                "visual_status": "awaiting_inspection",
                "notes": "File presence is not visual acceptance.",
            }
        )
    inspection = RUN / "figure_inspection.json"
    inspected = {}
    if inspection.is_file():
        inspected = json.loads(inspection.read_text(encoding="utf-8"))
    for row in rows:
        rec = inspected.get(row["asset"]) or {}
        if rec.get("visual_status"):
            row["visual_status"] = rec["visual_status"]
            row["notes"] = rec.get("notes") or row["notes"]
    out = ART / "phase4" / "figure_qa.csv"
    RUN.mkdir(parents=True, exist_ok=True)
    for dest in (out, RUN / "figure_qa.csv"):
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    awaiting = sum(1 for r in rows if r["visual_status"] != "inspected")
    print(json.dumps({"n": len(rows), "awaiting": awaiting}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
