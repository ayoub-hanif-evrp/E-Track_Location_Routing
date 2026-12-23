#!/usr/bin/env python3
"""S01 actual charging envelope from the production taper."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.vehicle import conservative_ccs_taper_factor
from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART


def main() -> int:
    apply_style()
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    soc = np.linspace(0.0, 1.0, 401)
    factor = np.array([conservative_ccs_taper_factor(float(s)) for s in soc])
    marks = [0.60, 0.70, 0.80, 0.95, 0.9500001]
    rows = [{"soc": s, "factor": conservative_ccs_taper_factor(s), "kw_at_350": 350.0 * conservative_ccs_taper_factor(s)} for s in marks]
    # Retired F08 drawing stayed at 1.00 through 80% and then declined linearly to about 0.50 at 100%.
    retired = np.where(soc <= 0.80, 1.0, 1.0 - 0.50 * (soc - 0.80) / 0.20)
    fig = plt.figure(figsize=mm_figsize(180, 90), layout="constrained")
    ax = fig.add_subplot(111)
    ax.plot(soc * 100, retired, color=GREY, lw=1.2, ls="--", label="Retired drawing")
    ax.plot(soc * 100, factor, color=BLUE, lw=1.8, label="Production taper")
    ax.axvspan(60, 80, color=VERM, alpha=0.08, lw=0)
    for s, dy in ((0.60, 6), (0.70, 6), (0.80, -12), (0.95, 6)):
        f = conservative_ccs_taper_factor(s)
        ax.plot(s * 100, f, "o", color=INK, ms=4.5)
        ax.annotate(f"{f:.2f}", (s * 100, f), textcoords="offset points", xytext=(4, dy), fontsize=8, color=INK)
    ax.annotate("0.20", xy=(95.2, 0.20), xytext=(86, 0.32), fontsize=8, color=INK, arrowprops={"arrowstyle": "-", "color": INK, "lw": 0.6})
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1.12)
    ax.set_xlabel("Battery state of charge (%)")
    ax.set_ylabel("Charge-power factor")
    ax.legend(frameon=False, loc="lower left")
    stem = out / "S01_charging_envelope"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame({"soc": soc, "factor": factor, "retired_drawing": retired}).to_csv(
        data / "S01_charging_envelope.csv", index=False
    )
    sidecar = {
        "figure": "S01_charging_envelope",
        "question": "What charge-power factor does the production taper apply?",
        "answer": "The production factor is 1.00 through 60%, 0.85 at 70%, 0.70 at 80%, 0.35 at 95%, and 0.20 immediately above 95%. The retired drawing stayed at 1.00 through 80%.",
        "breakpoints": rows,
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s01.py",
        "alt_text": "Normalized CCS taper used by the solver, with labeled breakpoints.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"export": meta, "breakpoints": rows}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
