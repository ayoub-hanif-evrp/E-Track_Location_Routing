#!/usr/bin/env python3
"""S06 charge versus wait under nominal and 85% charger power."""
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
import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART

OD_LABEL = {
    "casa_agadir": "Casablanca → Agadir",
    "casa_marrakech": "Casablanca → Marrakech",
    "casa_tangier": "Casablanca → Tangier",
    "rabat_tangier": "Rabat → Tangier",
    "agadir_casa": "Agadir → Casablanca",
}
VEH_LABEL = {"eactros_600": "eActros", "volvo_475": "Volvo"}


def main() -> int:
    apply_style()
    flex = pd.read_csv(ART / "phase3" / "derate" / "charge_derate_transitions.csv")
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 120), layout="constrained")
    gs = fig.add_gridspec(2, 2, height_ratios=[0.12, 1.0], width_ratios=[1.05, 1.0])
    ax = fig.add_subplot(gs[1, 0])
    ax2 = fig.add_subplot(gs[1, 1])
    key_ax = fig.add_subplot(gs[0, :])
    key_ax.axis("off")
    y = list(range(len(flex)))[::-1]
    labels = [
        f"{VEH_LABEL[r.vehicle_key]} {OD_LABEL[r.od_id]} {int(float(r.soc_frac) * 100)}%"
        for r in flex.itertuples()
    ]
    ax.barh([i + 0.18 for i in y], flex.nominal_charge_min, height=0.34, color=GREY, label="Nominal charge")
    derate_charge = flex.derate_charge_min.astype(float)
    ax.barh([i - 0.18 for i in y], derate_charge, height=0.34, color=BLUE, label="85% charge")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.set_xlabel("Charge duration (min)")
    ax.text(-0.08, 1.03, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)
    ax2.barh([i + 0.18 for i in y], flex.nominal_wait_min, height=0.34, color=VERM, label="Nominal wait")
    derate_wait = flex.derate_wait_min.astype(float)
    ax2.barh([i - 0.18 for i in y], derate_wait, height=0.34, color=INK, label="85% wait")
    for i, val in zip(y, derate_wait):
        if pd.isna(val):
            ax2.text(0.2, i - 0.18, "missing", va="center", fontsize=7.5, color=INK)
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.set_xlabel("Wait (min)")
    ax2.text(-0.08, 1.03, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    for i, r in zip(y, flex.itertuples()):
        if str(r.disposition) != "F":
            ax.text(1.0, i, str(r.disposition), va="center", fontsize=7.5, color=INK)
    fig.suptitle("Previous geometry — not current corrected-geometry physics", fontsize=9, color=INK)
    key_ax.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=GREY, label="Nominal charge"),
            plt.Rectangle((0, 0), 1, 1, color=BLUE, label="85% charge"),
            plt.Rectangle((0, 0), 1, 1, color=VERM, label="Nominal wait"),
            plt.Rectangle((0, 0), 1, 1, color=INK, label="85% wait"),
        ],
        frameon=False,
        loc="center",
        ncol=4,
        fontsize=8,
    )
    stem = out / "S06_charge_versus_wait"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    flex.to_csv(data / "S06_charge_versus_wait.csv", index=False)
    n_f = int((flex.disposition == "F").sum())
    sidecar = {
        "figure": "S06_charge_versus_wait",
        "question": "How do charge and wait change when charger power is reduced to 85%?",
        "answer": f"{n_f}/{len(flex)} transition itineraries remain served at 85% charger power.",
        "denominator": f"{len(flex)} unlock transitions",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s06.py",
        "geometry_scope": "previous_geometry_not_current_physics",
        "limitation": "The 85% charger-power table is from the previous-geometry campaign. It is excluded from corrected-physics claims and has not been recomputed under astra_atan2_horizontal.",
        "alt_text": "Nominal and 85% charge duration and wait minutes for seven transition itineraries.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"answer": sidecar["answer"], "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
