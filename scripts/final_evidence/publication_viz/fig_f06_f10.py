"""Principal figures F06–F10."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from .geo import (
    CRS_MOROCCO,
    add_north_arrow,
    add_scale_bar_km,
    annotate_cities,
    attribution,
    load_city_anchors,
    path_nodes_to_line,
    plot_network_context,
)
from .io_utils import bool_series, load_road_nodes, parse_node_path
from .paths import (
    B3,
    CLOSE,
    DT04,
    FE,
    FC,
    I_MAP,
    MARGINS,
    MR,
    PANEL,
    PHYS_KEY_COLS,
    R17,
    R28C,
    R43B,
    RESERVE_FRAC,
    ROOT,
    THERMAL_GRID,
    UNLOCKS,
)
from .style import COL_DOUBLE_IN, PAL, panel_label, save_figure, veh_label
from .verify import unlock_margins_pp


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_actions(trace_rel: str) -> tuple[list[dict], Path, str]:
    p = ROOT / trace_rel if not Path(trace_rel).is_absolute() else Path(trace_rel)
    if not p.exists():
        p = FE / trace_rel
    raw = json.loads(p.read_text(encoding="utf-8"))
    acts = raw.get("action_trace_json") or raw.get("actions") or []
    if isinstance(acts, str):
        acts = json.loads(acts)
    return acts, p, _sha256(p)


def _resolve_b3_trace(vehicle: str, od: str, soc: float, infra: str) -> pd.Series:
    b3 = pd.read_csv(B3)
    hit = b3[
        (b3.vehicle_key == vehicle)
        & (b3.od_id == od)
        & (np.isclose(b3.soc_frac.astype(float), soc))
        & (b3.infra_tag == infra)
    ]
    if len(hit) != 1:
        raise RuntimeError(f"Expected 1 B3 row for {vehicle, od, soc, infra}, got {len(hit)}")
    return hit.iloc[0]


def fig_f06(out: Path) -> dict:
    """Geographic infrastructure unlocks — continuous motorways + actual OD route geometries."""
    from .access_geom import benguerir_ca_ac_rows
    from .geo import od_route_line

    unlocks = pd.read_csv(UNLOCKS)
    cand = pd.read_csv(DT04)
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    ca, ac = benguerir_ca_ac_rows(cand)
    lara = cand[
        (cand.name_token.astype(str).str.lower() == "larache")
        & pd.to_numeric(cand.lon, errors="coerce").notna()
    ]

    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.2))
    from .geo import headline_od_routes, plot_study_corridors
    from .paths import HEADLINE_ODS

    plot_network_context(
        ax,
        mw_sample=1,
        trunk_sample=4,
        coastline=True,
        primary=False,
        motorway=False,
        overlay_study_corridors=False,
        fit_to="corridors",
    )
    # Neutral continuous study network under unlock highlights
    base = plot_study_corridors(ax, HEADLINE_ODS, color="#7a8690", linewidth=1.7, zorder=4, casing=True)
    if base is not None and len(base):
        xmin, ymin, xmax, ymax = base.total_bounds
        pad = 45000.0
        ax.set_xlim(xmin - pad, xmax + pad)
        ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_aspect("equal", adjustable="box")
    if len(cities):
        cities.plot(ax=ax, color="#222", markersize=22, zorder=6, edgecolor="white", linewidth=0.4)
    annotate_cities(ax, cities, fontsize=7)

    # Three added directional sites (inventory coordinates)
    for row, color, marker in [
        (ca, "#D55E00", "^"),
        (ac, "#0072B2", "v"),
    ]:
        if row is not None and pd.notna(row.get("lon")):
            g = gpd.GeoDataFrame(
                geometry=gpd.points_from_xy([float(row.lon)], [float(row.lat)]), crs="EPSG:4326"
            )
            g.to_crs(CRS_MOROCCO).plot(
                ax=ax, color=color, marker=marker, markersize=75, zorder=8, edgecolor="white", linewidth=0.5
            )
    if len(lara):
        g = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy(lara.lon.astype(float), lara.lat.astype(float)), crs="EPSG:4326"
        )
        g.to_crs(CRS_MOROCCO).plot(
            ax=ax, color="#009E73", marker="s", markersize=50, zorder=8, edgecolor="white", linewidth=0.5
        )

    # Actual shortest-path geometries for unlock ODs (not schematic chords).
    # Draw eActros then Volvo with distinct widths so shared corridors remain readable.
    for i, r in unlocks.iterrows():
        line = od_route_line(str(r.od_id))
        if line is None:
            continue
        plot_g = gpd.GeoDataFrame(geometry=[line], crs="EPSG:4326").to_crs(CRS_MOROCCO)
        is_e = "eactros" in str(r.vehicle_key)
        color = PAL["eactros"] if is_e else PAL["volvo"]
        ls = "-" if float(r.soc_frac) >= 0.75 else (0, (2.5, 1.4))
        lw = 2.4 if is_e else 1.7
        plot_g.plot(ax=ax, color=color, linewidth=lw, linestyle=ls, zorder=5 + (0 if is_e else 1), alpha=0.9)

    add_scale_bar_km(ax, 100)
    add_north_arrow(ax)
    handles = [
        Line2D([0], [0], color="#7a8690", lw=2.0, label="Study corridors"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#D55E00", markersize=8, label="Benguerir CA (I1+)"),
        Line2D([0], [0], marker="v", color="w", markerfacecolor="#0072B2", markersize=8, label="Benguerir AC (I3)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#009E73", markersize=7, label="Larache RT (I2+)"),
        Line2D([0], [0], color=PAL["eactros"], lw=2.2, label="eActros unlock route"),
        Line2D([0], [0], color=PAL["volvo"], lw=1.8, label="Volvo unlock route"),
        Line2D([0], [0], color="#333", lw=1.2, ls="--", label="50% departure SOC"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=6, framealpha=0.92)
    attribution(ax, "Unlock routes = continuous shortest-OD geometries; not edge-feasibility coloring")
    panel_label(ax, "(a)")
    return save_figure(fig, out, width_mm=180)


def fig_f07(out: Path) -> dict:
    """Two certified missions: SOC vs distance + elapsed-time schedule (no elevation fight)."""
    from .paths import DEM_PROFILE_CASA_AGADIR

    cases = [
        ("eactros_600", "casa_agadir", 0.5, "I1"),
        ("volvo_475", "casa_agadir", 0.8, "I1"),
    ]
    # Thin DEM context under SOC only (secondary axis), not a competing panel.
    prof = pd.read_csv(DEM_PROFILE_CASA_AGADIR) if DEM_PROFILE_CASA_AGADIR.exists() else None

    fig, axes = plt.subplots(2, 2, figsize=(COL_DOUBLE_IN, 5.4), sharex=False)
    meta_notes = []
    for col, (veh, od, soc, infra) in enumerate(cases):
        row = _resolve_b3_trace(veh, od, soc, infra)
        acts, path, digest = _load_actions(str(row.trace_path))
        meta_notes.append(f"{veh} {od} s{soc} {infra} sha={digest[:12]} file={path.name}")

        dist = [0.0]
        socs = [float(soc)]
        charges = []
        for a in acts:
            typ = str(a.get("action_type") or "").upper()
            dk = float(a.get("cum_distance_m", dist[-1] * 1000.0) or dist[-1] * 1000.0) / 1000.0
            if typ == "DRIVE":
                dist.append(dk)
                socs.append(float(a.get("soc_after", socs[-1])))
            elif typ == "CHARGE":
                sb = float(a.get("soc_before", socs[-1]))
                sa = float(a.get("soc_after", sb))
                charges.append((dk, sb, sa, str(a.get("site") or a.get("node") or "chg")))
                dist.extend([dk, dk])
                socs.extend([sb, sa])

        route_km = max(dist) if dist else 1.0
        color = PAL["eactros"] if "eactros" in veh else PAL["volvo"]

        ax_s = axes[0, col]
        if prof is not None:
            ax_e = ax_s.twinx()
            ax_e.fill_between(prof["distance_km"], prof["elevation_m"], color="#d9e8f5", zorder=1, alpha=0.7)
            ax_e.plot(prof["distance_km"], prof["elevation_m"], color="#9bb4c9", lw=0.7, zorder=2)
            ax_e.set_ylabel("Elevation (m)", color="#7a8690", fontsize=6.5)
            ax_e.tick_params(axis="y", labelsize=6, colors="#7a8690")
            ax_e.set_ylim(0, max(float(prof["elevation_m"].max()) * 1.35, 1))
        ax_s.plot(dist, socs, color=color, lw=1.6, marker="o", ms=2.8, zorder=5, label="Action-boundary SOC")
        ax_s.axhline(RESERVE_FRAC, color=PAL["orange"], ls="--", lw=0.9, zorder=4)
        ax_s.text(
            0.98,
            RESERVE_FRAC + 0.02,
            "reserve",
            transform=ax_s.get_yaxis_transform(),
            ha="right",
            fontsize=6,
            color=PAL["orange"],
            zorder=6,
        )
        for dk, sb, sa, site in charges:
            ax_s.plot([dk, dk], [sb, sa], color="#666", lw=1.4, zorder=5)
            ax_s.plot(dk, sa, "o", mfc="white", mec=PAL["orange"], ms=5, zorder=6)
            ax_s.text(dk, min(sa + 0.04, 1.0), site.replace("_", " "), fontsize=5.5, ha="center", zorder=6)
        min_soc = (
            float(row["panel_min_soc"])
            if "panel_min_soc" in row.index and pd.notna(row.get("panel_min_soc"))
            else float(min(socs))
        )
        idx = int(np.argmin(np.asarray(socs, dtype=float)))
        ax_s.plot(dist[idx], socs[idx], marker="v", color="#111", ms=6, zorder=7)
        ax_s.text(dist[idx], max(socs[idx] - 0.06, 0.02), f"min {min_soc * 100:.1f}%", fontsize=5.5, ha="center")
        ax_s.set_ylim(0, 1.05)
        ax_s.set_xlim(0, route_km * 1.02)
        ax_s.set_ylabel("SOC (−)")
        ax_s.set_xlabel("Executed route distance (km)")
        ax_s.set_title(
            f"{veh_label(veh)} · {_od_city(od)} · dep. SOC {int(soc * 100)}% · {infra}",
            fontsize=7.5,
        )
        panel_label(ax_s, "(a)" if col == 0 else "(b)")

        ax_t = axes[1, col]
        t_end = 0.0
        for a in acts:
            typ = str(a.get("action_type") or "").upper()
            t0 = float(a.get("t_start_s", 0.0)) / 60.0
            t1 = float(a.get("t_end_s", t0)) / 60.0
            if typ == "DRIVE":
                c = "#0072B2"
            elif typ == "CHARGE":
                c = "#E69F00"
            else:
                c = "#999999"
            ax_t.barh(0, max(t1 - t0, 0.0), left=t0, height=0.55, color=c, edgecolor="white", linewidth=0.3)
            t_end = max(t_end, t1)
        ax_t.set_yticks([])
        ax_t.set_xlabel("Elapsed time (min)")
        ax_t.set_xlim(0, max(t_end * 1.05, 1))
        ax_t.legend(
            handles=[
                Line2D([0], [0], color="#0072B2", lw=6, label="Driving"),
                Line2D([0], [0], color="#E69F00", lw=6, label="Charging"),
                Line2D([0], [0], color="#999999", lw=6, label="Wait / other"),
            ],
            loc="upper right",
            fontsize=6,
            frameon=False,
        )
        panel_label(ax_t, "(c)" if col == 0 else "(d)")

    fig.tight_layout()
    print("F07 traces:", meta_notes)
    return save_figure(fig, out, width_mm=180)


def _od_city(od: str) -> str:
    return od.replace("_", " → ")


def fig_f08(out: Path) -> dict:
    """ECDF of reserve margins for 97 unique served keys + vehicle strip."""
    m = pd.read_csv(MARGINS)
    served = m[bool_series(m["operationally_served"])].copy()
    uniq = served.drop_duplicates(PHYS_KEY_COLS).copy()
    uniq["reserve_margin_pp"] = uniq["reserve_margin_pp"].astype(float)
    unlocks = pd.read_csv(UNLOCKS)
    unlocks["margin_pp"] = unlock_margins_pp(unlocks)
    unlock_keys = set(
        zip(unlocks.vehicle_key, unlocks.od_id, unlocks.soc_frac.round(2), unlocks.payload_kg.round(1), unlocks.succ_infra)
    )

    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.4), gridspec_kw={"width_ratios": [1.25, 1]})
    # ECDF
    ax = axes[0]
    x = np.sort(uniq["reserve_margin_pp"].to_numpy())
    y = np.arange(1, len(x) + 1) / len(x)
    ax.step(x, y, where="post", color="#333", lw=1.5)
    ax.axvline(2, color=PAL["orange"], ls="--", lw=0.9)
    ax.axvline(5, color=PAL["vermillion"], ls="--", lw=0.9)
    ax.set_xlabel("Reserve margin (percentage points)")
    ax.set_ylabel("Empirical CDF")
    ax.set_xlim(left=min(0, x.min() - 0.5))
    ax.text(0.98, 0.05, f"n = {len(uniq)} unique keys", transform=ax.transAxes, ha="right", fontsize=6.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")

    # strip by vehicle (deterministic jitter from rank)
    ax2 = axes[1]
    for i, veh in enumerate(sorted(uniq.vehicle_key.unique())):
        sub = uniq[uniq.vehicle_key == veh].sort_values("reserve_margin_pp")
        n = len(sub)
        jitter = (np.arange(n) - (n - 1) / 2) / max(n, 1) * 0.25
        is_unlock = [
            (r.vehicle_key, r.od_id, round(float(r.soc_frac), 2), round(float(r.payload_kg), 1), r.infra_tag) in unlock_keys
            for r in sub.itertuples()
        ]
        base = PAL["eactros"] if "eactros" in veh else PAL["volvo"]
        colors = ["#000000" if u else base for u in is_unlock]
        sizes = [36 if u else 14 for u in is_unlock]
        markers = ["*" if u else "o" for u in is_unlock]
        for x, y, c, s, m in zip(sub["reserve_margin_pp"], i + jitter, colors, sizes, markers):
            ax2.scatter([x], [y], c=c, s=s, marker=m, alpha=0.9, edgecolors="none", zorder=4 if m == "*" else 3)
    ax2.axvline(2, color=PAL["orange"], ls="--", lw=0.9)
    ax2.axvline(5, color=PAL["vermillion"], ls="--", lw=0.9)
    ax2.set_yticks([0, 1])
    ax2.set_yticklabels([veh_label(v) for v in sorted(uniq.vehicle_key.unique())])
    ax2.set_xlabel("Reserve margin (pp)")
    ax2.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["eactros"], markersize=6, label="eActros"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["volvo"], markersize=6, label="Volvo"),
            Line2D([0], [0], marker="*", color="w", markerfacecolor="#000000", markersize=9, label="Strict unlock"),
        ],
        frameon=False,
        fontsize=6,
        loc="lower right",
    )
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    panel_label(ax2, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f09(out: Path) -> dict:
    """Terrain mechanism: corridor pin + elevation near failure + power exceedance (3 panels)."""
    seg = pd.read_csv(CLOSE / "phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv", low_memory=False)
    viol = seg[seg["violation_type"].astype(str) == "peak_motor_power_exceeded"].copy()
    prefer = viol[(viol.od_id == "casa_agadir") & (viol.terrain_profile_version == "glo30_ma30")]
    focus = prefer.iloc[0] if len(prefer) else (viol.iloc[0] if len(viol) else None)

    fig, axes = plt.subplots(1, 3, figsize=(COL_DOUBLE_IN, 3.6), gridspec_kw={"width_ratios": [1.05, 1.1, 1.1]})

    ax = axes[0]
    plot_network_context(
        ax,
        mw_sample=1,
        trunk_sample=4,
        coastline=True,
        motorway=False,
        overlay_study_corridors=False,
        fit_to="corridors",
    )
    paths = pd.read_csv(MR / "path_alternatives.csv")
    nodes = load_road_nodes()
    ref = paths[
        (paths.od_id == "casa_agadir")
        & (paths.method.astype(str).str.contains("shortest", case=False, na=False))
    ]
    if len(ref):
        ls = path_nodes_to_line(nodes, parse_node_path(ref.iloc[0]["node_path_json"]))
        if ls is not None:
            gdf = gpd.GeoDataFrame(geometry=[ls], crs="EPSG:4326").to_crs(CRS_MOROCCO)
            if len(gdf) and not gdf.empty:
                gdf.plot(ax=ax, color=PAL["vermillion"], linewidth=2.0, zorder=6)
                xmin, ymin, xmax, ymax = gdf.total_bounds
                pad = 35000.0
                ax.set_xlim(xmin - pad, xmax + pad)
                ax.set_ylim(ymin - pad, ymax + pad)
                ax.set_aspect("equal", adjustable="box")
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    if len(cities):
        cities.plot(ax=ax, color="#222", markersize=14, zorder=5, edgecolor="white", linewidth=0.3)
    if focus is not None and pd.notna(focus.get("lon_start")) and pd.notna(focus.get("lat_start")):
        pt = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy([float(focus.lon_start)], [float(focus.lat_start)]),
            crs="EPSG:4326",
        ).to_crs(CRS_MOROCCO)
        pt.plot(ax=ax, color="#111", marker="*", markersize=90, zorder=8)
    ax.set_title("First peak-power failure pin", fontsize=7.5)
    panel_label(ax, "(a)")

    ax = axes[1]
    if focus is not None:
        parent = focus.get("parent_arc_id")
        ch0 = float(focus.chainage_start_m)
        window = seg[
            (seg.parent_arc_id.astype(str) == str(parent))
            & (seg.chainage_start_m >= ch0 - 2500)
            & (seg.chainage_start_m <= ch0 + 2500)
        ].copy()
        for ver, lab, color in [
            ("stored", "stored DEM", "#0072B2"),
            ("glo30_ma30", "MA30", "#009E73"),
            ("glo30_ma90", "MA90", "#D55E00"),
        ]:
            sub = window[window.terrain_profile_version == ver].sort_values("chainage_start_m")
            if not len(sub):
                continue
            x = sub["chainage_start_m"].to_numpy(dtype=float) / 1000.0
            y = pd.to_numeric(sub["elevation_start_m"], errors="coerce").to_numpy(dtype=float)
            ax.plot(x, y, color=color, lw=1.2, label=lab)
        ax.axvline(ch0 / 1000.0, color="#111", ls=":", lw=0.9, label="first failure")
        ax.set_xlabel("Chainage on parent arc (km)")
        ax.set_ylabel("Elevation (m)")
        ax.set_title("DEM near failure (≠ pavement)", fontsize=7.5)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(frameon=False, fontsize=5.5, loc="best")
    else:
        ax.text(0.5, 0.5, "No peak-power violation rows", ha="center", va="center")
        ax.set_axis_off()
    panel_label(ax, "(b)")

    ax = axes[2]
    if focus is not None:
        parent = focus.get("parent_arc_id")
        ch0 = float(focus.chainage_start_m)
        ver = str(focus.terrain_profile_version)
        sub = seg[
            (seg.parent_arc_id.astype(str) == str(parent))
            & (seg.terrain_profile_version == ver)
            & (seg.chainage_start_m >= ch0 - 1500)
            & (seg.chainage_start_m <= ch0 + 1500)
        ].sort_values("chainage_start_m")
        x = sub["chainage_start_m"].to_numpy(dtype=float) / 1000.0
        req = pd.to_numeric(sub["required_motor_power_kw"], errors="coerce").to_numpy(dtype=float)
        avail = (
            float(pd.to_numeric(sub["available_power_kw"], errors="coerce").dropna().iloc[0])
            if len(sub)
            else 600.0
        )
        cont = (
            float(pd.to_numeric(sub["available_continuous_power_kw"], errors="coerce").dropna().iloc[0])
            if len(sub)
            else 400.0
        )
        ax.plot(x, req, color="#0072B2", lw=1.3, label="Required")
        ax.axhline(avail, color="#D55E00", ls="--", lw=1.0, label=f"Peak {avail:.0f} kW")
        ax.axhline(cont, color="#E69F00", ls=":", lw=1.0, label=f"Cont. {cont:.0f} kW")
        peak_req = float(focus.required_motor_power_kw)
        ax.plot(ch0 / 1000.0, peak_req, "k*", ms=9, zorder=5)
        ax.set_xlabel("Chainage (km)")
        ax.set_ylabel("Motor power (kW)")
        ax.set_title(f"{ver} · fail @ {peak_req:.0f} kW", fontsize=7.5)
        ax.legend(frameon=False, fontsize=5.5, loc="best")
        ax.set_ylim(0, max(peak_req * 1.08, avail * 1.2))
        tr = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
        fx = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
        n_fix_pass = int(bool_series(fx["replay_ok"]).sum()) if "replay_ok" in fx.columns else 0
        ax.text(
            0.02,
            0.02,
            f"Reopt n={len(tr)} · fixed itinerary {n_fix_pass}/{len(fx)}",
            transform=ax.transAxes,
            fontsize=5.5,
            va="bottom",
            color="#555",
        )
    else:
        ax.text(0.5, 0.5, "No power-limit witness", ha="center")
        ax.set_axis_off()
    panel_label(ax, "(c)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f10(out: Path) -> dict:
    """Matched refrigeration / thermal sensitivity from R-T17 and THERMAL_GRID."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.5))

    # (a) cool on vs off: E_refrig_kwh_trace for matched OD/vehicle pairs
    ax = axes[0]
    cool = pd.read_csv(R17)
    cool = cool[cool["weather_id"].astype(str).str.lower() == "cool"].copy() if "weather_id" in cool.columns else cool
    # paired off/on by od+vehicle+soc
    rows = []
    if {"vehicle_key", "od_id", "soc_frac", "refrigeration_on", "E_refrig_kwh_trace"}.issubset(cool.columns):
        for keys, g in cool.groupby(["vehicle_key", "od_id", "soc_frac"]):
            off = g[g["refrigeration_on"] == False]  # noqa: E712
            on = g[g["refrigeration_on"] == True]  # noqa: E712
            if len(off) and len(on):
                rows.append(
                    {
                        "label": f"{veh_label(keys[0])}\n{keys[1].replace('_','→')}\n{int(float(keys[2])*100)}%",
                        "off": float(off.iloc[0]["E_refrig_kwh_trace"]),
                        "on": float(on.iloc[0]["E_refrig_kwh_trace"]),
                        "veh": keys[0],
                    }
                )
    y = np.arange(len(rows))
    for i, r in enumerate(rows):
        color = PAL["eactros"] if "eactros" in r["veh"] else PAL["volvo"]
        ax.plot([r["off"], r["on"]], [i, i], color=color, lw=1.5)
        ax.plot(r["off"], i, "o", color="#999", ms=6)
        ax.plot(r["on"], i, "o", color=color, ms=6)
    if rows:
        ax.set_yticks(y)
        ax.set_yticklabels([r["label"] for r in rows], fontsize=5.5)
    ax.set_xlabel("Refrigeration energy on executed trace (kWh)")
    ax.set_title("Cool: refrigeration off → on", fontsize=8)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#999", markersize=6, label="Off"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["blue"], markersize=6, label="On"),
        ],
        frameon=False,
        fontsize=6,
    )
    panel_label(ax, "(a)")

    # (b) hot charge duration off vs on from thermal grid (1 min)
    ax = axes[1]
    g = pd.read_csv(THERMAL_GRID)
    y = np.arange(len(g))
    for i, r in g.iterrows():
        color = PAL["eactros"] if "eactros" in str(r.vehicle_key) else PAL["volvo"]
        ax.plot([r.off_charge_min_phys, r.on_charge_min_phys], [i, i], color=color, lw=2.0)
        ax.plot(r.off_charge_min_phys, i, "o", color="#999", ms=7)
        ax.plot(r.on_charge_min_phys, i, "o", color=color, ms=7)
        ax.text(
            max(r.off_charge_min_phys, r.on_charge_min_phys) + 0.4,
            i,
            f"{r.off_charge_min_phys:.0f}→{r.on_charge_min_phys:.0f} min",
            va="center",
            fontsize=6.5,
        )
    ax.set_yticks(y)
    ax.set_yticklabels(
        [
            f"{veh_label(r.vehicle_key)} · {r.od_id.replace('_','→')} · {int(float(r.soc_frac)*100)}% · ts={int(r.time_step_min)} min"
            for r in g.itertuples()
        ],
        fontsize=6,
    )
    ax.set_xlabel("Physical charge duration (min)")
    ax.set_title("Hot: charge duration off → on (no feasibility reversal)", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def render_f06_f10(fig_dir: Path) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    return {
        "F06_geographic_unlocks.png": fig_f06(fig_dir / "F06_geographic_unlocks.png"),
        "F07_operational_trajectories.png": fig_f07(fig_dir / "F07_operational_trajectories.png"),
        "F08_reserve_margins.png": fig_f08(fig_dir / "F08_reserve_margins.png"),
        "F09_terrain_mechanism.png": fig_f09(fig_dir / "F09_terrain_mechanism.png"),
        "F10_refrigeration_thermal.png": fig_f10(fig_dir / "F10_refrigeration_thermal.png"),
    }
