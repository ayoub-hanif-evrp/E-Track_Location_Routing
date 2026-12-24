#!/usr/bin/env python3
"""A06 complete-trip cooling energy and paired on-minus-off changes."""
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

OD_LABEL = {
    "casa_agadir": "Casablanca → Agadir",
    "agadir_casa": "Agadir → Casablanca",
    "casa_marrakech": "Casablanca → Marrakech",
    "marrakech_agadir": "Marrakech → Agadir",
    "casa_tangier": "Casablanca → Tangier",
    "rabat_tangier": "Rabat → Tangier",
}
INFRA_LABEL = {
    "I0": "no additions",
    "I1": "+ Benguerir toward Agadir",
    "I2": "+ Larache toward Tangier",
    "I3": "+ Benguerir toward Casablanca",
}
VEH_LABEL = {"eactros_600": "eActros", "volvo_475": "Volvo"}


def _true(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["true", "1"])


def enrich_pairs(cells: pd.DataFrame, pairs: pd.DataFrame) -> pd.DataFrame:
    cohort = cells[cells.family == "cohort"].copy()
    out = pairs.copy()
    elapsed = []
    drive = []
    for r in out.itertuples():
        off = cohort[
            (cohort.vehicle_key == r.vehicle_key)
            & (cohort.od_id == r.od_id)
            & (cohort.soc_frac.astype(float) == float(r.soc_frac))
            & (cohort.infra_tag == r.infra_tag)
            & (cohort.weather_id == r.weather_id)
            & (cohort.cooling_mode == "off")
        ]
        on = cohort[
            (cohort.vehicle_key == r.vehicle_key)
            & (cohort.od_id == r.od_id)
            & (cohort.soc_frac.astype(float) == float(r.soc_frac))
            & (cohort.infra_tag == r.infra_tag)
            & (cohort.weather_id == r.weather_id)
            & (cohort.cooling_mode == "transmission")
        ]
        if r.category == "both" and len(off) == 1 and len(on) == 1:
            elapsed.append(float(on.iloc[0].elapsed_min) - float(off.iloc[0].elapsed_min))
            drive.append(float(on.iloc[0].drive_min_phys) - float(off.iloc[0].drive_min_phys))
        else:
            elapsed.append(np.nan)
            drive.append(np.nan)
    out["delta_elapsed_min"] = elapsed
    out["delta_drive_min"] = drive
    return out


def main() -> int:
    apply_style()
    cells = pd.read_csv(family_table("thermal", "thermal_cells.csv"))
    pairs = enrich_pairs(cells, pd.read_csv(family_table("thermal", "thermal_pairs.csv")))
    current_thermal = (RUN / "phase3" / "thermal" / "thermal_cells.csv").is_file()
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)

    on = cells[
        (cells.family == "cohort")
        & (cells.disposition == "F")
        & _true(cells.refrigeration_on)
        & cells.trace_complete.astype(str).str.lower().isin(["true", "1"])
        & cells.E_refrig_total_kwh.notna()
    ].copy()
    on["phys_key"] = (
        on.vehicle_key.astype(str)
        + "|"
        + on.od_id.astype(str)
        + "|"
        + on.soc_frac.astype(float).map(lambda x: f"{x:.1f}")
        + "|"
        + on.weather_id.astype(str)
        + "|"
        + on.cooling_mode.astype(str)
    )
    unique_on = on.drop_duplicates("phys_key")
    if unique_on.E_refrig_total_kwh.isna().any():
        raise SystemExit("complete cooling trip missing TRU total")

    fig = plt.figure(figsize=mm_figsize(180, 110), layout="constrained")
    gs = fig.add_gridspec(2, 2, height_ratios=[0.12, 1.0], width_ratios=[0.78, 1.32])
    ax = fig.add_subplot(gs[1, 0])
    ax2 = fig.add_subplot(gs[1, 1])
    key_ax = fig.add_subplot(gs[0, :])
    key_ax.axis("off")

    match_keys = ["vehicle_key", "od_id", "soc_frac", "infra_tag", "cooling_mode"]
    cool = unique_on[unique_on.weather_id == "cool"][match_keys + ["E_refrig_total_kwh", "elapsed_min"]].rename(
        columns={"E_refrig_total_kwh": "cool_kwh", "elapsed_min": "cool_elapsed"}
    )
    hot = unique_on[unique_on.weather_id == "hot"][match_keys + ["E_refrig_total_kwh", "elapsed_min"]].rename(
        columns={"E_refrig_total_kwh": "hot_kwh", "elapsed_min": "hot_elapsed"}
    )
    matched = cool.merge(hot, on=match_keys, how="inner")
    matched = matched[matched.cooling_mode == "transmission"].copy()
    matched["delta_kwh"] = matched.hot_kwh.astype(float) - matched.cool_kwh.astype(float)
    plotted = matched.to_dict("records")
    rng = np.random.default_rng(0)
    for i, veh in enumerate(["eactros_600", "volvo_475"]):
        sub = matched[matched.vehicle_key == veh]
        if sub.empty:
            continue
        jitter = rng.uniform(-0.12, 0.12, size=len(sub))
        color = BLUE if veh == "eactros_600" else VERM
        marker = "o" if veh == "eactros_600" else "s"
        ax.plot(i + jitter, sub.delta_kwh.astype(float), marker=marker, color=color, ms=5.5, linestyle="none")
        vals = sub.delta_kwh.astype(float).to_numpy()
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        ax.plot([i - 0.22, i + 0.22], [med, med], color=INK, lw=1.4)
        ax.plot([i, i], [q1, q3], color=INK, lw=1.0)
    ax.axhline(0, color=INK, lw=0.8)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["eActros", "Volvo"])
    ax.set_ylabel(
        "Hot minus cool cooling energy (kWh)"
        if current_thermal
        else "Hot minus cool cooling energy (kWh)\nprevious geometry"
    )
    if len(matched):
        lo = float(matched.delta_kwh.min())
        hi = float(matched.delta_kwh.max())
        pad = max(0.2, 0.08 * max(abs(lo), abs(hi), 1.0))
        ax.set_ylim(min(0.0, lo) - pad, max(0.0, hi) + pad)
    else:
        ax.set_ylim(-0.2, 0.2)
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, markeredgecolor=BLUE, label="eActros", ms=6),
        plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=VERM, markeredgecolor=VERM, label="Volvo", ms=6),
        plt.Line2D([0], [0], color=INK, lw=1.4, label="Median and IQR"),
    ]
    ax.text(-0.18, 1.03, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)

    both_all = pairs[pairs.category == "both"].copy()
    both_all["mission_key"] = (
        both_all.vehicle_key.astype(str)
        + "|"
        + both_all.od_id.astype(str)
        + "|"
        + both_all.soc_frac.astype(float).map(lambda x: f"{x:.1f}")
        + "|"
        + both_all.weather_id.astype(str)
    )
    both = (
        both_all.sort_values(["vehicle_key", "od_id", "soc_frac", "weather_id", "infra_tag"])
        .drop_duplicates("mission_key")
        .reset_index(drop=True)
    )
    if len(both_all) != len(both):
        merged = both_all.merge(
            both[["mission_key", "delta_charge_min", "delta_elapsed_min"]],
            on="mission_key",
            suffixes=("", "_keep"),
        )
        mismatch = merged[
            (merged.delta_charge_min.astype(float) != merged.delta_charge_min_keep.astype(float))
            | (merged.delta_elapsed_min.astype(float) != merged.delta_elapsed_min_keep.astype(float))
        ]
        if len(mismatch):
            both = both_all.sort_values(["vehicle_key", "od_id", "soc_frac", "infra_tag", "weather_id"]).reset_index(drop=True)
    y = np.arange(len(both))
    ax2.scatter(both.delta_charge_min.astype(float), y - 0.14, color=BLUE, marker="o", s=28, label="Charging", zorder=3)
    ax2.scatter(both.delta_elapsed_min.astype(float), y + 0.14, color=VERM, marker="D", s=24, label="Elapsed", zorder=3)
    ax2.axvline(0, color=INK, lw=0.8)
    ax2.set_yticks(y)
    ax2.set_yticklabels(
        [
            (
                f"{VEH_LABEL[r.vehicle_key]} {OD_LABEL[r.od_id]} "
                f"{int(float(r.soc_frac) * 100)}% {r.weather_id}"
            )
            for r in both.itertuples()
        ],
        fontsize=7.5,
    )
    ax2.yaxis.tick_right()
    ax2.set_xlabel("On minus off (minutes)")
    deltas = pd.concat(
        [both.delta_charge_min.astype(float), both.delta_elapsed_min.astype(float)],
        ignore_index=True,
    )
    span = max(1.0, float(deltas.abs().max()) if len(deltas) else 1.0)
    ax2.set_xlim(-span - 0.4, span + 0.4)
    ax2.invert_yaxis()
    ax2.text(-0.06, 1.03, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    key_handles = handles + [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, markeredgecolor=BLUE, label="Charging change", ms=6),
        plt.Line2D([0], [0], marker="D", color="none", markerfacecolor=VERM, markeredgecolor=VERM, label="Elapsed change", ms=6),
    ]
    key_ax.legend(handles=key_handles, frameon=False, loc="center", ncol=5, fontsize=8)

    stem = out / "A06_refrigeration"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(plotted).to_csv(data / "A06_cooling_kwh.csv", index=False)
    pairs.to_csv(data / "A06_pairs.csv", index=False)
    cats = pairs.category.value_counts().to_dict()
    n_elapsed_zero_charge = int(((both.delta_charge_min.astype(float) != 0) & (both.delta_elapsed_min.astype(float) == 0)).sum())
    sidecar = {
        "figure": "A06_refrigeration",
        "question": "Do modeled cooling loads change feasibility, stationary time, or both?",
        "answer": (
            f"Paired categories: {cats}. "
            f"{n_elapsed_zero_charge} comparable trips add charging minutes while elapsed time stays unchanged."
        ),
        "denominator": (
            f"{len(pairs)} matched off/on pairs; {int((pairs.category == 'both').sum())} comparable both-served pairs; "
            f"{len(matched)} matched cool/hot transmission pairs with complete traces. "
            f"Panel b plots {len(both)} unique mission-weather on/off pairs after identical I1/I3 rows were collapsed. "
            "The full cooling-off panel is a separate table and is not mixed into these matched weather pairs."
        ),
        "categories": cats,
        "missing_rule": "Infeasible trips have no cooling-energy point. Cooling totals require trace_complete and drive plus stationary components.",
        "limitation": (
            "Thermal tables use corrected geometry. Matched weather pairs stay separate from the full cooling-off panel."
            if current_thermal
            else "Thermal tables are from the previous-geometry campaign and are not yet recomputed under astra_atan2_horizontal. Matched weather pairs stay separate from the full cooling-off panel."
        ),
        "export": meta,
        "rebuild": "python scripts/astra_review/build_a06.py",
        "alt_text": "Matched hot-minus-cool cooling energy and paired charging and elapsed-time changes.",
    }
    write_sidecar(stem, sidecar)
    feas = pairs[
        ["vehicle_key", "od_id", "soc_frac", "infra_tag", "weather_id", "category", "off_disposition", "on_disposition"]
    ]
    feas.to_csv(data / "A06_feasibility_transitions.csv", index=False)
    print(json.dumps({"answer": sidecar["answer"], "n_unique_on": len(unique_on), "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
