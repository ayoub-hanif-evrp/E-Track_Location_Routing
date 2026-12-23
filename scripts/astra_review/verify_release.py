#!/usr/bin/env python3
"""Check frozen evidence, required tables and figure exports."""
from __future__ import annotations

import json
import subprocess
import zipfile
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ROOT = ensure_paths()

from astra_review.paths import ART, RELEASE  # noqa: E402

REQUIRED_FIGURES = [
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
    report = {"ok": True, "checks": []}
    diff = subprocess.check_output(
        ["git", "diff", "--name-only", "HEAD", "--", "paper", "results/final_evidence"],
        cwd=ROOT,
        text=True,
    )
    report["checks"].append({"name": "frozen_unmodified", "ok": diff.strip() == "", "detail": diff.strip()})
    fig_dir = ART / "phase4" / "figures"
    for stem in REQUIRED_FIGURES:
        png = fig_dir / f"{stem}.png"
        ok = png.is_file() and png.stat().st_size > 1000
        report["checks"].append({"name": f"figure:{stem}", "ok": ok, "path": str(png)})
        if not ok:
            report["ok"] = False
    required_tables = [
        ART / "phase2" / "panel_results.csv",
        ART / "phase3" / "reserve" / "reserve_flexibility.csv",
        ART / "phase3" / "terrain" / "terrain_speed_panel.csv",
        ART / "phase3" / "ablation" / "ablation_pairs.csv",
        RELEASE / "index.html",
        RELEASE / "key_results.csv",
        ART / "astra_review_release.zip",
    ]
    for path in required_tables:
        ok = path.is_file()
        report["checks"].append({"name": f"exists:{path.name}", "ok": ok, "path": str(path)})
        if not ok:
            report["ok"] = False
    zip_path = ART / "astra_review_release.zip"
    if zip_path.is_file():
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
            html_ok = any(n.endswith("release/index.html") or n.endswith("index.html") for n in names)
            report["checks"].append({"name": "zip_index", "ok": html_ok, "n_members": len(names)})
            if not html_ok:
                report["ok"] = False
    if diff.strip():
        report["ok"] = False
    terrain = ART / "phase3" / "terrain" / "terrain_speed_summary.json"
    if terrain.is_file():
        summary = json.loads(terrain.read_text(encoding="utf-8"))
        complete = all(v.get("N") == 136 for v in (summary.get("by_slice") or {}).values())
        report["checks"].append({"name": "terrain_panel_complete", "ok": complete, "by_slice": summary.get("by_slice")})
        if not complete:
            report["ok"] = False
    out = ART / "verify_release.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
