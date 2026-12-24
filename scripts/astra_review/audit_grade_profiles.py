#!/usr/bin/env python3
"""Compare stored, MA30 and MA90 elevation profiles on documented arcs."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import math
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.traction import grade_angle_rad  # noqa: E402
from astra_review.geometry import grade_angle_rad_horizontal  # noqa: E402
from astra_review.paths import ART, ROOT  # noqa: E402

WATCH = ["4cdd8ccfa29a6839", "de460fd517a844be"]
DIRS = {
    "stored": ROOT / "data/processed/multiroute/elevation",
    "glo30_ma30": ROOT / "data/processed/multiroute/elevation_glo30_ma30",
    "glo30_ma90": ROOT / "data/processed/multiroute/elevation_glo30_ma90",
}


def load_profile(folder: Path, arc_id: str) -> dict | None:
    p = folder / f"arc_{arc_id}.json"
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def profile_stats(blob: dict) -> dict:
    d = [float(x) for x in blob["distances_m"]]
    z = [float(x) for x in blob["elevations_m"]]
    grades = []
    ascent = descent = 0.0
    max_abs = 0.0
    n_short = 0
    n_nonpos = 0
    work_legacy = 0.0
    work_atan = 0.0
    mass_g = 1.0  # unit mass*g; report relative later
    for i in range(1, len(d)):
        dx = d[i] - d[i - 1]
        dz = z[i] - z[i - 1]
        if dx <= 0:
            n_nonpos += 1
            continue
        if dx < 50:
            n_short += 1
        g = dz / dx
        grades.append(g)
        max_abs = max(max_abs, abs(g))
        if dz > 0:
            ascent += dz
        else:
            descent += -dz
        theta_l = grade_angle_rad(dz, dx)
        theta_a = grade_angle_rad_horizontal(dz, dx)
        ds = math.hypot(dx, dz)
        # grade work ≈ m g sin(theta) * distance_along_path
        work_legacy += math.sin(theta_l) * dx
        work_atan += math.sin(theta_a) * ds
    grades_sorted = sorted(abs(x) for x in grades)
    def pct(p):
        if not grades_sorted:
            return None
        k = min(len(grades_sorted) - 1, int(round((p / 100) * (len(grades_sorted) - 1))))
        return grades_sorted[k]
    return {
        "n_samples": len(d),
        "length_m": d[-1] - d[0] if d else 0.0,
        "ascent_m": ascent,
        "descent_m": descent,
        "max_abs_grade": max_abs,
        "p50_abs_grade": pct(50),
        "p95_abs_grade": pct(95),
        "n_short_lt_50m": n_short,
        "n_nonpositive_spacing": n_nonpos,
        "unit_grade_work_legacy": work_legacy,
        "unit_grade_work_atan2_ds": work_atan,
        "unit_grade_work_delta": work_atan - work_legacy,
        "smooth_window": (blob.get("meta") or {}).get("smooth_window"),
        "step_m": (blob.get("meta") or {}).get("step_m"),
        "quality": ((blob.get("meta") or {}).get("quality") or {}).get("status"),
    }


def arrays_differ(a: dict, b: dict) -> bool:
    return a["elevations_m"] != b["elevations_m"] or a["distances_m"] != b["distances_m"]


def main() -> int:
    out = ART / "phase1"
    out.mkdir(parents=True, exist_ok=True)
    report = {"watch_arcs": {}, "inventory": {}}
    for name, folder in DIRS.items():
        files = list(folder.glob("arc_*.json"))
        report["inventory"][name] = {"n_profiles": len(files), "dir": str(folder.relative_to(ROOT)).replace("\\", "/")}
    for arc in WATCH:
        report["watch_arcs"][arc] = {}
        blobs = {}
        for name, folder in DIRS.items():
            blob = load_profile(folder, arc)
            blobs[name] = blob
            report["watch_arcs"][arc][name] = None if blob is None else profile_stats(blob)
        if blobs["stored"] and blobs["glo30_ma30"]:
            report["watch_arcs"][arc]["stored_vs_ma30_differ"] = arrays_differ(
                blobs["stored"], blobs["glo30_ma30"]
            )
        if blobs["glo30_ma30"] and blobs["glo30_ma90"]:
            report["watch_arcs"][arc]["ma30_vs_ma90_differ"] = arrays_differ(
                blobs["glo30_ma30"], blobs["glo30_ma90"]
            )
    # Panel-wide max grade on stored profiles
    max_grade = 0.0
    n = 0
    for p in DIRS["stored"].glob("arc_*.json"):
        blob = json.loads(p.read_text(encoding="utf-8"))
        st = profile_stats(blob)
        n += 1
        max_grade = max(max_grade, st["max_abs_grade"])
    report["stored_panel"] = {"n_profiles": n, "max_abs_grade": max_grade}
    (out / "grade_profile_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"inventory": report["inventory"], "stored_panel": report["stored_panel"], "watch": {k: {kk: vv for kk, vv in v.items() if kk.endswith("differ") or kk in DIRS} for k, v in report["watch_arcs"].items()}}, indent=2, default=str)[:4000])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
