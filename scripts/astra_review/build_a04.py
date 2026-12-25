#!/usr/bin/env python3
"""A04 minimum-margin ECDF and fixed-stop reserve pairs."""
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
from astra_review.paths import ART, reserve_flexibility_csv

OD = {
    "casa_agadir": "Casa → Agadir",
    "casa_marrakech": "Casa → Marrakech",
    "casa_tangier": "Casa → Tangier",
    "rabat_tangier": "Rabat → Tangier",
    "agadir_casa": "Agadir → Casa",
}
VEH = {"eactros_600": "eActros", "volvo_475": "Volvo"}
SHORT = {
    "wait_conversion": "wait converted",
    "extra_charge_same_rounded_duration": "extra charge, same duration",
    "extra_charge": "extra charge",
    "no_available_wait": "no available wait",
    "no_gain": "tested, no gain",
    "failed_verification": "failed verification",
}


def _wait_note(r) -> str:
    outcome = str(getattr(r, "outcome_class", "") or "")
    if outcome:
        return SHORT.get(outcome, outcome.replace("_", " "))
    if str(getattr(r, "no_available_wait", "")).lower() in {"true", "1"}:
        return "no available wait"
    if abs(float(r.new_margin_pp) - float(r.original_margin_pp)) < 1e-9:
        return "tested, no gain"
    return "wait converted"


def main() -> int:
    apply_style()
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    from astra_review.paths import primary_panel_csv

    panel = pd.read_csv(primary_panel_csv())
    served = panel[panel.disposition == "F"].copy()
    served["margin_pp"] = (served.min_soc.astype(float) - 0.10) * 100.0
    margins = np.sort(served.margin_pp.to_numpy())
    y = np.arange(1, len(margins) + 1) / len(margins)
    flex_path = reserve_flexibility_csv()
    reserve = pd.read_csv(flex_path) if flex_path is not None else pd.DataFrame()
    if not reserve.empty:
        reserve = reserve.sort_values("original_margin_pp")

    fig = plt.figure(figsize=mm_figsize(180, 111))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.12, 1.0], width_ratios=[0.78, 1.22], left=0.08, right=0.58, top=0.90, bottom=0.16, hspace=0.18, wspace=1.85)
    key_ax = fig.add_subplot(gs[0, :])
    key_ax.axis("off")
    ax = fig.add_subplot(gs[1, 0])
    ax2 = fig.add_subplot(gs[1, 1])
    ax.step(np.concatenate([[margins[0]], margins]), np.concatenate([[0], y]), where="post", color=BLUE, lw=1.6)
    ax.axvline(2, color=GREY, ls="--", lw=0.9)
    ax.axvline(5, color=GREY, ls=":", lw=0.9)
    ax.text(5.2, 0.90, "15% SOC", fontsize=7.5, color=INK)
    n2 = int((served.margin_pp < 2).sum())
    n5 = int((served.margin_pp < 5).sum())
    n_served = len(served)
    ax.set_xlabel(f"Margin above 10% reserve (pp)\n{n2}/{n_served} < 2 pp; {n5}/{n_served} < 5 pp")
    ax.set_ylabel("Share of verified primary cases")
    ax.set_xlim(0, max(50, float(margins.max()) + 1))
    ax.set_ylim(0, 1.02)
    ax.text(-0.18, 1.04, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)

    labels = []
    if reserve.empty:
        ax2.text(
            0.5,
            0.5,
            "Fixed-stop reserve pairs are blocked until the\ncorrected-geometry reallocation table is written.",
            ha="center",
            va="center",
            transform=ax2.transAxes,
            fontsize=8.5,
            color=INK,
        )
        ax2.set_xticks([])
        ax2.set_yticks([])
    else:
        xmax = max(
            15.0,
            float(reserve.original_margin_pp.astype(float).max()),
            float(reserve.new_margin_pp.astype(float).max()),
        )
        for i, r in enumerate(reserve.itertuples()):
            labels.append(f"{VEH[r.vehicle_key]} {OD[r.od_id]} {int(float(r.soc_frac)*100)}%")
            ax2.plot([r.original_margin_pp, r.new_margin_pp], [i, i], color="#C5CED4", lw=1.0, zorder=2)
            ax2.plot(r.original_margin_pp, i, "o", color=GREY, ms=6, zorder=3, markerfacecolor="none", markeredgewidth=1.2)
            color = BLUE if r.vehicle_key == "eactros_600" else VERM
            marker = "o" if r.vehicle_key == "eactros_600" else "s"
            ax2.plot(r.new_margin_pp, i, marker, color=color, ms=6, zorder=3)
            dt = float(r.physical_elapsed_diff_s)
            ax2.text(
                xmax + 1.1,
                i,
                f"{_wait_note(r)}; {dt:+.0f} s; {float(r.added_grid_kwh):+.1f} kWh",
                va="center",
                ha="left",
                fontsize=7.5,
                color=INK,
                clip_on=False,
            )
        ax2.axvline(5, color=GREY, ls=":", lw=0.9)
        ax2.set_yticks(range(len(reserve)))
        ax2.set_yticklabels(labels, fontsize=7.5)
        ax2.tick_params(axis="y", pad=8)
        ax2.set_xlabel("Margin above 10% reserve (pp)")
        ax2.set_xlim(0, xmax + 0.8)
        ax2.text(5.2, -0.38, "15% SOC", fontsize=7.5, color=INK, ha="left", va="bottom")
        ax2.set_ylim(len(reserve) - 0.5, -0.5)
        ax2.text(
            1.02,
            1.06,
            "Time and energy change",
            transform=ax2.transAxes,
            fontsize=8.5,
            color=INK,
            ha="left",
        )
    ax2.text(-0.42, 1.04, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    key_ax.legend(
        handles=[
            plt.Line2D([0], [0], marker="o", color="none", markerfacecolor="none", markeredgecolor=GREY, markeredgewidth=1.2, label="Before", ms=6),
            plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, label="After, eActros", ms=6),
            plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=VERM, label="After, Volvo", ms=6),
        ],
        frameon=False,
        loc="center",
        ncol=3,
        fontsize=8,
    )
    stem = out / "A04_margin_without_delay"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    served[["physical_key", "margin_pp", "min_soc"]].to_csv(data / "A04_margin_ecdf.csv", index=False)
    reserve.to_csv(data / "A04_reserve_pairs.csv", index=False)
    served[["physical_key", "margin_pp", "min_soc"]].to_csv(data / "A04_margin_without_delay.csv", index=False)
    if reserve.empty:
        pair_answer = "Fixed-stop reserve pairs are blocked pending corrected-geometry reallocation."
        denom = f"{n_served} verified primary itineraries; reserve pairs unverified"
    else:
        n15 = int(reserve.reaches_15pct.astype(str).str.lower().isin(["true", "1"]).sum())
        n_gain = int((reserve.new_margin_pp.astype(float) > reserve.original_margin_pp.astype(float) + 1e-12).sum())
        n_same = int((reserve.physical_elapsed_diff_s.astype(float).abs() <= 1.0).sum())
        pair_answer = (
            f"Fixed-stop reallocation raises reserve on {n_gain}/{len(reserve)} transitions; "
            f"{n_same}/{len(reserve)} keep arrival within 1 s; {n15}/{len(reserve)} reach 15% minimum SOC."
        )
        denom = f"{n_served} verified primary itineraries; {len(reserve)} verified transition rows"
    sidecar = {
        "figure": "A04_margin_without_delay",
        "question": "How much minimum-SOC margin remains, and which transitions gain reserve at unchanged arrival?",
        "answer": (
            f"{n2}/{n_served} verified primary cases sit below 2 percentage points and {n5}/{n_served} below 5. "
            + pair_answer
        ),
        "denominator": denom,
        "limitation": "Panel b is a first-stop fixed-route search. It does not prove global optimality.",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_a04.py",
        "alt_text": "ECDF of primary minimum-SOC margins and paired before/after margins for verified transitions.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"answer": sidecar["answer"], "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
