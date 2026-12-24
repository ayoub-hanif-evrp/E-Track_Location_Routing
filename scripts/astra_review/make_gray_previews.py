#!/usr/bin/env python3
"""Write grayscale print previews for every ASTRA figure."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

from PIL import Image, ImageOps

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.paths import ART  # noqa: E402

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
    "H01_taper_production",
    "H02_thermal_cool_pairs",
]


def main() -> int:
    fig = ART / "phase4" / "figures"
    hist = ART / "historical_preview"
    rows = []
    for stem in STEMS:
        src = fig / f"{stem}.png"
        if not src.is_file():
            src = hist / f"{stem}.png"
        if not src.is_file():
            rows.append({"figure": stem, "ok": False, "reason": "missing_png"})
            continue
        im = Image.open(src).convert("RGB")
        gray = ImageOps.grayscale(im).convert("RGB")
        dest = src.parent / f"{stem}_gray_preview.png"
        gray.save(dest)
        rows.append(
            {
                "figure": stem,
                "ok": True,
                "source": str(src),
                "gray": str(dest),
                "width_px": im.size[0],
                "height_px": im.size[1],
            }
        )
    out = ART / "phase4" / "gray_preview_index.json"
    out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    print(json.dumps({"n": len(rows), "ok": sum(1 for r in rows if r["ok"])}, indent=2))
    return 0 if all(r["ok"] for r in rows) else 2


if __name__ == "__main__":
    raise SystemExit(main())
