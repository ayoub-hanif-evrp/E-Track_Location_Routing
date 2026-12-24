#!/usr/bin/env python3
"""S03 signed traction/regeneration and smaller loads from U2 microsegments."""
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
from astra_review.paths import ART, RUN


def main() -> int:
    apply_style()
    micro_path = RUN / "phase3" / "micros" / "U2_micro_trace.csv"
    if not micro_path.is_file():
        micro_path = ART / "phase3" / "micros" / "U2_micro_trace.csv"
    micros = pd.read_csv(micro_path)
    micros["start_km"] = (micros.cum_distance_m.astype(float) - micros.length_m.astype(float)) / 1000.0
    micros["length_km"] = micros.length_m.astype(float) / 1000.0
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 110), layout="constrained")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.15, 0.85])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[1, 0], sharex=ax)
    ax.bar(
        micros.start_km,
        micros.E_traction_kwh.astype(float),
        width=micros.length_km,
        align="edge",
        color=BLUE,
        label="Traction",
        linewidth=0,
    )
    ax.bar(
        micros.start_km,
        -micros.E_regen_credit_kwh.astype(float),
        width=micros.length_km,
        align="edge",
        color=VERM,
        label="Regeneration credit",
        linewidth=0,
    )
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_ylabel("Drive energy (kWh)")
    ax.legend(frameon=False, loc="upper left")
    ax.text(0.01, 0.92, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)
    centers = micros.start_km + micros.length_km / 2.0
    ax2.plot(centers, micros.E_aux_kwh.astype(float), color=GREY, lw=0.7, label="Auxiliary")
    ax2.plot(centers, micros.E_refrig_kwh.astype(float), color=BLUE, lw=0.7, label="Cooling")
    ax2.set_xlabel("Distance from origin (km)")
    ax2.set_ylabel("Smaller loads (kWh)")
    ax2.legend(frameon=False, loc="upper left")
    ax2.text(0.01, 0.90, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    stem = out / "S03_u2_energy_components"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    micros.to_csv(data / "S03_u2_energy_components.csv", index=False)
    sidecar = {
        "figure": "S03_u2_energy_components",
        "question": "How large are traction, regeneration and smaller loads on the eActros Casablanca to Agadir itinerary?",
        "answer": (
            f"Microsegment traction sums to {micros.E_traction_kwh.astype(float).sum():.1f} kWh and "
            f"regeneration credit to {micros.E_regen_credit_kwh.astype(float).sum():.1f} kWh."
        ),
        "export": meta,
        "limitation": "Bars are microsegment totals on a distance axis. Stops do not advance distance, so charge energy is omitted.",
        "rebuild": "python scripts/astra_review/build_s03.py",
        "alt_text": "Signed microsegment traction and regeneration with a separate auxiliary and cooling panel.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"export": meta, "n_micro": len(micros)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
