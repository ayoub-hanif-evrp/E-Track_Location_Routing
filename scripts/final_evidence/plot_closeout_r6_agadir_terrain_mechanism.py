#!/usr/bin/env python3
"""Closeout R6 — Agadir terrain mechanism from Phase C1 segments + grade summary.

NOT a substitute for Step9 R-Figure9b Casa–Marrakech DEM-vs-flat triptych.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
C1 = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c1"
SEG = C1 / "C1_FIRST_FAILURE_SEGMENTS.csv"
GRADE = C1 / "C1_GRADE_SUMMARY.json"
FIG_R = ROOT / "results/final_evidence/figures/results"
E2 = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_e/e2"
TAB = E2 / "tables"

COLORS = {
    "stored": "#0072B2",
    "glo30_ma90": "#009E73",
    "glo30_ma30": "#D55E00",
}
LABELS = {
    "stored": "stored",
    "glo30_ma90": "MA90",
    "glo30_ma30": "MA30",
}


def _downsample(df: pd.DataFrame, max_pts: int = 600) -> pd.DataFrame:
    if len(df) <= max_pts:
        return df
    idx = np.linspace(0, len(df) - 1, max_pts).astype(int)
    return df.iloc[idx].copy()


def main() -> int:
    if not SEG.is_file() or not GRADE.is_file():
        print("REFUSE: missing C1 segment or grade summary", file=sys.stderr)
        return 2

    FIG_R.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    E2.mkdir(parents=True, exist_ok=True)

    segs = pd.read_csv(SEG, low_memory=False)
    grade = json.loads(GRADE.read_text(encoding="utf-8"))

    # Focus: southbound casa_agadir first_failure arc (mechanism case)
    od = "casa_agadir"
    role = "first_failure"
    sub = segs[(segs["od_id"] == od) & (segs["role"] == role)].copy()
    if sub.empty:
        print("REFUSE: no casa_agadir first_failure segments", file=sys.stderr)
        return 2

    terrains = [t for t in ("stored", "glo30_ma90", "glo30_ma30") if t in set(sub["terrain_profile_version"])]
    fig, axes = plt.subplots(3, 1, figsize=(10.5, 9.2), sharex=True, constrained_layout=True)
    fig.patch.set_facecolor("white")

    compact_rows = []
    for terr in terrains:
        g = sub[sub["terrain_profile_version"] == terr].sort_values("segment_index")
        g = _downsample(g, 700)
        x_km = pd.to_numeric(g["chainage_start_m"], errors="coerce") / 1000.0
        elev = pd.to_numeric(g["elevation_start_m"], errors="coerce")
        grade_pct = pd.to_numeric(g["grade_percent"], errors="coerce")
        req = pd.to_numeric(g["required_motor_power_kw"], errors="coerce")
        avail = pd.to_numeric(g["available_power_kw"], errors="coerce")
        color = COLORS.get(terr, "#666666")
        lab = LABELS.get(terr, terr)

        axes[0].plot(x_km, elev, color=color, lw=1.1, label=lab)
        axes[1].plot(x_km, grade_pct, color=color, lw=0.9, label=lab)
        axes[2].plot(x_km, req, color=color, lw=0.9, label=f"{lab} required")
        if avail.notna().any():
            axes[2].plot(x_km, avail, color=color, lw=0.7, ls="--", alpha=0.7, label=f"{lab} peak avail")

        viol = g[g["violation_type"].notna() & (g["violation_type"].astype(str).str.strip() != "")]
        if len(viol):
            vx = float(pd.to_numeric(viol.iloc[0]["chainage_start_m"], errors="coerce") / 1000.0)
            for ax in axes:
                ax.axvline(vx, color=color, lw=0.8, ls=":", alpha=0.8)
            compact_rows.append(
                {
                    "od_id": od,
                    "terrain_profile_version": terr,
                    "first_violation_chainage_km": vx,
                    "violation_type": str(viol.iloc[0]["violation_type"]),
                    "required_motor_power_kw": float(pd.to_numeric(viol.iloc[0]["required_motor_power_kw"], errors="coerce")),
                    "available_power_kw": float(pd.to_numeric(viol.iloc[0]["available_power_kw"], errors="coerce")),
                    "grade_percent": float(pd.to_numeric(viol.iloc[0]["grade_percent"], errors="coerce")),
                    "n_segments_source": int((sub["terrain_profile_version"] == terr).sum()),
                }
            )
        else:
            compact_rows.append(
                {
                    "od_id": od,
                    "terrain_profile_version": terr,
                    "first_violation_chainage_km": None,
                    "violation_type": None,
                    "required_motor_power_kw": None,
                    "available_power_kw": None,
                    "grade_percent": None,
                    "n_segments_source": int((sub["terrain_profile_version"] == terr).sum()),
                }
            )

    axes[0].set_ylabel("Elevation (m)")
    axes[0].set_title(
        "R6 — Agadir corridor first-failure arc (casa_agadir southbound)\n"
        "stored vs MA90 vs MA30 elevation / grade / motor power (Phase C1)"
    )
    axes[0].legend(frameon=False, fontsize=8, ncol=3, loc="best")
    axes[1].set_ylabel("Grade (%)")
    axes[1].axhline(0, color="#bbbbbb", lw=0.6)
    axes[2].set_ylabel("Motor power (kW)")
    axes[2].set_xlabel("Chainage (km)")
    axes[2].legend(frameon=False, fontsize=7, ncol=3, loc="best")
    for ax in axes:
        ax.grid(True, alpha=0.25)

    # Annotate grade summary max abs grade
    gs = [
        g
        for g in grade.get("grade_summaries", [])
        if g.get("od_id") == od and g.get("role") == "first_failure"
    ]
    if gs:
        txt = "; ".join(
            f"{LABELS.get(g['terrain_profile_version'], g['terrain_profile_version'])}: "
            f"max|grade|={g['max_abs_grade_pct']:.1f}%"
            for g in gs
        )
        axes[1].text(
            0.01,
            0.98,
            txt,
            transform=axes[1].transAxes,
            va="top",
            ha="left",
            fontsize=7,
            color="#333333",
        )

    power = grade.get("power_semantics") or {}
    axes[2].text(
        0.01,
        0.02,
        f"Peak motor rating={power.get('peak_motor_kw_eactros', 'n/a')} kW; "
        f"blocking constraint=peak_motor_power_exceeded under MA30/MA90 replay (stored control OK).",
        transform=axes[2].transAxes,
        va="bottom",
        ha="left",
        fontsize=7,
    )

    base = FIG_R / "R-Figure6_agadir_terrain_mechanism_closeout"
    fig.savefig(base.with_suffix(".png"), dpi=200)
    fig.savefig(base.with_suffix(".pdf"))
    plt.close(fig)

    pd.DataFrame(compact_rows).to_csv(TAB / "E2_R6_agadir_mechanism_compact.csv", index=False, lineterminator="\n")
    # provenance copy under figures source_data
    src = FIG_R / "source_data"
    src.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(compact_rows).to_csv(src / "R-Fig6_closeout_agadir_mechanism.csv", index=False, lineterminator="\n")

    print(f"WROTE {base.with_suffix('.png').relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
