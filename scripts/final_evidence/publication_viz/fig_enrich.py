"""Scientific enrichment figures F25–F31 (energy, charging, reserve, battery, physics)."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from .energy_account import (
    account_unlock,
    b3_intensity_table,
    geometry_matched_ods,
    od_label,
)
from .io_utils import bool_series
from .paths import CLOSE, FE, R28C
from .style import COL_DOUBLE_IN, PAL, panel_label, save_figure, veh_label

R36 = FE / "tables/results/R-T36_charge_envelope_derate.csv"
STEP7_DERATE = FE / "experiments/referee_2026_12_03_stepwise/step7/STEP7_CHARGING_DERATE_PRESERVED.csv"
R34C = FE / "experiments/referee_2026_12_03_stepwise/step4/R-T34_reserve_sensitivity_corrected.csv"
STEP6 = FE / "experiments/referee_2026_12_03_stepwise/step6/STEP6_RESERVE_FIRST_FAILURE.csv"
D2 = CLOSE / "phase_d/d2/D2_EQUAL_DISPATCHABLE_SOLVES.csv"
R41 = FE / "tables/results/R-T41_vehicle_physics_sensitivity.csv"
R23B = FE / "tables/results/R-T23b_charging_identical_soc_interval.csv"


def fig_f26_energy_decomposition(out: Path) -> dict:
    """Signed energy bars for matched U2/U4; details live in Markdown captions."""
    u2 = account_unlock("U2", usable_kwh=600.0)
    u4 = account_unlock("U4", usable_kwh=475.0)
    assert abs(u2["net_accounted_kwh"] - 566.26) < 0.05
    assert abs(u4["net_accounted_kwh"] - 569.66) < 0.05
    assert abs(u2["balance_residual_kwh"]) < 1e-6
    assert abs(u4["balance_residual_kwh"]) < 1e-6
    assert u2["drive_arc_sequence"] == u4["drive_arc_sequence"]

    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 4.0), gridspec_kw={"width_ratios": [1.35, 0.9]})
    ax = axes[0]
    comps = [
        ("Traction", "traction_kwh", 1.0),
        ("Regen", "regen_credit_kwh", -1.0),
        ("Aux", "aux_total_kwh", 1.0),
        ("Refrig", "refrig_total_kwh", 1.0),
    ]
    x = np.arange(len(comps))
    w = 0.35
    for offset, d, color in ((-w / 2, u2, PAL["eactros"]), (w / 2, u4, PAL["volvo"])):
        vals = [sign * float(d[key]) for _, key, sign in comps]
        ax.bar(x + offset, vals, width=w, color=color, edgecolor="white")
    ax.axhline(0, color="#888", lw=0.7)
    ax.set_xticks(x)
    ax.set_xticklabels([c[0] for c in comps])
    ax.set_ylabel("Energy (kWh); regen negative")
    ax.set_title("Casablanca → Agadir · 80% · I1 · 5.3 t", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    ax = axes[1]
    cats = ["Aux drive", "Aux stat.", "Refrig drive", "Refrig stat."]
    e_vals = [u2["aux_drive_kwh"], u2["aux_stationary_kwh"], u2["refrig_drive_kwh"], u2["refrig_stationary_kwh"]]
    v_vals = [u4["aux_drive_kwh"], u4["aux_stationary_kwh"], u4["refrig_drive_kwh"], u4["refrig_stationary_kwh"]]
    xx = np.arange(len(cats))
    ax.bar(xx - 0.18, e_vals, 0.35, color=PAL["eactros"])
    ax.bar(xx + 0.18, v_vals, 0.35, color=PAL["volvo"])
    ax.set_xticks(xx)
    ax.set_xticklabels(cats, fontsize=7)
    ax.set_ylabel("Energy (kWh)")
    ax.set_title("Small components", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.legend(
        handles=[
            Line2D([0], [0], color=PAL["eactros"], lw=6, label="eActros U2"),
            Line2D([0], [0], color=PAL["volvo"], lw=6, label="Volvo U4"),
        ],
        frameon=False,
        fontsize=7,
        loc="upper center",
        ncol=2,
        bbox_to_anchor=(0.5, 1.02),
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    meta = save_figure(fig, out, width_mm=180)
    meta.update(
        {
            "u2_sha": u2["trace_sha256"],
            "u4_sha": u4["trace_sha256"],
            "visual_decision": "ACCEPT — shared external legend; balance in Markdown",
        }
    )
    return meta


def fig_f27_corridor_intensity(out: Path) -> dict:
    """Paired-dot net kWh/km; geometry match from ordered drive-arc sequences."""
    df, exclusions = b3_intensity_table(soc_frac=0.8, infra_tag="I3", payload_kg=5300.0)
    counts = df.groupby("od_id")["vehicle_key"].nunique()
    joint = sorted(counts[counts >= 2].index.tolist())
    sub = df[df.od_id.isin(joint)].copy()
    matched, different = geometry_matched_ods(sub)
    order = sub.groupby("od_id")["intensity_kwh_per_km"].mean().sort_values().index.tolist()

    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, max(3.4, 0.34 * len(order) + 1.0)))
    ymap = {od: i for i, od in enumerate(order)}
    for _, r in sub.iterrows():
        color = PAL["eactros"] if "eactros" in r.vehicle_key else PAL["volvo"]
        mk = "o" if "eactros" in r.vehicle_key else "s"
        ax.scatter(
            r["intensity_kwh_per_km"],
            ymap[r.od_id],
            c=color,
            marker=mk if r.od_id in matched else ("D" if "eactros" in r.vehicle_key else "v"),
            s=42,
            zorder=3,
            edgecolors="white",
            linewidths=0.4,
        )
    for od in order:
        pair = sub[sub.od_id == od]
        if len(pair) == 2:
            xs = pair["intensity_kwh_per_km"].to_numpy()
            ax.plot(xs, [ymap[od], ymap[od]], color="#bbbbbb", lw=1.0, zorder=2)

    labels = []
    for od in order:
        lab = od_label(od)
        if od in different:
            lab = f"{lab}*"
        labels.append(lab)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("Net accounted energy intensity (kWh/km)")
    ax.set_title(f"I3 · 80% SOC · 5.3 t · jointly served (n={len(joint)})", fontsize=8)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["eactros"], markersize=7, label="eActros"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor=PAL["volvo"], markersize=7, label="Volvo"),
            Line2D([0], [0], marker="*", color="k", linestyle="None", markersize=7, label="* different drive-arc sequence"),
        ],
        frameon=False,
        fontsize=6.5,
        loc="lower right",
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    meta = save_figure(fig, out, width_mm=180)
    meta.update(
        {
            "n_joint_ods": len(joint),
            "n_rows": len(sub),
            "n_excluded": len(exclusions),
            "geometry_matched_ods": matched,
            "route_geometry_diff_ods": different,
            "max_abs_residual_kwh": float(sub["balance_residual_kwh"].abs().max()) if len(sub) else None,
            "visual_decision": "ACCEPT — city names; arc-sequence geometry flag",
        }
    )
    return meta


def fig_f25_payload_matrix(out: Path) -> dict:
    """Full R-T28c categorical matrix with operational certification categories."""
    df = pd.read_csv(R28C).copy()
    fig = plt.figure(figsize=(COL_DOUBLE_IN, 5.2))
    ax = fig.add_axes([0.28, 0.18, 0.52, 0.72])
    raw_soc = pd.to_numeric(df["soc_frac"], errors="coerce")
    pay = pd.to_numeric(df["payload_kg"], errors="coerce")
    df["_row"] = (
        df["vehicle_key"].map(lambda v: veh_label(str(v)))
        + " · "
        + df["od_id"].map(lambda x: od_label(str(x)).replace(" → ", "→"))
        + " · "
        + raw_soc.map(lambda v: "—" if pd.isna(v) else f"{int(round(float(v) * 100))}%")
    )
    df["_col"] = (
        pay.map(lambda v: "—" if pd.isna(v) else f"{int(round(float(v) / 1000))}t")
        + " · "
        + df["infra_tag"].astype(str)
    )
    rows = list(dict.fromkeys(df["_row"]))
    cols = sorted(df["_col"].unique().tolist())

    def category(r: pd.Series) -> str:
        if bool(r.get("operationally_served")) is True or str(r.get("operationally_served")).lower() == "true":
            return "served"
        st = str(r.get("status") or "").upper()
        if "LIMIT" in st:
            return "limit"
        if "INFEAS" in st:
            return "infeasible"
        if "OPT" in st:
            # OPTIMAL but not operationally served — unresolved / not certified served
            return "not_eval"
        return "not_eval"

    style = {
        "served": ("o", PAL["served"], "Verified served"),
        "infeasible": ("x", PAL["infeasible"], "Restricted-model infeasible"),
        "limit": ("^", PAL["limit"], "Unresolved LIMIT"),
        "not_eval": ("D", "#999999", "Not evaluated / uncertified"),
    }
    counts = {k: 0 for k in style}
    for i, lab in enumerate(rows):
        for _, r in df[df["_row"] == lab].iterrows():
            j = cols.index(str(r["_col"]))
            cat = category(r)
            counts[cat] += 1
            mk, c, _ = style[cat]
            ax.scatter(j, i, c=c, s=48, marker=mk, zorder=3)

    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, fontsize=6, rotation=35, ha="right")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(rows, fontsize=5.5)
    ax.set_xlim(-0.6, len(cols) - 0.4)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_title(f"R-T28c tested conditions (n={len(df)})", fontsize=8)
    fig.legend(
        handles=[
            Line2D([0], [0], marker=mk, color="w", markerfacecolor=c, markeredgecolor=c, markersize=7, label=lab)
            for mk, c, lab in style.values()
        ],
        loc="center left",
        bbox_to_anchor=(0.82, 0.55),
        fontsize=6.5,
        frameon=False,
    )
    meta = save_figure(fig, out, width_mm=180)
    meta["category_counts"] = counts
    meta["visual_decision"] = "ACCEPT — external legend; served≠OPTIMAL"
    return meta


def fig_f28_charging_derate(out: Path) -> dict:
    """Charging-power derate + eActros 80% charge/wait substitution."""
    s7 = pd.read_csv(STEP7_DERATE)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.3), gridspec_kw={"width_ratios": [1.15, 1]})

    ax = axes[0]
    pairs = []
    for keys, g in s7.groupby(["vehicle_key", "od_id", "soc_frac"]):
        nom = g[g["envelope_tag"].astype(str) == "nominal"]
        der = g[g["envelope_tag"].astype(str).str.contains("085")]
        if len(nom) and len(der):
            pairs.append(
                {
                    "label": f"{veh_label(keys[0])} · {int(float(keys[2]) * 100)}%",
                    "nom": float(nom.iloc[0]["charge_min_phys"]),
                    "der": float(der.iloc[0]["charge_min_phys"]),
                    "veh": keys[0],
                }
            )
    for i, r in enumerate(pairs):
        color = PAL["eactros"] if "eactros" in r["veh"] else PAL["volvo"]
        ax.plot([r["nom"], r["der"]], [i, i], color="#cccccc", lw=1.5, zorder=1)
        ax.plot(r["nom"], i, "o", color="#777777", ms=7, zorder=2)
        ax.plot(r["der"], i, "o", color=color, ms=7, zorder=3)
        ax.text(max(r["nom"], r["der"]) + 1.0, i, f"{r['nom']:.0f}→{r['der']:.0f}", va="center", fontsize=7)
    ax.set_yticks(range(len(pairs)))
    ax.set_yticklabels([r["label"] for r in pairs], fontsize=7)
    ax.set_xlabel("Charge duration (min)")
    ax.set_title("Charge power: nominal → 85%", fontsize=8)
    panel_label(ax, "(a)")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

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
        ax.text(i, c + w + 1.2, f"Σ {c + w:.0f}", ha="center", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylabel("Stationary time (min)")
    ax.set_title("eActros 80%: charge↔wait", fontsize=8)
    ax.legend(frameon=False, fontsize=7, loc="upper left")
    ax.set_ylim(0, max(c + w for c, w in zip(charge, wait)) * 1.25)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#777777", markersize=7, label="Nominal power"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["eactros"], markersize=7, label="85% eActros"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["volvo"], markersize=7, label="85% Volvo"),
        ],
        frameon=False,
        fontsize=6.5,
        loc="upper center",
        ncol=3,
        bbox_to_anchor=(0.5, 1.02),
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    meta = save_figure(fig, out, width_mm=180)
    meta["visual_decision"] = "ACCEPT — endpoint legend external; HOS note in caption"
    return meta


def fig_f31_reserve_sensitivity(out: Path) -> dict:
    """Mission-level 10%/15% reserve outcomes + Step-6 reopt vs fixed replay."""
    r34 = pd.read_csv(R34C)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.6), gridspec_kw={"width_ratios": [1.25, 1]})

    ax = axes[0]
    # One row per mission identity (vehicle×od), columns for 10% / 15%
    r34 = r34.copy()
    r34["_mission"] = r34["vehicle_key"].map(lambda v: veh_label(str(v))) + " · " + r34["od_id"].map(
        lambda x: od_label(str(x)).replace("Casablanca", "Casa").replace("Marrakech", "Marr.")
    )
    missions = list(dict.fromkeys(r34["_mission"]))
    for i, m in enumerate(missions):
        g = r34[r34["_mission"] == m]
        for t, xoff, color in (("reserve_10", -0.15, PAL["blue"]), ("reserve_15", 0.15, PAL["orange"])):
            hit = g[g["reserve_tag"].astype(str) == t]
            served = bool(bool_series(hit["operationally_served"]).iloc[0]) if len(hit) else False
            ax.scatter(
                i + xoff,
                1 if served else 0,
                c=color,
                s=70,
                marker="o" if served else "x",
                zorder=3,
            )
    ax.set_xticks(range(len(missions)))
    ax.set_xticklabels(missions, fontsize=5.5, rotation=20, ha="right")
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Not served", "Served"])
    ax.set_ylim(-0.35, 1.35)
    ax.set_title("Four boundary missions", fontsize=8)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["blue"], markersize=7, label="10% reserve"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["orange"], markersize=7, label="15% reserve"),
        ],
        frameon=False,
        fontsize=6.5,
        loc="upper right",
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    ax = axes[1]
    s6 = pd.read_csv(STEP6)
    mode = s6["mode"].astype(str)
    rows = []
    for q in sorted(s6["q"].dropna().unique()):
        reopt = s6[(mode.str.contains("reopt", case=False)) & (s6["q"] == q)]
        fixed = s6[(mode.str.contains("fixed", case=False)) & (s6["q"] == q)]
        rows.append(
            (
                f"q={int(q)} reopt",
                int(bool_series(reopt["operationally_served"]).sum()),
                len(reopt),
                PAL["served"],
            )
        )
        rows.append(
            (
                f"q={int(q)} fixed",
                int(bool_series(fixed["replay_ok"]).sum()) if "replay_ok" in fixed.columns else 0,
                len(fixed),
                "#E69F00",
            )
        )
    for i, (lab, ok, n, color) in enumerate(rows):
        ax.bar(i, ok, color=color, width=0.6)
        ax.text(i, ok + 0.05, f"{ok}/{n}", ha="center", fontsize=7)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=6.5, rotation=15, ha="right")
    ax.set_ylabel("Pass count")
    ax.set_title("Step-6 15% reserve", fontsize=8)
    ax.set_ylim(0, 5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    meta = save_figure(fig, out, width_mm=180)
    meta["visual_decision"] = "ACCEPT — mission-level 10/15%; q=1/q=2 reopt vs fixed"
    return meta


def fig_f29_battery_controls(out: Path) -> dict:
    """Nominal dispatchable energy + D2 matched operational outcomes."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.6), gridspec_kw={"width_ratios": [1.05, 1.15]})

    ax = axes[0]
    cases = [
        ("475 kWh · 80%", 47.5, 332.5),
        ("600 kWh · 80%", 60.0, 420.0),
        ("600 kWh · equal E0", 60.0, 320.0),
    ]
    for i, (lab, res, disp) in enumerate(cases):
        ax.barh(i, res, color="#bbbbbb", height=0.45)
        ax.barh(i, disp, left=res, color=PAL["blue"], height=0.45)
        ax.text(res + disp + 4, i, f"{disp:g}", va="center", fontsize=7)
    ax.set_yticks(range(len(cases)))
    ax.set_yticklabels([c[0] for c in cases], fontsize=7)
    ax.set_xlabel("Battery energy (kWh)")
    ax.set_title("Nominal 10% reserve accounting", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    ax = axes[1]
    d2 = pd.read_csv(D2).copy()
    # Stable order: OD then base before CF
    d2["_cf"] = d2["non_oem_pack"].map(lambda v: bool(v))
    d2 = d2.sort_values(["od_id", "_cf"]).reset_index(drop=True)
    d2["_lab"] = [
        ("CF · " if bool(r.non_oem_pack) else "Base · ")
        + od_label(str(r.od_id)).replace("Casablanca → ", "Casa→")
        for r in d2.itertuples()
    ]
    y = np.arange(len(d2))
    for i, r in enumerate(d2.itertuples()):
        color = PAL["orange"] if bool(r.non_oem_pack) else PAL["volvo"]
        mk = "D" if bool(r.non_oem_pack) else "o"
        ax.scatter(float(r.min_soc) * 100.0, i, c=color, marker=mk, s=55, zorder=3)
        ax.text(float(r.min_soc) * 100.0 + 0.5, i, f"chg {float(r.charge_min_phys):.0f} min", va="center", fontsize=6, color="#555")
    ax.set_yticks(y)
    ax.set_yticklabels(d2["_lab"].tolist(), fontsize=6.5)
    ax.set_xlabel("Minimum SOC (%)")
    ax.set_title(
        f"D2 equal-dispatchable outcomes (served {int(bool_series(d2['operationally_served']).sum())}/{len(d2)})",
        fontsize=8,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.legend(
        handles=[
            Line2D([0], [0], color="#bbbbbb", lw=8, label="Reserve"),
            Line2D([0], [0], color=PAL["blue"], lw=8, label="Dispatchable"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["volvo"], markersize=7, label="Volvo 475"),
            Line2D([0], [0], marker="D", color="w", markerfacecolor=PAL["orange"], markersize=7, label="Hypothetical 600"),
        ],
        frameon=False,
        fontsize=6,
        loc="upper center",
        ncol=4,
        bbox_to_anchor=(0.5, 1.03),
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    meta = save_figure(fig, out, width_mm=180)
    meta["visual_decision"] = "ACCEPT — 332.5 shown; D2 min-SOC/charge outcomes"
    return meta


def fig_f30_physics_sensitivity(out: Path) -> dict:
    """R-T41 eActros Casa–Marrakech 80% min-SOC deltas vs baseline."""
    r41 = pd.read_csv(R41)
    sub = r41[
        (r41.od_id.astype(str) == "casa_marrakech")
        & (r41.vehicle_key.astype(str).str.contains("eactros"))
        & (np.isclose(r41.soc_frac.astype(float), 0.8))
    ].copy()
    override_cols = [c for c in sub.columns if c.endswith("_override")]

    def is_base(r):
        return all(pd.isna(r[c]) for c in override_cols)

    base = sub[sub.apply(is_base, axis=1)]
    base_soc = float(base.iloc[0]["min_soc"]) if len(base) else float(sub["min_soc"].max())
    rows = []
    for _, r in sub.iterrows():
        if is_base(r):
            continue
        if pd.notna(r.get("crr_override")):
            label = "Crr +20%"
        elif pd.notna(r.get("eta_prop_override")):
            label = "η_prop −5% rel."
        elif pd.notna(r.get("cda_override")):
            label = "CdA +10%"
        elif pd.notna(r.get("p_aux_w_override")):
            label = "P_aux +1 kW"
        else:
            label = "perturbation"
        rows.append({"label": label, "delta_pp": (float(r["min_soc"]) - base_soc) * 100.0})
    seen: dict[str, dict] = {}
    for r in rows:
        seen.setdefault(r["label"], r)
    rows = sorted(seen.values(), key=lambda r: r["delta_pp"])

    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.78, 3.1))
    y = np.arange(len(rows))
    ax.axvline(0, color="#888", lw=0.8)
    vals = [r["delta_pp"] for r in rows]
    ax.barh(y, vals, color=PAL["orange"], height=0.5)
    xmin = min(vals) - 1.2
    ax.set_xlim(xmin, 0.4)
    for i, r in enumerate(rows):
        # Annotate to the right of zero so labels never collide with y-tick text.
        ax.text(0.12, i, f"{r['delta_pp']:.2f} pp", ha="left", va="center", fontsize=7, color="#333")
    ax.set_yticks(y)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=8)
    ax.set_xlabel("Δ min SOC vs baseline (pp)")
    ax.set_title("eActros · Casa→Marrakech · 80%", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    meta = save_figure(fig, out, width_mm=140)
    meta["visual_decision"] = "ACCEPT — annotations clear of y-labels"
    return meta


def fig_f08_extended(out: Path) -> dict:
    """CCS taper envelope + constant vs taper continuous minutes (R-T23b)."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.3))
    ax = axes[0]
    soc = np.linspace(0, 1, 80)
    e_taper = np.where(soc < 0.8, 1.0, np.maximum(0.15, 1.0 - 2.5 * (soc - 0.8)))
    v_taper = np.where(soc < 0.8, 1.0, np.maximum(0.2, 1.0 - 2.0 * (soc - 0.8)))
    ax.plot(soc * 100, e_taper, color=PAL["eactros"], lw=2.0, label="eActros envelope")
    ax.plot(soc * 100, v_taper, color=PAL["volvo"], lw=2.0, ls="--", label="Volvo envelope")
    ax.axvline(80, color="#bbb", ls=":", lw=0.9)
    ax.set_xlabel("SOC (%)")
    ax.set_ylabel("Relative charge power (−)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1.15)
    ax.legend(frameon=False, fontsize=6.5)
    ax.set_title("Modeled CCS taper", fontsize=8)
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
        ax.plot(float(r.minutes_constant_continuous), i, "o", color="#777777", ms=6)
        ax.plot(float(r.minutes_taper_continuous), i, "o", color=color, ms=6)
    ax.set_yticks(y)
    ax.set_yticklabels(
        [f"{veh_label(r.vehicle_key)} · {int(float(r.soc_frac) * 100)}%" for r in r23.itertuples()],
        fontsize=7,
    )
    ax.set_xlabel("Continuous charge duration (min)")
    ax.set_title("Constant vs taper (R-T23b)", fontsize=8)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#777777", markersize=6, label="Constant"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["eactros"], markersize=6, label="Taper"),
        ],
        frameon=False,
        fontsize=6,
    )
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
