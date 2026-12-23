#!/usr/bin/env python3
"""A04 minimum-margin ECDF and fixed-stop reserve pairs."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART

OD = {
    "casa_agadir": "Casablanca → Agadir",
    "casa_marrakech": "Casablanca → Marrakech",
    "casa_tangier": "Casablanca → Tangier",
    "rabat_tangier": "Rabat → Tangier",
    "agadir_casa": "Agadir → Casablanca",
}
VEH = {"eactros_600": "eActros", "volvo_475": "Volvo"}


def main() -> int:
    apply_style()
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(ART / "phase2" / "panel_results.csv")
    served = panel[panel.disposition == "F"].copy()
    served["margin_pp"] = (served.min_soc.astype(float) - 0.10) * 100.0
    margins = np.sort(served.margin_pp.to_numpy())
    y = np.arange(1, len(margins) + 1) / len(margins)
    reserve = pd.read_csv(ART / "phase3" / "reserve" / "reserve_flexibility.csv")
    reserve = reserve.sort_values("original_margin_pp")

    fig = plt.figure(figsize=mm_figsize(180, 111), layout="constrained")
    gs = fig.add_gridspec(1, 2, width_ratios=[0.92, 1.08])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax.step(np.concatenate([[margins[0]], margins]), np.concatenate([[0], y]), where="post", color=BLUE, lw=1.6)
    ax.axvline(2, color=GREY, ls="--", lw=0.9)
    ax.axvline(5, color=GREY, ls=":", lw=0.9)
    n2 = int((served.margin_pp < 2).sum())
    n5 = int((served.margin_pp < 5).sum())
    n_served = len(served)
    ax.text(8.0, 0.90, f"{n2}/{n_served} < 2 pp", fontsize=8, color=INK)
    ax.text(8.0, 0.82, f"{n5}/{n_served} < 5 pp", fontsize=8, color=INK)
    ax.set_xlabel("Margin above 10% reserve (pp)")
    ax.set_ylabel("Share of verified primary cases")
    ax.set_xlim(0, max(50, float(margins.max()) + 1))
    ax.set_ylim(0, 1.02)
    ax.text(0.02, 1.02, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)

    labels = []
    for i, r in enumerate(reserve.itertuples()):
        labels.append(f"{VEH[r.vehicle_key]} {OD[r.od_id]} {int(float(r.soc_frac)*100)}%")
        ax2.plot([r.original_margin_pp, r.new_margin_pp], [i, i], color="#C5CED4", lw=1.0, zorder=2)
        ax2.plot(r.original_margin_pp, i, "o", color=GREY, ms=6, zorder=3)
        color = BLUE if r.vehicle_key == "eactros_600" else VERM
        ax2.plot(r.new_margin_pp, i, "o", color=color, ms=6, zorder=3)
        wait_note = "no wait" if str(r.no_available_wait).lower() in {"true", "1"} else "wait converted"
        ax2.text(
            15.3,
            i,
            f"{wait_note}; +{float(r.added_grid_kwh):.0f} kWh; Δt = 0 s",
            va="center",
            fontsize=7.5,
            color=INK,
        )
    ax2.axvline(5, color=GREY, ls=":", lw=0.9)
    ax2.set_yticks(range(len(reserve)))
    ax2.set_yticklabels(labels, fontsize=7.5)
    ax2.set_xlabel("Margin above 10% reserve (pp)")
    ax2.set_xlim(0, 24)
    ax2.invert_yaxis()
    ax2.text(0.02, 1.02, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    stem = out / "A04_margin_without_delay"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    served[["physical_key", "margin_pp", "min_soc"]].to_csv(data / "A04_margin_ecdf.csv", index=False)
    reserve.to_csv(data / "A04_reserve_pairs.csv", index=False)
    n15 = int(reserve.reaches_15pct.astype(str).str.lower().isin(["true", "1"]).sum())
    sidecar = {
        "figure": "A04_margin_without_delay",
        "question": "How much minimum-SOC margin remains, and which transitions gain reserve at unchanged arrival?",
        "answer": (
            f"{n2}/{n_served} verified primary cases sit below 2 percentage points and {n5}/{n_served} below 5. "
            f"Fixed-stop reallocation raises reserve on all seven transitions at zero arrival delay; {n15}/7 reach 15% minimum SOC."
        ),
        "denominator": "97 verified primary itineraries; 7 historical transitions",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_a04.py",
        "alt_text": "ECDF of primary minimum-SOC margins and paired before/after margins for seven transitions.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"answer": sidecar["answer"], "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
