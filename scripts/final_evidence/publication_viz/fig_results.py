"""Results figures R01–R09."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

from .geo import CRS_MOROCCO, attribution, load_city_anchors, path_nodes_to_line, plot_network_context
from .io_utils import bool_series, load_road_nodes, parse_node_path
from .paths import (
    CLOSE,
    FC,
    FE,
    I_ORDER,
    MARGIN_KEY,
    PANEL_RECIPROCAL,
    PANEL,
    PHYS_KEY_COLS,
    R17,
    R28C,
    R43B,
    ROOT,
    RESERVE_FRAC,
    STRESSED_ODS,
    UNLOCKS,
    MR,
)
from .style import (
    COL_DOUBLE_IN,
    PAL,
    STATUS_MARKERS,
    infra_col_label,
    panel_label,
    save_figure,
    soc_scenario_title,
    veh_label,
)
from .verify import margin_bins_unique, unlock_margins_pp

sys_path = ROOT / "scripts" / "final_evidence"
import sys

sys.path.insert(0, str(sys_path))
from run_pv_g0_g2_inventories import build_coverage_recount  # noqa: E402


def _veh_color(veh: str) -> str:
    return PAL["eactros"] if "eactros" in str(veh) else PAL["volvo"]


def _ordered_headline_ods(panel: pd.DataFrame) -> list[str]:
    present = set(panel["od_id"].unique())
    ordered: list[str] = []
    for a, b in PANEL_RECIPROCAL:
        for od in (a, b):
            if od in present and od not in ordered:
                ordered.append(od)
    for od in sorted(present):
        if od not in ordered:
            ordered.append(od)
    return ordered


def _feasibility_matrix(panel: pd.DataFrame, scen: str, od_list: list[str]) -> tuple[np.ndarray, list[str]]:
    sub = panel[panel["soc_scenario"] == scen]
    vehs = sorted(panel["vehicle_key"].unique())
    cols: list[str] = []
    mat = np.full((len(od_list), len(vehs) * len(I_ORDER)), np.nan)
    for j, veh in enumerate(vehs):
        for k, infra in enumerate(I_ORDER):
            cols.append(infra_col_label(veh, infra))
            for i, od in enumerate(od_list):
                hit = sub[(sub.od_id == od) & (sub.vehicle_key == veh) & (sub.infra_tag == infra)]
                if len(hit):
                    mat[i, j * len(I_ORDER) + k] = 1.0 if bool_series(hit["operationally_served"]).iloc[0] else 0.0
    return mat, cols


def fig_r01(out: Path, panel: pd.DataFrame) -> dict:
    cov = build_coverage_recount(panel)
    vsc = panel[bool_series(panel["operationally_served"])].groupby(
        ["vehicle_key", "soc_scenario", "infra_tag"]
    )["od_id"].nunique().reset_index(name="n_ods")
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.0))
    x = np.arange(len(cov))
    axes[0].bar(x - 0.2, cov["n_policy_rows_served"], width=0.35, label="policy (/56)", color=PAL["blue"])
    axes[0].bar(x + 0.2, cov["n_distinct_keys_served"], width=0.35, label="keys (/34)", color=PAL["orange"])
    for i, r in cov.iterrows():
        axes[0].text(i - 0.2, r["n_policy_rows_served"] + 1, str(int(r["n_policy_rows_served"])), ha="center", fontsize=6)
        axes[0].text(i + 0.2, r["n_distinct_keys_served"] + 1, str(int(r["n_distinct_keys_served"])), ha="center", fontsize=6)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(cov["infra_tag"])
    axes[0].set_ylim(0, 58)
    panel_label(axes[0], "(a)")

    for veh in sorted(panel["vehicle_key"].unique()):
        for scen in ["common_soc_80", "stressed_mixed"]:
            sub = vsc[(vsc.vehicle_key == veh) & (vsc.soc_scenario == scen)].set_index("infra_tag").reindex(I_ORDER)
            axes[1].plot(
                I_ORDER,
                sub["n_ods"],
                marker="o",
                label=f"{veh_label(veh)} · {soc_scenario_title(scen)}",
                color=_veh_color(veh),
            )
    axes[1].set_ylim(0, 15)
    axes[1].set_ylabel("ODs served / 14")
    axes[1].legend(frameon=False, fontsize=5, ncol=2)
    panel_label(axes[1], "(b)")
    return save_figure(fig, out, width_mm=180)


def fig_r02(out: Path, panel: pd.DataFrame) -> dict:
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 6.0), sharey=True)
    fig.subplots_adjust(bottom=0.2, wspace=0.08)
    od_list = _ordered_headline_ods(panel)
    for ax, scen, panel_chr in zip(axes, ["common_soc_80", "stressed_mixed"], ["(a)", "(b)"]):
        mat, cols = _feasibility_matrix(panel, scen, od_list)
        cmap = ListedColormap([PAL["infeasible"], PAL["served"]])
        ax.imshow(mat, aspect="auto", cmap=cmap, vmin=0, vmax=1)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                if np.isnan(mat[i, j]):
                    continue
                ax.text(
                    j,
                    i,
                    "\u2713" if mat[i, j] > 0.5 else "\u00d7",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="white" if mat[i, j] > 0.5 else "#222222",
                    fontweight="bold",
                    fontfamily="DejaVu Sans",
                )
        ax.set_xticks(range(len(cols)))
        ax.set_xticklabels(cols, rotation=90, ha="center", va="top", fontsize=6)
        for tick in ax.get_xticklabels():
            tick.set_fontfamily("DejaVu Sans")
        ax.set_yticks(range(len(od_list)))
        ax.set_yticklabels([o.replace("_", "\u2192") for o in od_list], fontsize=6)
        ax.set_title(soc_scenario_title(scen), fontsize=8, pad=6)
        panel_label(ax, panel_chr)
    fig.legend(
        handles=[
            Line2D([0], [0], marker="s", color="w", markerfacecolor=PAL["served"], markersize=8, label="served"),
            Line2D(
                [0],
                [0],
                marker="s",
                color="w",
                markerfacecolor=PAL["infeasible"],
                markersize=8,
                label="not operationally served",
            ),
        ],
        loc="lower center",
        ncol=2,
        frameon=False,
        fontsize=7,
        bbox_to_anchor=(0.5, -0.06),
    )
    return save_figure(fig, out, width_mm=180)


def fig_r03(out: Path, panel: pd.DataFrame) -> dict:
    from matplotlib.lines import Line2D

    paths = pd.read_csv(MR / "path_alternatives.csv")
    nodes = load_road_nodes()
    p80 = panel[panel["soc_scenario"] == "common_soc_80"]
    configs = [
        ("eactros_600", "I0"),
        ("eactros_600", "I3"),
        ("volvo_475", "I0"),
        ("volvo_475", "I3"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(COL_DOUBLE_IN, 6.4))
    fig.subplots_adjust(hspace=0.18, wspace=0.06, bottom=0.08)
    for ax, (veh, infra) in zip(axes.flat, configs):
        plot_network_context(ax, mw_sample=1, trunk_sample=10, coastline=True, primary=False)
        served_ods = set(
            p80[
                (p80.vehicle_key == veh)
                & (p80.infra_tag == infra)
                & bool_series(p80["operationally_served"])
            ]["od_id"].astype(str)
        )
        # method column may be shortest_distance or shortest
        if "method" in paths.columns:
            ref = paths[paths["method"].astype(str).str.contains("shortest", case=False, na=False)]
        else:
            ref = paths
        ref = ref[ref["od_id"].astype(str).isin(set(p80["od_id"].astype(str)))]
        for _, r in ref.iterrows():
            ls = path_nodes_to_line(nodes, parse_node_path(r["node_path_json"]))
            if ls is None:
                continue
            g = gpd.GeoSeries([ls], crs="EPSG:4326").to_crs(CRS_MOROCCO)
            served = str(r["od_id"]) in served_ods
            color = PAL["served"] if served else "#b0b0b0"
            lw = 1.35 if served else 0.9
            g.plot(ax=ax, color=color, linewidth=lw, alpha=0.92, zorder=5 if served else 4)
        ax.set_title(
            f"{veh_label(veh)} · {infra}: {len(served_ods)}/14 ODs served",
            fontsize=8,
            pad=3,
        )
        if ax is axes.flat[0]:
            attribution(ax)
    for i, lbl in enumerate(["(a)", "(b)", "(c)", "(d)"]):
        panel_label(axes.flat[i], lbl)
    handles = [
        Line2D([0], [0], color=PAL["served"], lw=2.5, label="Served OD (shortest reference)"),
        Line2D([0], [0], color="#b0b0b0", lw=2.0, label="Not served"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=2, frameon=False, fontsize=7)
    return save_figure(fig, out, width_mm=180)


def fig_r04(out: Path, unlocks: pd.DataFrame) -> dict:
    u = unlocks.copy()
    u["margin_pp"] = unlock_margins_pp(u)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.5), gridspec_kw={"width_ratios": [1, 1.3]})
    sc = u["delta_site"].value_counts()
    axes[0].bar([s.replace("y_", "") for s in sc.index], sc.values, color=PAL["green"])
    axes[0].set_ylabel("Strict unlock count")
    panel_label(axes[0], "(a)")

    labels = [
        f"{veh_label(r.vehicle_key)}\n{r.od_id.replace('_', '→')}\n"
        f"dep. SOC {int(float(r.soc_frac)*100)}% · {r.pred_infra}\u2192{r.succ_infra}"
        for r in u.itertuples()
    ]
    y = np.arange(len(u))
    colors = [_veh_color(v) for v in u["vehicle_key"]]
    axes[1].scatter(u["margin_pp"], y, c=colors, s=40, zorder=3, edgecolors="white", linewidths=0.4)
    axes[1].axvline(2, color=PAL["orange"], ls="--", lw=0.8, label="2 pp band")
    axes[1].axvline(5, color=PAL["vermillion"], ls="--", lw=0.8, label="5 pp band")
    axes[1].set_yticks(y)
    axes[1].set_yticklabels(labels, fontsize=5)
    axes[1].set_xlabel("Margin above 10% reserve (percentage points)")
    axes[1].legend(frameon=False, fontsize=5, loc="lower right")
    panel_label(axes[1], "(b)")
    return save_figure(fig, out, width_mm=180)


def _soc_distance_trace(acts: list[dict]) -> tuple[list[float], list[float], list[tuple[float, float, str]]]:
    dist_km: list[float] = []
    soc_vals: list[float] = []
    charges: list[tuple[float, float, str]] = []
    if not acts:
        return dist_km, soc_vals, charges
    first = acts[0]
    dist_km.append(float(first.get("cum_distance_m", 0.0)) / 1000.0)
    soc_vals.append(float(first.get("soc_before", first.get("soc_after", 0.5))))
    for a in acts:
        typ = a.get("action_type") or a.get("type")
        dk = float(a.get("cum_distance_m", 0.0)) / 1000.0
        if typ == "DRIVE":
            dist_km.append(dk)
            soc_vals.append(float(a.get("soc_after", a.get("soc_before", soc_vals[-1]))))
        elif typ == "CHARGE":
            site = str(a.get("site") or a.get("node") or "charger")
            soc_b = float(a.get("soc_before", soc_vals[-1]))
            soc_a = float(a.get("soc_after", soc_b))
            charges.append((dk, soc_a, site))
            dist_km.extend([dk, dk])
            soc_vals.extend([soc_b, soc_a])
    return dist_km, soc_vals, charges


def fig_r05(out: Path) -> dict:
    cases = [
        ("eactros_600", "casa_agadir", 0.5, "I1"),
        ("eactros_600", "casa_marrakech", 0.5, "I1"),
        ("eactros_600", "casa_tangier", 0.8, "I2"),
    ]
    trace_dir = ROOT / "results/final_evidence/experiments/referee_2026_11_29/traces"
    loaded: list[tuple[dict, str, str, float, str]] = []
    for veh, od, soc, infra in cases:
        matches = sorted(trace_dir.glob(f"p3_{veh}_{od}_s{int(soc * 100)}_{infra}_*.json"))
        if matches:
            loaded.append((json.loads(matches[0].read_text(encoding="utf-8")), veh, od, soc, infra))
    n = max(len(loaded), 1)
    fig, axes = plt.subplots(n, 1, figsize=(COL_DOUBLE_IN, 2.3 * n), squeeze=False)
    fig.subplots_adjust(hspace=0.55)
    for row, item in enumerate(loaded):
        tr, veh, od, soc_dep, infra = item
        ax = axes[row, 0]
        acts = json.loads(tr["action_trace_json"])
        dist, soc_v, charges = _soc_distance_trace(acts)
        ax.plot(dist, soc_v, color=PAL["eactros"], lw=1.0)
        ax.axhline(RESERVE_FRAC, color=PAL["orange"], ls="--", lw=0.8)
        min_soc = tr.get("min_soc")
        if min_soc is not None:
            ax.scatter([dist[-1]], [float(min_soc)], color=PAL["vermillion"], s=18, zorder=4)
        for dk, soc_at, site in charges:
            ax.axvline(dk, color="#cccccc", ls=":", lw=0.6, zorder=1)
            short = site.replace("_ca", "").replace("_rt", "").replace("_", " ")[:14]
            ax.scatter([dk], [soc_at], facecolors="none", edgecolors=PAL["orange"], s=42, zorder=5)
            if len(charges) <= 2:
                ax.text(dk, min(0.98, soc_at + 0.08), short, fontsize=5, ha="center", rotation=0)
        od_disp = od.replace("_", "\u2192")
        min_txt = f"{100 * float(min_soc):.1f}%" if min_soc is not None else "\u2014"
        ax.set_title(
            f"{veh_label(veh)} \u00b7 {od_disp} \u00b7 dep. SOC {int(soc_dep * 100)}% \u00b7 {infra} "
            f"(min SOC {min_txt})",
            fontsize=7,
            loc="left",
        )
        ax.set_ylim(0.0, 1.0)
        if row == n - 1:
            ax.set_xlabel("Distance (km)")
        else:
            ax.tick_params(labelbottom=False)
        ax.set_ylabel("SOC (\u2014)")
        ax.text(
            0.02,
            RESERVE_FRAC + 0.02,
            "reserve",
            transform=ax.get_yaxis_transform(),
            fontsize=6,
            color=PAL["orange"],
            clip_on=False,
        )
        if row == 0:
            panel_label(ax, "(a)")
    if not loaded:
        axes[0, 0].text(0.5, 0.5, "No certified traces found for declared cases.", ha="center")
        axes[0, 0].set_axis_off()
    return save_figure(fig, out, width_mm=180)


def fig_r06(out: Path, margins: pd.DataFrame) -> dict:
    ms = margins[bool_series(margins["operationally_served"])].drop_duplicates(MARGIN_KEY)
    pp = ms["reserve_margin_pp"].astype(float)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3))
    axes[0].plot(np.sort(pp), np.linspace(0, 1, len(pp)), color=PAL["blue"])
    axes[0].axvline(2, color=PAL["orange"], ls="--")
    axes[0].axvline(5, color=PAL["vermillion"], ls="--")
    axes[0].set_xlabel("Reserve margin (pp)")
    axes[0].set_ylabel("ECDF (tested keys)")
    panel_label(axes[0], "(a)")
    for veh in ms["vehicle_key"].unique():
        v = ms[ms.vehicle_key == veh]["reserve_margin_pp"].astype(float)
        axes[1].scatter(v, np.random.uniform(-0.1, 0.1, len(v)), label=veh, color=_veh_color(veh), alpha=0.7)
    axes[1].legend(frameon=False, fontsize=6)
    panel_label(axes[1], "(b)")
    return save_figure(fig, out, width_mm=180)


def fig_r07(out: Path) -> dict:
    seg = pd.read_csv(CLOSE / "phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv")
    sub = seg[seg["od_id"] == "casa_agadir"].head(800)
    fig, axes = plt.subplots(2, 2, figsize=(COL_DOUBLE_IN, 4))
    terrains = ["stored", "glo30_ma90", "glo30_ma30"]
    terr_labels = {"stored": "stored profile", "glo30_ma90": "DEM 90 m", "glo30_ma30": "DEM 30 m"}
    colors = {"stored": PAL["blue"], "glo30_ma90": PAL["green"], "glo30_ma30": PAL["orange"]}
    for terr in terrains:
        g = sub[sub["terrain_profile_version"] == terr]
        if not len(g):
            continue
        x = g["chainage_start_m"].astype(float) / 1000
        lbl = terr_labels.get(terr, terr)
        axes[0, 0].plot(x, g["elevation_start_m"], color=colors[terr], lw=0.7, label=lbl)
        axes[0, 1].plot(x, g["grade_percent"], color=colors[terr], lw=0.6, label=lbl)
    axes[0, 0].set_xlabel("Chainage (km)")
    axes[0, 0].set_ylabel("Elevation (m)")
    axes[0, 1].set_xlabel("Chainage (km)")
    axes[0, 1].set_ylabel("Grade (%)")
    axes[0, 0].legend(fontsize=6, frameon=False)
    axes[0, 1].legend(fontsize=6, frameon=False)
    terrain = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
    oc = terrain["outcome_cell"].value_counts()
    axes[1, 0].bar(oc.index.astype(str), oc.values, color=[PAL["green"], PAL["orange"], PAL["grey"]][: len(oc)])
    axes[1, 0].set_ylabel("Cell count")
    axes[1, 0].set_xlabel("Re-optimization outcome")
    fixed = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    fr = fixed["replay_ok"].value_counts()
    axes[1, 1].bar(["pass", "fail"], [int(fr.get(True, 0)), int(fr.get(False, 0))], color=[PAL["green"], PAL["orange"]])
    axes[1, 1].set_ylabel("Replay count")
    for i, lbl in enumerate(["(a)", "(b)", "(c)", "(d)"]):
        panel_label(axes.flat[i], lbl)
    return save_figure(fig, out, width_mm=180)


def _r28_point_style(row: pd.Series) -> tuple[str, str]:
    if str(row.get("status")) == "LIMIT_REACHED" or str(row.get("solver_status")) == "LIMIT_REACHED":
        return STATUS_MARKERS["limit"]
    if bool_series(pd.Series([row.get("operationally_served")])).iloc[0]:
        return STATUS_MARKERS["served"]
    return STATUS_MARKERS["infeasible"]


def fig_r08(out: Path) -> dict:
    from matplotlib.lines import Line2D

    r28 = pd.read_csv(R28C) if R28C.is_file() else pd.DataFrame()
    r28 = r28[r28["payload_kg"].isin([10000, 15000])] if len(r28) else r28
    ods = sorted(r28["od_id"].unique()) if len(r28) else []
    vehs = sorted(r28["vehicle_key"].unique()) if len(r28) else []
    fig, axes = plt.subplots(
        len(ods) if ods else 1,
        len(vehs) if vehs else 1,
        figsize=(COL_DOUBLE_IN, max(3.2, 1.35 * max(len(ods), 1))),
        squeeze=False,
        sharex=True,
        sharey=True,
    )
    infra_styles = {
        "I0": {"face": "none", "edge": PAL["grey"], "lw": 0.8},
        "I1": {"face": "none", "edge": PAL["blue"], "lw": 1.2},
        "I1_ac": {"face": PAL["blue"], "edge": PAL["blue"], "lw": 0.8},
        "I2": {"face": "none", "edge": PAL["orange"], "lw": 1.0},
    }
    for i, od in enumerate(ods):
        for j, veh in enumerate(vehs):
            ax = axes[i, j]
            sub = r28[(r28.od_id == od) & (r28.vehicle_key == veh)]
            for _, row in sub.iterrows():
                mk, col = _r28_point_style(row)
                sty = infra_styles.get(str(row.infra_tag), {"face": "none", "edge": col, "lw": 1.0})
                y = row["payload_kg"] / 1000.0
                x = row["soc_frac"]
                if mk == "x":
                    ax.scatter(x, y, marker=mk, s=32, c=col, zorder=3)
                else:
                    ax.scatter(
                        x,
                        y,
                        marker=mk,
                        s=40,
                        facecolors=sty.get("face", "none"),
                        edgecolors=sty.get("edge", col),
                        linewidths=sty.get("lw", 1.0),
                        zorder=3,
                    )
            ax.set_yticks([10, 15])
            ax.set_xticks([0.5, 0.8])
            ax.set_xticklabels(["50%", "80%"])
            ax.set_xlabel("Departure SOC" if i == len(ods) - 1 else "")
            ax.set_ylabel("Payload (t)" if j == 0 else "")
            if i == 0:
                ax.set_title(veh_label(veh), fontsize=7)
            if j == 0:
                ax.text(
                    -0.28,
                    0.5,
                    od.replace("_", "\u2192"),
                    transform=ax.transAxes,
                    rotation=90,
                    va="center",
                    fontsize=6,
                )
    panel_label(axes[0, 0], "(a)")
    status_handles = [
        Line2D([0], [0], marker=m, color="w", markerfacecolor=c, markersize=7, label=n.replace("_", " "))
        for n, (m, c) in STATUS_MARKERS.items()
        if n != "not_evaluated"
    ]
    infra_handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor="none", markeredgecolor=PAL["blue"], label="I1"),
        Line2D(
            [0],
            [0],
            marker="o",
            color="w",
            markerfacecolor=PAL["blue"],
            markeredgecolor=PAL["blue"],
            label="I1_ac",
        ),
    ]
    fig.subplots_adjust(bottom=0.16, hspace=0.4, wspace=0.28)
    fig.legend(
        handles=status_handles + infra_handles,
        loc="lower center",
        ncol=5,
        frameon=False,
        fontsize=6,
        bbox_to_anchor=(0.5, 0.0),
    )
    fig.text(
        0.5,
        0.045,
        "I1: open circles · I1_ac: filled blue circles (Benguerir AC envelope)",
        ha="center",
        fontsize=5.5,
        color="#555555",
    )
    return save_figure(fig, out, width_mm=180)


def fig_r09(out: Path) -> dict:
    r17 = pd.read_csv(R17) if R17.is_file() else pd.DataFrame()
    grid = pd.read_csv(FC / "g4_thermal/THERMAL_GRID_SENSITIVITY.csv")
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3))
    if len(r17):
        for _, r in r17.iterrows():
            axes[0].scatter(
                0 if not r.get("refrigeration_on") else 1,
                r.get("E_refrig_kwh_trace") if pd.notna(r.get("E_refrig_kwh_trace")) else np.nan,
                color=_veh_color(r["vehicle_key"]),
                s=30,
            )
        axes[0].set_xticks([0, 1])
        axes[0].set_xticklabels(["off", "on"])
        axes[0].set_ylabel("E_refrig (kWh, trace)")
        axes[0].set_xlabel("Refrigeration")
    x = np.arange(len(grid))
    axes[1].bar(x - 0.2, grid["off_charge_min_phys"], width=0.35, label="off", color=PAL["blue"])
    axes[1].bar(x + 0.2, grid["on_charge_min_phys"], width=0.35, label="on", color=PAL["orange"])
    axes[1].legend(frameon=False, fontsize=6)
    panel_label(axes[0], "(a)")
    panel_label(axes[1], "(b)")
    return save_figure(fig, out, width_mm=180)


def render_all(fig_dir: Path, panel: pd.DataFrame | None = None) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    if panel is None:
        panel = pd.read_csv(PANEL)
    margins = pd.read_csv(FE / "tables/results/R-T44_operating_margins.csv")
    unlocks = pd.read_csv(UNLOCKS)
    return {
        "R01_infrastructure_coverage.png": fig_r01(fig_dir / "R01_infrastructure_coverage.png", panel),
        "R02_directional_feasibility.png": fig_r02(fig_dir / "R02_directional_feasibility.png", panel),
        "R03_geographic_feasibility.png": fig_r03(fig_dir / "R03_geographic_feasibility.png", panel),
        "R04_infrastructure_unlocks.png": fig_r04(fig_dir / "R04_infrastructure_unlocks.png", unlocks),
        "R05_operational_trajectories.png": fig_r05(fig_dir / "R05_operational_trajectories.png"),
        "R06_reserve_margins.png": fig_r06(fig_dir / "R06_reserve_margins.png", margins),
        "R07_terrain_mechanism_and_robustness.png": fig_r07(fig_dir / "R07_terrain_mechanism_and_robustness.png"),
        "R08_payload_soc_tested_points.png": fig_r08(fig_dir / "R08_payload_soc_tested_points.png"),
        "R09_refrigeration_effects.png": fig_r09(fig_dir / "R09_refrigeration_effects.png"),
    }