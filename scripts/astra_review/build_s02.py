#!/usr/bin/env python3
"""S02 elapsed-time SOC from stored microsegment traces for U2 and U4."""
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

TITLES = {
    "U2": "eActros Casablanca → Agadir 80%",
    "U4": "Volvo Casablanca → Agadir 80%",
}


def main() -> int:
    apply_style()
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    micro_dir = RUN / "phase3" / "micros"
    if not (micro_dir / "U2_micro_trace.csv").is_file():
        micro_dir = ART / "phase3" / "micros"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 120), layout="constrained")
    gs = fig.add_gridspec(2, 1)
    colors = {"DRIVE": GREY, "CHARGE": BLUE, "WAIT": VERM}
    hatches = {"DRIVE": "", "CHARGE": "///", "WAIT": "xx"}
    plot_rows = []
    mins = {}
    for i, pid in enumerate(["U2", "U4"]):
        ax = fig.add_subplot(gs[i, 0])
        micros = pd.read_csv(micro_dir / f"{pid}_micro_trace.csv")
        acts = json.loads((micro_dir / f"{pid}_action_trace.json").read_text(encoding="utf-8"))
        for a in acts:
            ax.axvspan(
                float(a["t_start_s"]) / 60.0,
                float(a["t_end_s"]) / 60.0,
                color=colors[a["action_type"]],
                alpha=0.16,
                lw=0,
                hatch=hatches[a["action_type"]],
            )
            if a["action_type"] != "DRIVE":
                ax.plot(
                    [float(a["t_start_s"]) / 60.0, float(a["t_end_s"]) / 60.0],
                    [float(a["soc_before"]), float(a["soc_after"])],
                    color=INK,
                    lw=1.2,
                )
        t: list[float] = []
        soc: list[float] = []
        prev_end = None
        for r in micros.itertuples():
            t0 = float(r.t_start_s) / 60.0
            t1 = float(r.t_end_s) / 60.0
            if prev_end is None or abs(t0 - prev_end) > 1e-6:
                if t:
                    ax.plot(t, soc, color=INK, lw=0.9)
                t = [t0]
                soc = [float(r.soc_before)]
            t.append(t1)
            soc.append(float(r.soc_after))
            prev_end = t1
            plot_rows.append(
                {
                    "pair_id": pid,
                    "arc_id": r.arc_id,
                    "micro_index": r.micro_index,
                    "t_end_min": t1,
                    "soc_after": float(r.soc_after),
                    "speed_kmh": float(r.speed_kmh),
                    "cum_distance_m": float(r.cum_distance_m),
                }
            )
        if t:
            ax.plot(t, soc, color=INK, lw=0.9)
        imin = int(micros.soc_after.astype(float).idxmin())
        tmin = float(micros.loc[imin, "t_end_s"]) / 60.0
        smin = float(micros.loc[imin, "soc_after"])
        ax.plot(tmin, smin, "o", color=VERM, ms=5.5, zorder=4)
        ax.annotate(
            f"minimum {smin:.3f}",
            (tmin, smin),
            textcoords="offset points",
            xytext=(-18, 22),
            ha="right",
            fontsize=7.5,
            color=INK,
        )
        mins[pid] = {"min_soc": smin, "t_min": tmin}
        ax.axhline(0.10, color=GREY, ls="--", lw=0.8)
        ax.set_ylabel("SOC")
        ax.set_ylim(0.05, 1.08)
        ax.set_title(TITLES[pid], loc="left", fontsize=9, color=INK, pad=6)
        ax.text(-0.08, 1.08, "a" if i == 0 else "b", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)
        if i == 0:
            handles = [
                plt.Rectangle((0, 0), 1, 1, color=GREY, alpha=0.25, label="Drive"),
                plt.Rectangle((0, 0), 1, 1, facecolor=BLUE, alpha=0.25, hatch="///", label="Charge"),
                plt.Rectangle((0, 0), 1, 1, facecolor=VERM, alpha=0.25, hatch="xx", label="Wait"),
                plt.Line2D([0], [0], marker="o", color=VERM, lw=0, label="Physical minimum"),
            ]
            ax.legend(handles=handles, frameon=False, loc="upper right", ncol=2, fontsize=7.5)
        if i == 1:
            ax.set_xlabel("Elapsed time (min)")
    stem = out / "S02_u2_u4_soc_strips"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(plot_rows).to_csv(data / "S02_u2_u4_soc_strips.csv", index=False)
    sidecar = {
        "figure": "S02_u2_u4_soc_strips",
        "question": "Where do these two unlock itineraries reach their physical SOC minima?",
        "answer": (
            f"eActros minimum {mins['U2']['min_soc']:.3f} at {mins['U2']['t_min']:.1f} min; "
            f"Volvo minimum {mins['U4']['min_soc']:.3f} at {mins['U4']['t_min']:.1f} min. "
            "Both stay above the 10% reserve."
        ),
        "denominator": "two verified unlock itineraries; drive SOC from stored microsegments",
        "limitation": "Charge and wait SOC are drawn from action endpoints. Drive SOC uses every stored microsegment.",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s02.py",
        "alt_text": "Elapsed-time microsegment SOC traces and drive, charge and wait strips for two unlock itineraries.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"mins": mins, "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
