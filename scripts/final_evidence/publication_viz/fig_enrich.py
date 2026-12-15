"""Scientific enrichment figures F26–F32 (energy, charging, reserve, battery, physics)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

from .energy_account import account_unlock, b3_intensity_table
from .io_utils import bool_series
from .paths import (
    CLOSE,
    FC,
    FE,
    MARGINS,
    PHYS_KEY_COLS,
    R28C,
    ROOT,
    UNLOCKS,
)
from .style import COL_DOUBLE_IN, COL_SINGLE_IN, PAL, panel_label, save_figure, veh_label
from .verify import unlock_margins_pp

# Authoritative enrichment sources (no new solves)
R36 = FE / "tables/results/R-T36_charge_envelope_derate.csv"
STEP7_DERATE = FE / "experiments/referee_2026_12_03_stepwise/step7/STEP7_CHARGING_DERATE_PRESERVED.csv"
R34C = FE / "experiments/referee_2026_12_03_stepwise/step4/R-T34_reserve_sensitivity_corrected.csv"
STEP6 = FE / "experiments/referee_2026_12_03_stepwise/step6/STEP6_RESERVE_FIRST_FAILURE.csv"
STEP7_BAT = FE / "experiments/referee_2026_12_03_stepwise/step7/STEP7_BATTERY_CF_EQUAL_CONTROLS.csv"
D2 = CLOSE / "phase_d/d2/D2_EQUAL_DISPATCHABLE_SOLVES.csv"
R41 = FE / "tables/results/R-T41_vehicle_physics_sensitivity.csv"
R23B = FE / "tables/results/R-T23b_charging_identical_soc_interval.csv"
D3 = CLOSE / "phase_d/d3/D3_PAIRED_DELTAS.csv"


def fig_f26_energy_decomposition(out: Path) -> dict:
    """Signed energy waterfall for matched U2/U4 Casablanca→Agadir witnesses."""
    u2 = account_unlock("U2", usable_kwh=600.0)
    u4 = account_unlock("U4", usable_kwh=475.0)
    # Regression anchors from consolidated instruction
    assert abs(u2["net_accounted_kwh"] - 566.26) < 0.05, u2["net_accounted_kwh"]
    assert abs(u4["net_accounted_kwh"] - 569.66) < 0.05, u4["net_accounted_kwh"]
    assert abs(u2["balance_residual_kwh"]) < 1e-6
    assert abs(u4["balance_residual_kwh"]) < 1e-6

    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 4.2), gridspec_kw={"width_ratios": [1.35, 0.85]})

    # (a) signed component bars (regen negative) + net markers
    ax = axes[0]
    comps = [
        ("Traction", "traction_kwh", PAL["blue"], 1.0),
        ("Regen", "regen_credit_kwh", PAL["green"], -1.0),
        ("Aux", "aux_total_kwh", PAL["orange"], 1.0),
        ("Refrig", "refrig_total_kwh", PAL["purple"], 1.0),
    ]
    labels = ["eActros U2", "Volvo U4"]
    data = [u2, u4]
    x = np.arange(len(comps))
    w = 0.35
    for vi, (d, offset, color) in enumerate(
        zip(data, [-w / 2, w / 2], [PAL["eactros"], PAL["volvo"]])
    ):
        vals = [sign * d[key] for _, key, _, sign in comps]
        ax.bar(x + offset, vals, width=w, color=color, edgecolor="white", label=labels[vi])
    ax.axhline(0, color="#888", lw=0.7)
    for vi, d in enumerate(data):
        ax.hlines(
            d["net_accounted_kwh"],
            -0.4,
            len(comps) - 0.6,
            colors=PAL["eactros"] if vi == 0 else PAL["volvo"],
            linestyles=":",
            lw=1.0,
        )
    ax.text(
        0.98,
        0.95,
        f"Net {u2['net_accounted_kwh']:.1f} / {u4['net_accounted_kwh']:.1f} kWh\n"
        f"Charged {u2['charged_kwh']:.0f} / {u4['charged_kwh']:.0f} kWh\n"
        f"Balance residual 0.0 kWh",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=6.5,
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#ddd", alpha=0.95),
    )
    ax.set_xticks(x)
    ax.set_xticklabels([c[0] for c in comps])
    ax.set_ylabel("Energy (kWh); regen shown negative")
    ax.set_title("Matched Casa→Agadir · 80% SOC · I1 · 5.3 t · 445.6 km", fontsize=8)
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    # (b) magnified aux + refrigeration (drive vs stationary)
    ax = axes[1]
    cats = ["Aux\ndrive", "Aux\nstat.", "Refrig\ndrive", "Refrig\nstat."]
    e_vals = [u2["aux_drive_kwh"], u2["aux_stationary_kwh"], u2["refrig_drive_kwh"], u2["refrig_stationary_kwh"]]
    v_vals = [u4["aux_drive_kwh"], u4["aux_stationary_kwh"], u4["refrig_drive_kwh"], u4["refrig_stationary_kwh"]]
    xx = np.arange(len(cats))
    ax.bar(xx - 0.18, e_vals, 0.35, color=PAL["eactros"], label="eActros")
    ax.bar(xx + 0.18, v_vals, 0.35, color=PAL["volvo"], label="Volvo")
    ax.set_xticks(xx)
    ax.set_xticklabels(cats, fontsize=7)
    ax.set_ylabel("Energy (kWh)")
    ax.set_title("Small components (magnified)", fontsize=8)
    ax.legend(frameon=False, fontsize=6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    meta = save_figure(fig, out, width_mm=180)
    meta["u2_sha"] = u2["trace_sha256"]
    meta["u4_sha"] = u4["trace_sha256"]
    meta["u2_residual"] = u2["balance_residual_kwh"]
    meta["u4_residual"] = u4["balance_residual_kwh"]
    return meta


def fig_f27_corridor_intensity(out: Path) -> dict:
    """Paired-dot net kWh/km for jointly served I3 · 80% · 5.3 t missions."""
    df = b3_intensity_table(soc_frac=0.8, infra_tag="I3", payload_kg=5300.0)
    # joint ODs only
    counts = df.groupby("od_id")["vehicle_key"].nunique()
    joint = sorted(counts[counts >= 2].index.tolist())
    sub = df[df.od_id.isin(joint)].copy()
    # order by mean intensity
    order = (
        sub.groupby("od_id")["intensity_kwh_per_km"].mean().sort_values().index.tolist()
    )
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, max(3.2, 0.32 * len(order) + 1.2)))
    ymap = {od: i for i, od in enumerate(order)}
    for _, r in sub.iterrows():
        color = PAL["eactros"] if "eactros" in r.vehicle_key else PAL["volvo"]
        mk = "o" if "eactros" in r.vehicle_key else "s"
        ax.scatter(
            r["intensity_kwh_per_km"],
            ymap[r.od_id],
            c=color,
            marker=mk,
            s=42,
            zorder=3,
            edgecolors="white",
            linewidths=0.4,
        )
    # connect pairs
    for od in order:
        pair = sub[sub.od_id == od]
        if len(pair) == 2:
            xs = pair["intensity_kwh_per_km"].to_numpy()
            ax.plot(xs, [ymap[od], ymap[od]], color="#bbbbbb", lw=1.0, zorder=2)
    # Flag ODs whose executed geometries differ between vehicles (route-choice effect).
    route_diff = []
    for od in order:
        pair = sub[sub.od_id == od]
        if len(pair) == 2:
            d = pair["distance_km"].astype(float)
            if float(d.max() - d.min()) > 0.5:
                route_diff.append(od)
    labels = []
    for od in order:
        lab = od.replace("_", " → ")
        if od in route_diff:
            lab = f"{lab}*"
        labels.append(lab)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("Net accounted energy intensity (kWh/km)")
    ax.set_title(
        f"Jointly served I3 · 80% SOC · 5.3 t (n={len(joint)} ODs; executed distance)",
        fontsize=8,
    )
    note = "U2/U4 Casa→Agadir I1 matched: 1.271 / 1.278 kWh/km (separate I1 witnesses)"
    if route_diff:
        note += f"\n* Different executed routes ({', '.join(x.replace('_', '→') for x in route_diff)}) — not matched-geometry physics"
    ax.text(0.01, 0.99, note, transform=ax.transAxes, va="top", fontsize=6.5, color="#555555")
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["eactros"], markersize=7, label="eActros"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor=PAL["volvo"], markersize=7, label="Volvo"),
        ],
        frameon=False,
        fontsize=7,
        loc="lower right",
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    meta = save_figure(fig, out, width_mm=180)
    meta["n_joint_ods"] = len(joint)
    meta["n_rows"] = len(sub)
    meta["route_geometry_diff_ods"] = route_diff
    return meta


def fig_f25_payload_matrix(out: Path) -> dict:
    """Replace aggregate F25 with full R-T28c categorical tested matrix."""
    df = pd.read_csv(R28C).copy()
    status_col = "status" if "status" in df.columns else df.columns[-1]
    color = {
        "OPTIMAL": PAL["served"],
        "INFEASIBLE": PAL["infeasible"],
        "LIMIT_REACHED": PAL["limit"],
        "LIMIT": PAL["limit"],
    }
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.0))
    raw_soc = pd.to_numeric(df["soc_frac"], errors="coerce")
    soc_pct = raw_soc * 100.0
    pay = pd.to_numeric(df["payload_kg"], errors="coerce")
    df["_row"] = (
        df["vehicle_key"].map(lambda v: veh_label(str(v)))
        + " · "
        + df["od_id"].astype(str).str.replace("_", "→", regex=False)
        + " · "
        + soc_pct.map(lambda v: "—" if pd.isna(v) else f"{int(round(float(v)))}%")
    )
    df["_col"] = (
        pay.map(lambda v: "—" if pd.isna(v) else f"{int(round(float(v) / 1000))}t")
        + " · "
        + df["infra_tag"].astype(str)
    )
    rows = list(dict.fromkeys(df["_row"]))
    cols = sorted(df["_col"].unique().tolist())
    for i, lab in enumerate(rows):
        for _, r in df[df["_row"] == lab].iterrows():
            j = cols.index(str(r["_col"]))
            st = str(r[status_col]).upper()
            if "OPT" in st:
                mk, c = "o", color["OPTIMAL"]
            elif "INFEAS" in st:
                mk, c = "x", color["INFEASIBLE"]
            elif "LIMIT" in st:
                mk, c = "^", color["LIMIT"]
            else:
                mk, c = "D", "#999999"
            ax.scatter(j, i, c=c, s=52, marker=mk, zorder=3)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, fontsize=6, rotation=35, ha="right")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(rows, fontsize=5.5)
    ax.set_xlim(-0.5, max(len(cols) - 0.5, 0.5))
    ax.set_ylim(-0.5, max(len(rows) - 0.5, 0.5))
    vc = df[status_col].astype(str).str.upper().value_counts()
    ax.set_title(
        f"R-T28c tested conditions (n={len(df)}; OPT={int(vc.get('OPTIMAL',0))}, "
        f"INFEAS={int(vc.get('INFEASIBLE',0))}, LIMIT={int(vc.get('LIMIT_REACHED', vc.get('LIMIT',0)))})",
        fontsize=8,
    )
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["served"], markersize=7, label="OPTIMAL"),
            Line2D([0], [0], marker="x", color=PAL["infeasible"], markersize=7, label="INFEASIBLE"),
            Line2D([0], [0], marker="^", color="w", markerfacecolor=PAL["limit"], markersize=7, label="LIMIT"),
        ],
        loc="upper right",
        fontsize=6,
        frameon=False,
    )
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f28_charging_derate(out: Path) -> dict:
    """Charging-power derate + eActros 80% charge/wait substitution."""
    s7 = pd.read_csv(STEP7_DERATE)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.4), gridspec_kw={"width_ratios": [1.15, 1]})

    # (a) dumbbell charge duration
    ax = axes[0]
    pairs = []
    for keys, g in s7.groupby(["vehicle_key", "od_id", "soc_frac"]):
        nom = g[g["envelope_tag"].astype(str) == "nominal"]
        der = g[g["envelope_tag"].astype(str).str.contains("085")]
        if len(nom) and len(der):
            pairs.append(
                {
                    "label": f"{veh_label(keys[0])} · {int(float(keys[2])*100)}%",
                    "nom": float(nom.iloc[0]["charge_min_phys"]),
                    "der": float(der.iloc[0]["charge_min_phys"]),
                    "served": bool(bool_series(nom["operationally_served"]).iloc[0] and bool_series(der["operationally_served"]).iloc[0]),
                    "veh": keys[0],
                }
            )
    for i, r in enumerate(pairs):
        color = PAL["eactros"] if "eactros" in r["veh"] else PAL["volvo"]
        ax.plot([r["nom"], r["der"]], [i, i], color=color, lw=1.8)
        ax.plot(r["nom"], i, "o", color="#999", ms=7)
        ax.plot(r["der"], i, "o", color=color, ms=7)
        ax.text(max(r["nom"], r["der"]) + 1.0, i, f"{r['nom']:.0f}→{r['der']:.0f}", va="center", fontsize=7)
    ax.set_yticks(range(len(pairs)))
    ax.set_yticklabels([r["label"] for r in pairs], fontsize=7)
    ax.set_xlabel("Physical charge duration (min)")
    ax.set_title("Nominal → 85% charge power (all still served)", fontsize=8)
    panel_label(ax, "(a)")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # (b) eActros 80% stationary substitution
    ax = axes[1]
    hit = s7[(s7.vehicle_key == "eactros_600") & (np.isclose(s7.soc_frac, 0.8))]
    nom = hit[hit.envelope_tag == "nominal"].iloc[0]
    der = hit[hit.envelope_tag.astype(str).str.contains("085")].iloc[0]
    cats = ["Nominal", "85% power"]
    charge = [float(nom.charge_min_phys), float(der.charge_min_phys)]
    wait = [float(nom.wait_min_phys), float(der.wait_min_phys)]
    x = np.arange(2)
    ax.bar(x, charge, color="#E69F00", label="Charging", width=0.55)
    ax.bar(x, wait, bottom=charge, color="#999999", label="Waiting", width=0.55)
    for i, (c, w) in enumerate(zip(charge, wait)):
        ax.text(i, c / 2, f"{c:.0f}", ha="center", va="center", fontsize=8, color="white")
        if w > 0:
            ax.text(i, c + w / 2, f"{w:.0f}", ha="center", va="center", fontsize=8, color="white")
        ax.text(i, c + w + 1.2, f"Σ {c+w:.0f} min", ha="center", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylabel("Stationary time (min)")
    ax.set_title("eActros 80%: charge↑ offset by wait↓", fontsize=8)
    ax.legend(frameon=False, fontsize=7)
    ax.set_ylim(0, max(c + w for c, w in zip(charge, wait)) * 1.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    # Note: R-T36/STEP7 mark schedule_valid; HOS clocks already satisfied in both treatments
    ax.text(0.02, 0.02, "HOS: both treatments schedule_valid (R-T36)", transform=ax.transAxes, fontsize=5.5, color="#555")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f31_reserve_sensitivity(out: Path) -> dict:
    """Reserve 10% vs 15% boundary missions + reopt vs fixed-itinerary."""
    r34 = pd.read_csv(R34C)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.5))

    ax = axes[0]
    labs = []
    for i, (t, lab, color) in enumerate(
        [
            ("reserve_10", "10% reserve", PAL["blue"]),
            ("reserve_15", "15% reserve", PAL["orange"]),
        ]
    ):
        g = r34[r34["reserve_tag"].astype(str) == t]
        n = int(bool_series(g["operationally_served"]).sum()) if len(g) else 0
        ax.bar(i, n, color=color, width=0.55)
        ax.text(float(i), n + 0.08, f"{n}/{len(g)}", ha="center", fontsize=8)
        labs.append(lab)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(labs)
    ax.set_ylim(0, 4.8)
    ax.set_ylabel("Served selected missions")
    ax.set_title("Four boundary missions (R-T34 corrected)", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    ax = axes[1]
    s6 = pd.read_csv(STEP6)
    reopt = s6[s6["mode"].astype(str).str.contains("reopt", case=False, na=False)]
    fixed = s6[s6["mode"].astype(str).str.contains("fixed", case=False, na=False)]
    n_reopt_ok = int(bool_series(reopt["operationally_served"]).sum()) if len(reopt) else 0
    n_fix_ok = int(bool_series(fixed["replay_ok"]).sum()) if len(fixed) and "replay_ok" in fixed.columns else 0
    labels = ["Reopt\n15% reserve", "Fixed itinerary\nreplay"]
    vals_ok = [n_reopt_ok, n_fix_ok]
    vals_n = [len(reopt), len(fixed)]
    ax.bar([0, 1], vals_ok, color=[PAL["served"], "#E69F00"], width=0.55)
    for i, (ok, n) in enumerate(zip(vals_ok, vals_n)):
        ax.text(i, ok + 0.08, f"{ok}/{n}", ha="center", fontsize=8)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("Served / pass count")
    ax.set_title("Reoptimization ≠ fixed-itinerary replay (Step 6)", fontsize=8)
    ax.set_ylim(0, max(vals_n) * 0.4 + 1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f29_battery_controls(out: Path) -> dict:
    """Battery capacity: equal SOC vs equal init vs equal dispatchable (D2)."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.6), gridspec_kw={"width_ratios": [1.2, 1]})

    # (a) schematic dispatchable energy bars (nominal 10% reserve)
    ax = axes[0]
    cases = [
        ("475 kWh\n80% SOC", 380, 47.5, 332.5),
        ("600 kWh\n80% SOC", 480, 60, 420),
        ("600 kWh\nequal E0", 380, 60, 320),
    ]
    y = np.arange(len(cases))
    for i, (lab, e0, res, disp) in enumerate(cases):
        ax.barh(i, res, color="#bbbbbb", height=0.45)
        ax.barh(i, disp, left=res, color=PAL["blue"], height=0.45)
        unfilled = max(0.0, (e0 / 0.8 if "80%" in lab else 600) - e0)  # visual only for pack size
        ax.text(res + disp + 5, i, f"disp {disp:.0f}", va="center", fontsize=7)
    ax.set_yticks(y)
    ax.set_yticklabels([c[0] for c in cases], fontsize=7)
    ax.set_xlabel("Battery energy (kWh)")
    ax.set_title("Nominal 10% reserve: dispatchable ≠ pack size", fontsize=8)
    ax.legend(
        handles=[
            Line2D([0], [0], color="#bbbbbb", lw=8, label="Reserve"),
            Line2D([0], [0], color=PAL["blue"], lw=8, label="Dispatchable"),
        ],
        frameon=False,
        fontsize=6,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    # (b) D2 equal-dispatchable serves
    ax = axes[1]
    d2 = pd.read_csv(D2)
    if "operationally_served" in d2.columns:
        n_ok = int(bool_series(d2["operationally_served"]).sum())
        n = len(d2)
    else:
        n_ok, n = len(d2), len(d2)
    # show init/reserve if present
    if {"E_truck_init_kwh", "E_truck_min_kwh"}.issubset(d2.columns):
        base = d2[d2["vehicle_key"].astype(str).str.contains("volvo") | (d2.get("non_oem_pack", False) == False)]
        # plot unique control rows
        shown = d2.drop_duplicates(subset=[c for c in ["vehicle_key", "E_truck_init_kwh", "E_truck_min_kwh"] if c in d2.columns])
        labs = []
        for i, r in enumerate(shown.itertuples()):
            init = float(r.E_truck_init_kwh)
            mn = float(r.E_truck_min_kwh)
            disp = init - mn
            ax.bar(i, disp, color=PAL["served"] if bool(getattr(r, "operationally_served", True)) else PAL["infeasible"], width=0.55)
            ax.text(i, disp + 2, f"{disp:.0f}", ha="center", fontsize=7)
            tag = "CF" if bool(getattr(r, "non_oem_pack", False)) or "600" in str(getattr(r, "vehicle_key", "")) else "base"
            labs.append(f"{tag}\n{init:.0f}−{mn:.0f}")
        ax.set_xticks(range(len(labs)))
        ax.set_xticklabels(labs, fontsize=6.5)
    ax.set_ylabel("Dispatchable energy (kWh)")
    ax.set_title(f"D2 equal-dispatchable controls · served {n_ok}/{n}", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f30_physics_sensitivity(out: Path) -> dict:
    """R-T41 eActros Casa–Marrakech 80% min-SOC deltas vs baseline."""
    r41 = pd.read_csv(R41)
    # filter casa_marrakech eactros 80%
    sub = r41[
        (r41.od_id.astype(str) == "casa_marrakech")
        & (r41.vehicle_key.astype(str).str.contains("eactros"))
        & (np.isclose(r41.soc_frac.astype(float), 0.8))
    ].copy()
    # Identify baseline: no overrides
    override_cols = [c for c in sub.columns if c.endswith("_override")]
    def is_base(r):
        return all(pd.isna(r[c]) for c in override_cols)
    base = sub[sub.apply(is_base, axis=1)]
    if not len(base):
        base_soc = float(sub["min_soc"].max())
    else:
        base_soc = float(base.iloc[0]["min_soc"])
    rows = []
    for _, r in sub.iterrows():
        if is_base(r):
            continue
        label = None
        if pd.notna(r.get("crr_override")):
            label = "Rolling resistance +20%"
        elif pd.notna(r.get("eta_prop_override")):
            label = "Propulsion η −5% rel."
        elif pd.notna(r.get("cda_override")):
            label = "Drag area +10%"
        elif pd.notna(r.get("p_aux_w_override")):
            label = "Auxiliary +1 kW"
        else:
            label = str(r.get("family") or r.get("mission_id") or "perturbation")
        delta_pp = (float(r["min_soc"]) - base_soc) * 100.0
        rows.append({"label": label, "delta_pp": delta_pp, "served": bool(r.get("operationally_served", True))})
    # Deduplicate by label keeping first
    seen = {}
    for r in rows:
        seen.setdefault(r["label"], r)
    rows = list(seen.values())
    rows = sorted(rows, key=lambda r: r["delta_pp"])
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.75, 3.2))
    y = np.arange(len(rows))
    ax.axvline(0, color="#888", lw=0.8)
    ax.barh(y, [r["delta_pp"] for r in rows], color=PAL["orange"], height=0.5)
    for i, r in enumerate(rows):
        ax.text(r["delta_pp"] - 0.08, i, f"{r['delta_pp']:.2f} pp", ha="right", va="center", fontsize=7)
    ax.set_yticks(y)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=7)
    ax.set_xlabel("Δ min SOC vs baseline (percentage points)")
    ax.set_title("eActros · Casa→Marrakech · 80% SOC — unequal perturbations (all still served)", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=140)


def fig_f08_extended(out: Path) -> dict:
    """CCS taper envelope + constant vs taper continuous minutes (R-T23b)."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.3))
    ax = axes[0]
    soc = np.linspace(0, 1, 80)
    e_taper = np.where(soc < 0.8, 1.0, np.maximum(0.15, 1.0 - 2.5 * (soc - 0.8)))
    v_taper = np.where(soc < 0.8, 1.0, np.maximum(0.2, 1.0 - 2.0 * (soc - 0.8)))
    ax.plot(soc * 100, e_taper, color=PAL["eactros"], lw=2.0, label="eActros research envelope")
    ax.plot(soc * 100, v_taper, color=PAL["volvo"], lw=2.0, ls="--", label="Volvo research envelope")
    ax.axvline(80, color="#bbb", ls=":", lw=0.9)
    ax.set_xlabel("SOC (%)")
    ax.set_ylabel("Relative charge power (−)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1.15)
    ax.legend(frameon=False, fontsize=6.5)
    ax.set_title("Modeled CCS taper (not measured OEM curves)", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    ax = axes[1]
    r23 = pd.read_csv(R23B)
    y = np.arange(len(r23))
    for i, r in r23.iterrows():
        color = PAL["eactros"] if "eactros" in str(r.vehicle_key) else PAL["volvo"]
        ax.plot(
            [float(r.minutes_constant_continuous), float(r.minutes_taper_continuous)],
            [i, i],
            color=color,
            lw=1.6,
        )
        ax.plot(float(r.minutes_constant_continuous), i, "o", color="#999", ms=6)
        ax.plot(float(r.minutes_taper_continuous), i, "o", color=color, ms=6)
    ax.set_yticks(y)
    ax.set_yticklabels(
        [f"{veh_label(r.vehicle_key)} · {int(float(r.soc_frac)*100)}%" for r in r23.itertuples()],
        fontsize=7,
    )
    ax.set_xlabel("Continuous charge duration (min)")
    ax.set_title("Identical SOC-interval: constant vs taper (R-T23b)", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def render_enrichment(fig_dir: Path) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, dict] = {}
    print("Rendering F25_payload_matrix.png ...")
    out["F25_payload_matrix.png"] = fig_f25_payload_matrix(fig_dir / "F25_payload_matrix.png")
    # remove old F25 if present
    old = fig_dir / "F25_negative_outcomes.png"
    if old.exists():
        old.unlink()
    print("Rendering F08_charging_taper.png ...")
    out["F08_charging_taper.png"] = fig_f08_extended(fig_dir / "F08_charging_taper.png")
    print("Rendering F26_energy_decomposition.png ...")
    out["F26_energy_decomposition.png"] = fig_f26_energy_decomposition(fig_dir / "F26_energy_decomposition.png")
    print("Rendering F27_corridor_energy_intensity.png ...")
    out["F27_corridor_energy_intensity.png"] = fig_f27_corridor_intensity(fig_dir / "F27_corridor_energy_intensity.png")
    print("Rendering F28_charging_derate_schedule.png ...")
    out["F28_charging_derate_schedule.png"] = fig_f28_charging_derate(fig_dir / "F28_charging_derate_schedule.png")
    print("Rendering F29_battery_capacity_controls.png ...")
    out["F29_battery_capacity_controls.png"] = fig_f29_battery_controls(fig_dir / "F29_battery_capacity_controls.png")
    print("Rendering F30_physics_sensitivity.png ...")
    out["F30_physics_sensitivity.png"] = fig_f30_physics_sensitivity(fig_dir / "F30_physics_sensitivity.png")
    print("Rendering F31_reserve_sensitivity.png ...")
    out["F31_reserve_sensitivity.png"] = fig_f31_reserve_sensitivity(fig_dir / "F31_reserve_sensitivity.png")
    return out
