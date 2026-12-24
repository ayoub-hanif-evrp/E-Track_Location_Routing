#!/usr/bin/env python3
"""A07 portfolio comparison after equivalence-checked enumeration."""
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
from astra_review.paths import ART, RUN, family_table


def main() -> int:
    apply_style()
    scores = pd.read_csv(family_table("portfolio", "portfolio_scores.csv"))
    summary = json.loads(family_table("portfolio", "portfolio_summary.json").read_text(encoding="utf-8"))
    triples = pd.read_csv(family_table("portfolio", "three_site_comparison.csv"))
    current_portfolio = (RUN / "phase3" / "portfolio" / "portfolio_scores.csv").is_file()
    if int(scores.unresolved_of_34.sum()) > 0:
        # Ranking is withheld if unresolved competitors remain; still plot bounds.
        pass
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 99), layout="constrained")
    gs = fig.add_gridspec(2, 2, height_ratios=[0.16, 1.0], width_ratios=[1.05, 0.95])
    ax = fig.add_subplot(gs[1, 0])
    ax2 = fig.add_subplot(gs[1, 1])
    key_ax = fig.add_subplot(gs[0, :])
    key_ax.axis("off")
    freq = scores.groupby(["n_sites", "served_of_34"]).size().reset_index(name="n")
    ax.scatter(freq.n_sites, freq.served_of_34, s=18 + 12 * freq.n, color=GREY, alpha=0.85, zorder=2)
    unresolved = scores[scores.unresolved_of_34 > 0]
    if len(unresolved):
        hi = unresolved.groupby(["n_sites", "coverage_hi"]).size().reset_index(name="n")
        ax.scatter(hi.n_sites + 0.18, hi.coverage_hi * 34, marker="^", s=28, facecolors="none", edgecolors=INK, linewidths=0.8, zorder=2, label="Unresolved upper bound")
    orig = scores[scores.is_original_I0 | scores.is_original_I1 | scores.is_original_I2 | scores.is_original_I3]
    ax.scatter(orig.n_sites, orig.served_of_34, marker="D", facecolors="none", edgecolors=VERM, s=70, linewidths=1.4, zorder=3, label="Original sequence")
    ax.set_xlabel("Installed sites")
    ax.set_ylabel("Scenarios out of 34" if current_portfolio else "Scenarios out of 34 (previous geometry)")
    ax.set_ylim(0, 34)
    ax.set_xlim(-0.4, 9.4)
    ax.text(0.02, 1.03, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)
    size_handles = [
        plt.scatter([], [], s=18 + 12 * n, color=GREY, label=str(n))
        for n in (1, 8, 20)
    ]

    counts = triples.served_of_34.value_counts().sort_index()
    ax2.bar(counts.index.astype(int), counts.values, color=BLUE, width=0.8)
    orig_s = int(summary["original_I3_served"])
    ax2.axvline(orig_s, color=VERM, lw=1.2)
    unresolved_triples = triples[triples.unresolved_of_34 > 0] if "unresolved_of_34" in triples.columns else triples.iloc[0:0]
    hi_vals = (
        sorted({int(round(float(v) * 34)) for v in unresolved_triples["coverage_hi"]})
        if len(unresolved_triples)
        else []
    )
    ax2.set_xlabel("Scenarios out of 34")
    ax2.set_ylabel("Three-site portfolios")
    ymax = max(int(counts.max()) if len(counts) else 1, 1)
    ax2.set_ylim(0, ymax + 4)
    if len(counts):
        ax2.set_xticks(sorted(int(v) for v in counts.index))
    if len(unresolved_triples):
        ax2.text(
            0.02,
            0.98,
            f"{len(unresolved_triples)} unresolved triples; upper bounds {', '.join(str(v) for v in hi_vals) or 'n/a'}",
            transform=ax2.transAxes,
            va="top",
            fontsize=7.5,
            color=INK,
        )
    ax2.text(0.02, 1.03, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    key_ax.legend(
        handles=[
            plt.Line2D([0], [0], marker="D", color="none", markerfacecolor="none", markeredgecolor=VERM, markeredgewidth=1.4, markersize=8, label="Original sequence"),
            plt.Line2D([0], [0], marker="^", color="none", markerfacecolor="none", markeredgecolor=INK, markersize=7, label="Unresolved upper bound"),
            *size_handles,
        ],
        frameon=False,
        loc="center",
        ncol=5,
        fontsize=7.5,
        title="Identical portfolios at one coordinate",
    )
    stem = out / "A07_portfolio_comparison"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    scores.to_csv(data / "A07_portfolio_scores.csv", index=False)
    sidecar = {
        "figure": "A07_portfolio_comparison",
        "question": "How stable is the original three-site choice across equal-size alternatives?",
        "answer": (
            f"The original triple serves {int(summary['original_I3_served'])}/34 and shares the best verified triple score with "
            f"{int(summary['n_best_triples']) - 1} other triples. "
            f"{int((triples.unresolved_of_34 > 0).sum()) if 'unresolved_of_34' in triples.columns else 0} triples remain unresolved."
        ),
        "summary": summary,
        "export": meta,
        "rebuild": "python scripts/astra_review/build_a07.py",
        "limitation": (
            "Portfolio scores use corrected geometry. Unresolved local settings remain U; do not treat a verified score as a unique optimum."
            if current_portfolio
            else "Portfolio scores are from the previous-geometry campaign. Unresolved local Volvo Casablanca-Agadir 50% settings remain U; do not treat a verified 27/34 as a unique optimum."
        ),
        "alt_text": "Portfolio coverage by site count and the distribution of three-site scores.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"answer": sidecar["answer"], "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
