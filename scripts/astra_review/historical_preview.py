#!/usr/bin/env python3
"""Historical-reproduction previews with corrected representation (isolated outputs)."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.vehicle import conservative_ccs_taper_factor
from astra_review.paths import ART, FE

ROUTE = {
    "casa_agadir": "Casablanca → Agadir",
    "casa_marrakech": "Casablanca → Marrakech",
}
VEH = {"eactros_600": "eActros", "volvo_475": "Volvo"}

OUT = ART / "historical_preview"


def _save(fig: plt.Figure, stem: str) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    png = OUT / f"{stem}.png"
    fig.savefig(png, dpi=600, facecolor="white")
    plt.close(fig)
    return {"png": str(png.relative_to(ART.parents[1])).replace("\\", "/")}


def preview_taper() -> dict:
    soc = np.linspace(0.0, 1.0, 401)
    factor = np.array([conservative_ccs_taper_factor(float(s)) for s in soc])
    # Production breakpoints
    checks = {
        "0.60": conservative_ccs_taper_factor(0.60),
        "0.70": conservative_ccs_taper_factor(0.70),
        "0.80": conservative_ccs_taper_factor(0.80),
        "0.95": conservative_ccs_taper_factor(0.95),
        "0.9500001": conservative_ccs_taper_factor(0.9500001),
    }
    fig, ax = plt.subplots(figsize=(7.09, 3.6), layout="constrained")
    ax.plot(soc * 100, factor, color="#0072B2", lw=2.0, label="Shared production envelope")
    ax.axvline(60, color="#bbbbbb", ls=":", lw=0.8)
    ax.axvline(80, color="#bbbbbb", ls=":", lw=0.8)
    ax.axvline(95, color="#bbbbbb", ls=":", lw=0.8)
    ax.scatter([70], [checks["0.70"]], color="#D55E00", zorder=3, s=28)
    ax.set_xlabel("SOC (%)")
    ax.set_ylabel("Relative charge power (−)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1.12)
    ax.legend(frameon=False, loc="lower left")
    ax.set_title("Historical reproduction — production CCS taper (not the retired drawing)")
    meta = _save(fig, "H01_taper_production")
    meta["checks"] = checks
    meta["question"] = "What relative CCS acceptance does the production model use?"
    meta["answer"] = (
        f"At 70% SOC the production factor is {checks['0.70']:.2f}; "
        "the retired publication drawing showed 1.00."
    )
    (OUT / "H01_taper_production.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    pd.DataFrame({"soc": soc, "taper_factor": factor}).to_csv(OUT / "H01_taper_production.csv", index=False)
    return meta


def preview_thermal() -> dict:
    cool = pd.read_csv(
        FE
        / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14/g4_thermal/THERMAL_COOL_RT17_PAIRS.csv"
    )
    rows = []
    for r in cool.itertuples():
        neither = str(r.off_status).upper() == "INFEASIBLE" and str(r.on_status).upper() == "INFEASIBLE"
        energy = None if neither else float(r.on_E_refrig_kwh)
        rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "off_status": r.off_status,
                "on_status": r.on_status,
                "on_E_refrig_kwh": energy,
                "display": "Neither served" if neither else f"{energy:.3f} kWh",
            }
        )
    tab = pd.DataFrame(rows)
    tab.to_csv(OUT / "H02_thermal_cool_pairs.csv", index=False)
    fig, ax = plt.subplots(figsize=(7.09, 3.8), layout="constrained")
    y = np.arange(len(rows))
    xmax = max((r["on_E_refrig_kwh"] or 0.0) for r in rows)
    ax.set_xlim(0.0, max(1.05, xmax * 1.35))
    for i, r in enumerate(rows):
        if r["on_E_refrig_kwh"] is None:
            ax.plot([], [])
            ax.text(
                0.04,
                i,
                "Neither served",
                va="center",
                ha="left",
                fontsize=8.5,
                color="#172B3A",
            )
        else:
            color = "#0072B2" if "eactros" in r["vehicle_key"] else "#D55E00"
            marker = "o" if "eactros" in r["vehicle_key"] else "s"
            ax.plot(r["on_E_refrig_kwh"], i, marker, color=color, ms=8)
            ax.text(
                r["on_E_refrig_kwh"] + 0.03,
                i,
                f"{r['on_E_refrig_kwh']:.3f} kWh",
                va="center",
                fontsize=8,
                color="#172B3A",
            )
    ax.set_yticks(y)
    ax.set_yticklabels(
        [
            f"{VEH.get(r['vehicle_key'], r['vehicle_key'])} · "
            f"{ROUTE.get(r['od_id'], r['od_id'])} · {int(r['soc_frac'] * 100)}%"
            for r in rows
        ],
        fontsize=8.5,
    )
    ax.set_xlabel("Cooling-on refrigeration energy (kWh)")
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_title("Historical reproduction — no kWh point when neither treatment is served")
    meta = _save(fig, "H02_thermal_cool_pairs")
    meta["n_pairs"] = len(rows)
    meta["n_neither_served"] = int(sum(r["on_E_refrig_kwh"] is None for r in rows))
    meta["question"] = "Which historical cool pairs have a complete cooling-on energy value?"
    meta["answer"] = (
        f"{meta['n_pairs'] - meta['n_neither_served']}/{meta['n_pairs']} historical cool pairs have a cooling-on energy; "
        f"{meta['n_neither_served']} pair has no point because neither treatment was served."
    )
    (OUT / "H02_thermal_cool_pairs.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def main() -> int:
    t = preview_taper()
    h = preview_thermal()
    print(json.dumps({"taper": t["checks"], "thermal_neither": h["n_neither_served"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
