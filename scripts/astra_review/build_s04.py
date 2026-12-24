#!/usr/bin/env python3
"""S04 grade diagnostics for the documented Agadir profile."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREEN, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART, ROOT, family_table

ARC = "de460fd517a844be"
DIRS = {
    "stored": (ROOT / "data/processed/multiroute/elevation", BLUE, "Stored", "-"),
    "glo30_ma30": (ROOT / "data/processed/multiroute/elevation_glo30_ma30", VERM, "MA30", "--"),
    "glo30_ma90": (ROOT / "data/processed/multiroute/elevation_glo30_ma90", GREEN, "MA90", ":"),
}


def load(folder, arc):
    return json.loads((folder / f"arc_{arc}.json").read_text(encoding="utf-8"))


def grades(blob):
    d = np.asarray(blob["distances_m"], dtype=float)
    z = np.asarray(blob["elevations_m"], dtype=float)
    dx = np.diff(d)
    dz = np.diff(z)
    g = np.divide(dz, dx, out=np.full_like(dz, np.nan), where=dx > 0)
    chain = 0.5 * (d[1:] + d[:-1]) - d[0]
    return chain, g, d - d[0], z


def main() -> int:
    apply_style()
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 140), layout="constrained")
    gs = fig.add_gridspec(3, 1, height_ratios=[1.0, 1.0, 0.9])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[1, 0], sharex=ax)
    ax3 = fig.add_subplot(gs[2, 0], sharex=ax)
    rows = []
    stats = {}
    max_abs_pct = 0.0
    # Draw coarser stored profile last so it remains visible over the 30 m traces.
    draw_order = ["glo30_ma30", "glo30_ma90", "stored"]
    loaded = {}
    for key, (folder, color, label, ls) in DIRS.items():
        blob = load(folder, ARC)
        loaded[key] = (grades(blob), color, label, ls)
    for key in draw_order:
        (chain, g, dist, z), color, label, ls = loaded[key]
        lw = 1.6 if key == "stored" else 0.8
        ax.plot(dist / 1000.0, z, color=color, lw=lw, ls=ls, label=label)
        ax2.plot(chain / 1000.0, 100.0 * g, color=color, lw=0.6 if key != "stored" else 1.0, ls=ls, alpha=0.9, label=label)
        max_abs_pct = max(max_abs_pct, float(np.nanmax(np.abs(g)) * 100))
        (chain, g, dist, z), color, label, ls = loaded[key]
        stats[key] = {
            "n": int(len(g)),
            "max_abs_grade_pct": float(np.nanmax(np.abs(g)) * 100),
            "n_abs_grade_gt_15pct": int(np.nansum(np.abs(g) > 0.15)),
        }
        for c, gg in zip(chain, g):
            rows.append({"profile": key, "chainage_m": float(c), "grade": float(gg)})
    pad = 8.0
    ax2.set_ylim(-(max_abs_pct + pad), max_abs_pct + pad)
    ax.set_ylabel("Elevation (m)")
    ax.legend(frameon=False, ncol=3, loc="upper right")
    ax.text(0.01, 0.96, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", va="top", color=INK)
    ax2.set_ylabel("Grade (%)")
    ax2.axhline(0, color=INK, lw=0.6)
    ax2.text(0.01, 0.96, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", va="top", color=INK)
    power = pd.read_csv(family_table("terrain", "agadir_wheel_power.csv"))
    speed_stats = {}
    for key, (_folder, color, label, ls) in DIRS.items():
        sub = power[power.terrain == key].sort_values("chainage_m")
        ax3.plot(sub.chainage_m.astype(float) / 1000.0, sub.speed_kmh.astype(float), color=color, lw=1.0, ls=ls, label=label)
        speed_stats[key] = {
            "min_speed_kmh": float(sub.speed_kmh.min()),
            "n_adapted": int(sub.speed_adapted.astype(str).str.lower().isin(["true", "1"]).sum()),
        }
    ax3.set_xlabel("Chainage from profile start (km)")
    ax3.set_ylabel("Achieved speed (km/h)")
    ax3.text(0.01, 0.96, "c", transform=ax3.transAxes, fontsize=11, fontweight="bold", va="top", color=INK)
    stem = out / "S04_grade_diagnostics"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(rows).to_csv(data / "S04_grade_diagnostics.csv", index=False)
    sidecar = {
        "figure": "S04_grade_diagnostics",
        "question": "How do stored, MA30 and MA90 grades and achieved speeds differ on the documented Agadir profile?",
        "answer": (
            f"MA30 reaches {stats['glo30_ma30']['max_abs_grade_pct']:.1f}% on short samples, "
            f"against {stats['stored']['max_abs_grade_pct']:.1f}% stored and {stats['glo30_ma90']['max_abs_grade_pct']:.1f}% MA90. "
            f"Stored achieved speed falls to {speed_stats['stored']['min_speed_kmh']:.1f} km/h."
        ),
        "arc_id": ARC,
        "chainage_origin": "first stored profile sample",
        "stats": stats,
        "speed_stats": speed_stats,
        "export": meta,
        "limitations": (
            "DEM-derived grades, not surveyed pavement. Decision arc 4cdd8ccfa29a6839 has no profile file. "
            "MA30 and MA90 speed traces continue after the first peak-power violation for diagnosis only."
        ),
        "rebuild": "python scripts/astra_review/build_s04.py",
        "alt_text": "Elevation, grade and achieved-speed traces for stored, MA30 and MA90 treatments of one Agadir profile.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"stats": stats, "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
