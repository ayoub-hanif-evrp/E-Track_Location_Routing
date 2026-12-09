#!/usr/bin/env python3
"""Closeout R7 — matched terrain robustness from Phase C4 matched CSVs.

NOT a substitute for Step9 HOS screen (old R7).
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
C4 = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c4"
MA = C4 / "C4_MA30_VS_MA90_MATCHED.csv"
STORED = C4 / "C4_STORED_MA30_MA90_MATCHED.csv"
SUMMARY = C4 / "C4_MATCHED_BOUNDS_SUMMARY.json"
FIG_R = ROOT / "results/final_evidence/figures/results"
E2 = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_e/e2"
TAB = E2 / "tables"


def main() -> int:
    for p in (MA, STORED, SUMMARY):
        if not p.is_file():
            print(f"REFUSE: missing {p}", file=sys.stderr)
            return 2

    FIG_R.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    ma = pd.read_csv(MA)
    st = pd.read_csv(STORED)
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))

    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.6), constrained_layout=True)
    fig.patch.set_facecolor("white")

    # Panel A: MA30 vs MA90 outcome cells
    order = ["both_served", "ma90_only", "ma30_only", "neither"]
    counts = ma["outcome_cell"].value_counts()
    vals = [int(counts.get(k, 0)) for k in order]
    colors = ["#009E73", "#0072B2", "#E69F00", "#999999"]
    bars = axes[0].bar(order, vals, color=colors, edgecolor="black", linewidth=0.4)
    for b, v in zip(bars, vals):
        axes[0].text(b.get_x() + b.get_width() / 2, v + 0.15, str(v), ha="center", fontsize=9)
    denom = summary.get("product_a_ma30_vs_ma90", {}).get("denominator_physical_keys", len(ma))
    axes[0].set_ylim(0, max(vals + [1]) + 2)
    axes[0].set_ylabel("Physical keys")
    axes[0].set_title(
        f"A — MA30 vs MA90 matched reopt\n(denominator={denom} keys; missing≠infeasible)"
    )
    axes[0].tick_params(axis="x", rotation=15)

    # Panel B: three-profile matrix (stored/MA30/MA90) intersection vs missing
    # Expect columns indicating served flags if present
    served_cols = [c for c in st.columns if "served" in c.lower()]
    if {"stored_served", "ma30_served", "ma90_served"}.issubset(st.columns):
        s_ok = st["stored_served"].astype(str).str.lower().isin({"true", "1", "yes"})
        m30 = st["ma30_served"].astype(str).str.lower().isin({"true", "1", "yes"})
        m90 = st["ma90_served"].astype(str).str.lower().isin({"true", "1", "yes"})
        intersection = int((s_ok & m30 & m90).sum())
        any_one = int((s_ok | m30 | m90).sum())
        none = int((~(s_ok | m30 | m90)).sum())
        labels = ["intersection\n(all three)", "union\n(≥1 profile)", "none served"]
        bvals = [intersection, any_one, none]
    else:
        pb = summary.get("product_b_stored_ma30_ma90") or {}
        labels = ["intersection\nverified", "fully matched\ndenominator", "stored missing"]
        bvals = [
            int(pb.get("n_robust_intersection_verified_three_profile") or 0),
            int(pb.get("n_fully_matched_three_profile") or len(st)),
            int(pb.get("n_stored_missing") or 0),
        ]
        served_cols = list(st.columns[:6])

    bars2 = axes[1].bar(labels, bvals, color=["#009E73", "#56B4E9", "#999999"], edgecolor="black", linewidth=0.4)
    for b, v in zip(bars2, bvals):
        axes[1].text(b.get_x() + b.get_width() / 2, v + 0.15, str(v), ha="center", fontsize=9)
    axes[1].set_ylim(0, max(bvals + [1]) + 2)
    axes[1].set_ylabel("Physical keys")
    axes[1].set_title(
        "B — stored / MA30 / MA90 three-profile\n"
        "(reopt robustness; fixed-itinerary replay separate)"
    )

    fig.suptitle(
        "R7 — Matched terrain robustness (Phase C4; common physical keys; no Step6 mismatched denom)",
        fontsize=11,
    )

    base = FIG_R / "R-Figure7_matched_terrain_robustness_closeout"
    fig.savefig(base.with_suffix(".png"), dpi=200)
    fig.savefig(base.with_suffix(".pdf"))
    plt.close(fig)

    # Compact provenance tables
    ma.to_csv(TAB / "E2_R7_ma30_ma90_matched.csv", index=False, lineterminator="\n")
    st.to_csv(TAB / "E2_R7_stored_ma30_ma90_matched.csv", index=False, lineterminator="\n")
    compact = pd.DataFrame(
        [
            {
                "product": "ma30_vs_ma90",
                "denominator_physical_keys": denom,
                "both_served": int(counts.get("both_served", 0)),
                "ma90_only": int(counts.get("ma90_only", 0)),
                "ma30_only": int(counts.get("ma30_only", 0)),
                "neither": int(counts.get("neither", 0)),
                "semantics": (summary.get("product_a_ma30_vs_ma90") or {}).get("semantics"),
            },
            {
                "product": "stored_ma30_ma90",
                "denominator_physical_keys": (summary.get("product_b_stored_ma30_ma90") or {}).get(
                    "n_fully_matched_three_profile"
                ),
                "both_served": (summary.get("product_b_stored_ma30_ma90") or {}).get(
                    "n_robust_intersection_verified_three_profile"
                ),
                "ma90_only": None,
                "ma30_only": None,
                "neither": None,
                "semantics": "three_profile_intersection_lower_bound",
            },
        ]
    )
    compact.to_csv(TAB / "E2_R7_matched_terrain_compact.csv", index=False, lineterminator="\n")
    src = FIG_R / "source_data"
    src.mkdir(parents=True, exist_ok=True)
    compact.to_csv(src / "R-Fig7_closeout_matched_terrain.csv", index=False, lineterminator="\n")

    print(f"WROTE {base.with_suffix('.png').relative_to(ROOT).as_posix()} served_cols={served_cols}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
