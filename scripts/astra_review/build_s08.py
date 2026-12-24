#!/usr/bin/env python3
"""S08 primary-panel runtime, evidence level and termination."""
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

from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART, primary_panel_csv


def main() -> int:
    apply_style()
    panel = pd.read_csv(primary_panel_csv())
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 100), layout="constrained")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.05, 0.95])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])

    replay = (
        panel.loc[panel.evidence_level == "fresh_replay", "eval_s"].astype(float)
        if "eval_s" in panel.columns
        else pd.Series(dtype=float)
    )
    finite = replay.dropna()
    solves = (
        panel.loc[panel.disposition == "I", "eval_s"].astype(float)
        if "eval_s" in panel.columns
        else pd.Series(dtype=float)
    )
    solve_finite = solves.dropna()
    xmax = max(
        float(finite.max()) if len(finite) else 1.0,
        float(solve_finite.max()) if len(solve_finite) else 1.0,
        1.0,
    )
    bins = np.linspace(0, xmax, 18)
    if len(finite):
        ax.hist(finite, bins=bins, color=BLUE, alpha=0.85, label=f"Fresh replay, n={len(finite)}")
    if len(solve_finite):
        ax.hist(solve_finite, bins=bins, color=GREY, alpha=0.55, histtype="step", lw=1.4, label=f"Fresh I solve, n={len(solve_finite)}")
    n_i = int((panel.disposition == "I").sum())
    if n_i and not len(solve_finite):
        ax.plot([], [], color=GREY, label=f"Fresh I solve, n={n_i}; times not stored")
    ax.set_xlabel("Recorded evaluation time (s)")
    ax.set_ylabel("Physical keys")
    ax.legend(frameon=False, loc="upper right", fontsize=8)
    ax.text(0.02, 1.03, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)

    labels = ["I0", "I1", "I2", "I3"]
    f_counts = [int(((panel.infra_tag == tag) & (panel.disposition == "F")).sum()) for tag in labels]
    i_counts = [int(((panel.infra_tag == tag) & (panel.disposition == "I")).sum()) for tag in labels]
    u_counts = [int(((panel.infra_tag == tag) & (panel.disposition == "U")).sum()) for tag in labels]
    x = np.arange(len(labels))
    ax2.bar(x, f_counts, color=BLUE, label="F")
    ax2.bar(x, i_counts, bottom=f_counts, color=GREY, hatch="///", edgecolor=INK, label="I")
    ax2.bar(x, u_counts, bottom=np.array(f_counts) + np.array(i_counts), color=VERM, hatch="xx", edgecolor=INK, label="U")
    ax2.set_xticks(x)
    ax2.set_xticklabels(["I0", "I1", "I2", "I3"], fontsize=8.5)
    ax2.set_xlabel("Infrastructure ladder")
    ax2.set_ylabel("Physical keys out of 34")
    ax2.set_ylim(0, 40)
    ax2.legend(frameon=False, loc="upper left", fontsize=8, ncol=3)
    ax2.text(0.02, 1.03, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)

    stem = out / "S08_solver_limits"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    panel.to_csv(data / "S08_solver_limits.csv", index=False)
    sidecar = {
        "figure": "S08_solver_limits",
        "question": "How were the 136 primary keys classified, and how long did each evaluation take?",
        "answer": (
            f"F={int((panel.disposition=='F').sum())}, I={int((panel.disposition=='I').sum())}, "
            f"U={int((panel.disposition=='U').sum())}. "
            + (
                f" Median evaluation time {float(panel.eval_s.astype(float).median()):.3f} s."
                if "eval_s" in panel.columns and panel.eval_s.notna().any()
                else " Solve times for I rows were not stored on this panel."
            )
        ),
        "denominator": "136 physical keys",
        "limitation": "I rows are fresh corrected-geometry solves with raw exhaustive termination. Historical equivalent-reuse labels are obsolete.",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s08.py",
        "alt_text": "Primary-panel evaluation times and F/I/U counts by infrastructure ladder.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"answer": sidecar["answer"], "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
