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
    """Geographic infrastructure unlocks — sites + seven unlock missions as schematic OD links."""
    unlocks = pd.read_csv(UNLOCKS)
    cand = pd.read_csv(DT04)
    nodes = load_road_nodes()
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    city_xy = {r["name"].lower().replace("ès", "es").replace("fes", "fes"): (r.geometry.x, r.geometry.y) for _, r in cities.iterrows()}
    # map od tokens
    alias = {"casa": "casablanca", "fes": "fes", "marrakech": "marrakech", "agadir": "agadir", "tangier": "tangier", "rabat": "rabat"}

    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.0))
    plot_network_context(ax, mw_sample=1, trunk_sample=10, coastline=True, primary=False)
    cities.plot(ax=ax, color="#222", markersize=22, zorder=6, edgecolor="white", linewidth=0.4)
    annotate_cities(ax, cities, fontsize=7)

    # three added sites
    site_specs = [
        ("y_benguerir_ca", "#D55E00", "^"),
        ("y_benguerir_ac", "#0072B2", "v"),
        ("y_larache_rt", "#009E73", "s"),
    ]
    for token, color, marker in site_specs:
        # locate from unlocks / candidates
        if "benguerir" in token:
            rows = cand[cand.name_token.astype(str).str.lower() == "benguerir"]
            # CA = Casa→Agadir, AC = Agadir→Casa
            if token.endswith("_ca"):
                rows = rows[rows.travel_direction.astype(str).str.contains("Casablanca→Agadir|Casablanca", regex=True)]
                # prefer CA direction name
                rows = cand[(cand.name_token.str.lower() == "benguerir") & (cand.official_name.astype(str).str.contains("de Casablanca", case=False, na=False))]
            else:
                rows = cand[(cand.name_token.str.lower() == "benguerir") & (cand.official_name.astype(str).str.contains("de Agadir", case=False, na=False))]
        else:
            rows = cand[cand.name_token.astype(str).str.lower() == "larache"]
        rows = rows[pd.to_numeric(rows.lon, errors="coerce").notna()]
        if len(rows):
            g = gpd.GeoDataFrame(geometry=gpd.points_from_xy(rows.lon.astype(float), rows.lat.astype(float)), crs="EPSG:4326")
            g.to_crs(CRS_MOROCCO).plot(ax=ax, color=color, marker=marker, markersize=70, zorder=8, edgecolor="white", linewidth=0.5)

    # schematic OD chords for unlocks (offset so shared motorways don't hide direction)
    for i, r in unlocks.iterrows():
        o, d = str(r.od_id).split("_", 1)
        o = alias.get(o, o)
        d = alias.get(d, d)
        # city name keys in load_city_anchors
        name_map = {"casablanca": "Casablanca", "agadir": "Agadir", "marrakech": "Marrakech", "tangier": "Tangier", "rabat": "Rabat", "fes": "Fès"}
        c0 = cities[cities.name == name_map.get(o, o.title())]
        c1 = cities[cities.name == name_map.get(d, d.title())]
        if not len(c0) or not len(c1):
            continue
        x0, y0 = c0.geometry.x.iloc[0], c0.geometry.y.iloc[0]
        x1, y1 = c1.geometry.x.iloc[0], c1.geometry.y.iloc[0]
        # small perpendicular offset by index
        dx, dy = x1 - x0, y1 - y0
        L = max((dx * dx + dy * dy) ** 0.5, 1.0)
        ox, oy = -dy / L * (4000 + i * 2500), dx / L * (4000 + i * 2500)
        color = PAL["eactros"] if "eactros" in str(r.vehicle_key) else PAL["volvo"]
        ls = "-" if float(r.soc_frac) >= 0.75 else "--"
        ax.annotate(
            "",
            xy=(x1 + ox, y1 + oy),
            xytext=(x0 + ox, y0 + oy),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4, linestyle=ls, mutation_scale=10),
            zorder=5,
        )

    add_scale_bar_km(ax, 100)
    add_north_arrow(ax)
    handles = [
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#D55E00", markersize=8, label="Benguerir CA (I1+)"),
        Line2D([0], [0], marker="v", color="w", markerfacecolor="#0072B2", markersize=8, label="Benguerir AC (I3)"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#009E73", markersize=7, label="Larache RT (I2+)"),
        Line2D([0], [0], color=PAL["eactros"], lw=1.5, label="eActros unlock OD"),
        Line2D([0], [0], color=PAL["volvo"], lw=1.5, label="Volvo unlock OD"),
        Line2D([0], [0], color="#333", lw=1.2, ls="--", label="50% departure SOC"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=6, framealpha=0.92)
    attribution(ax, "Schematic OD arrows (offset); not edge-feasibility coloring")
    panel_label(ax, "(a)")
    return save_figure(fig, out, width_mm=180)


def fig_f07(out: Path) -> dict:
    """Two certified trajectories: elevation & SOC vs route distance; schedule vs time."""
    cases = [
        ("eactros_600", "casa_agadir", 0.5, "I1"),
        ("volvo_475", "casa_agadir", 0.8, "I1"),
    ]
    # Context DEM profile (shortest OD geometry); not continuous onboard telemetry.
    prof_path = FE / "figures/dataset/source_data/D-Fig5_casa_agadir_shortest_profile.csv"
    prof = pd.read_csv(prof_path) if prof_path.exists() else None

    # Do not share x across rows: distance panels ≠ elapsed-time schedule.
    fig, axes = plt.subplots(3, 2, figsize=(COL_DOUBLE_IN, 7.2), sharex=False)
    meta_notes = []
    for col, (veh, od, soc, infra) in enumerate(cases):
        row = _resolve_b3_trace(veh, od, soc, infra)
        acts, path, digest = _load_actions(str(row.trace_path))
        meta_notes.append(f"{veh} {od} s{soc} {infra} sha={digest[:12]} file={path.name}")

        # Action-boundary SOC vs executed cumulative distance (charging stationary in distance).
        dist = [0.0]
        socs = [float(soc)]
        charges = []
        waits = []
        for a in acts:
            typ = str(a.get("action_type") or "").upper()
            dk = float(a.get("cum_distance_m", dist[-1] * 1000.0) or dist[-1] * 1000.0) / 1000.0
            if typ == "DRIVE":
                dist.append(dk)
                socs.append(float(a.get("soc_after", socs[-1])))
            elif typ == "CHARGE":
                sb = float(a.get("soc_before", socs[-1]))
                sa = float(a.get("soc_after", sb))
                t0 = float(a.get("t_start_s", 0.0)) / 60.0
                t1 = float(a.get("t_end_s", t0)) / 60.0
                charges.append((dk, sb, sa, str(a.get("site") or a.get("node") or "chg"), t0, t1))
                dist.extend([dk, dk])
                socs.extend([sb, sa])
            elif typ in {"WAIT", "REST", "HOS_REST", "PAD"}:
                t0 = float(a.get("t_start_s", 0.0)) / 60.0
                t1 = float(a.get("t_end_s", t0)) / 60.0
                waits.append((t0, t1, typ))

        route_km = max(dist) if dist else 1.0
        color = PAL["eactros"] if "eactros" in veh else PAL["volvo"]

        # (a/b) elevation vs distance (DEM context aligned to OD geometry)
        ax_e = axes[0, col]
        if prof is not None:
            ax_e.fill_between(prof["distance_km"], prof["elevation_m"], color="#d9e8f5", zorder=1)
            ax_e.plot(prof["distance_km"], prof["elevation_m"], color="#1f4e79", lw=0.9, zorder=2)
            ax_e.set_xlim(0, max(float(prof["distance_km"].max()), route_km) * 1.02)
        else:
            ax_e.set_xlim(0, route_km * 1.02)
        for dk, *_rest in charges:
            ax_e.axvline(dk, color="#E69F00", ls=":", lw=0.8, alpha=0.8)
        ax_e.set_ylabel("Elevation (m)")
        ax_e.set_title(f"{veh_label(veh)} · {_od_city(od)} · dep. SOC {int(soc*100)}% · {infra}", fontsize=7.5)
        panel_label(ax_e, "(a)" if col == 0 else "(b)")

        # (c/d) SOC vs executed distance — discrete action boundaries only
        ax_s = axes[1, col]
        ax_s.plot(dist, socs, color=color, lw=1.4, marker="o", ms=2.5, label="Action-boundary SOC")
        ax_s.axhline(RESERVE_FRAC, color=PAL["orange"], ls="--", lw=0.9)
        ax_s.text(
            0.98,
            RESERVE_FRAC + 0.02,
            "reserve",
            transform=ax_s.get_yaxis_transform(),
            ha="right",
            fontsize=6,
            color=PAL["orange"],
        )
        for dk, sb, sa, site, _t0, _t1 in charges:
            ax_s.plot([dk, dk], [sb, sa], color="#666", lw=1.4, zorder=4)
            ax_s.plot(dk, sa, "o", mfc="white", mec=PAL["orange"], ms=5, zorder=5)
            ax_s.text(dk, min(sa + 0.04, 1.0), site.replace("_", " "), fontsize=5.5, ha="center")
        # Minimum SOC at first matching action-boundary observation
        min_soc = float(row["panel_min_soc"]) if "panel_min_soc" in row.index and pd.notna(row.get("panel_min_soc")) else float(min(socs))
        arr = np.asarray(socs, dtype=float)
        idx = int(np.argmin(arr))
        ax_s.plot(dist[idx], socs[idx], marker="v", color="#111", ms=6, zorder=6)
        ax_s.text(dist[idx], max(socs[idx] - 0.06, 0.02), f"min {min_soc * 100:.1f}%", fontsize=5.5, ha="center")
        ax_s.set_ylim(0, 1.05)
        ax_s.set_xlim(0, route_km * 1.02)
        ax_s.set_ylabel("SOC (−)")
        ax_s.set_xlabel("Executed route distance (km)")
        panel_label(ax_s, "(c)" if col == 0 else "(d)")

        # (e/f) elapsed-time schedule (charging has duration; distance unchanged)
        ax_t = axes[2, col]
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
        panel_label(ax_t, "(e)" if col == 0 else "(f)")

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
    """Terrain mechanism: corridor location, DEM elevation, power-limit first failure, matched counts."""
    seg = pd.read_csv(CLOSE / "phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv", low_memory=False)
    viol = seg[seg["violation_type"].astype(str) == "peak_motor_power_exceeded"].copy()
    # Prefer Casablanca→Agadir MA30 first-failure witness (authoritative peak-power exceedance).
    prefer = viol[(viol.od_id == "casa_agadir") & (viol.terrain_profile_version == "glo30_ma30")]
    focus = prefer.iloc[0] if len(prefer) else (viol.iloc[0] if len(viol) else None)

    fig, axes = plt.subplots(2, 2, figsize=(COL_DOUBLE_IN, 5.8))

    # (a) map of corridor + first-failure location if coordinates exist
    ax = axes[0, 0]
    plot_network_context(ax, mw_sample=1, trunk_sample=12, coastline=True)
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    if len(cities):
        cities.plot(ax=ax, color="#222", markersize=14, zorder=5)
    paths = pd.read_csv(MR / "path_alternatives.csv")
    nodes = load_road_nodes()
    ref = paths[(paths.od_id == "casa_agadir") & (paths.method.astype(str).str.contains("shortest", case=False, na=False))]
    if len(ref):
        ls = path_nodes_to_line(nodes, parse_node_path(ref.iloc[0]["node_path_json"]))
        if ls is not None:
            gdf = gpd.GeoDataFrame(geometry=[ls], crs="EPSG:4326").to_crs(CRS_MOROCCO)
            if len(gdf) and not gdf.empty:
                gdf.plot(ax=ax, color=PAL["vermillion"], linewidth=1.6, zorder=6)
    if focus is not None and pd.notna(focus.get("lon_start")) and pd.notna(focus.get("lat_start")):
        pt = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy([float(focus.lon_start)], [float(focus.lat_start)]),
            crs="EPSG:4326",
        ).to_crs(CRS_MOROCCO)
        pt.plot(ax=ax, color="#111", marker="*", markersize=80, zorder=8)
    ax.set_title("Casablanca–Agadir corridor", fontsize=7.5)
    panel_label(ax, "(a)")

    # (b) elevation for critical parent window — stored / MA30 / MA90 on common chainage
    ax = axes[0, 1]
    if focus is not None:
        parent = focus.get("parent_arc_id")
        ch0 = float(focus.chainage_start_m)
        window = seg[
            (seg.parent_arc_id.astype(str) == str(parent))
            & (seg.chainage_start_m >= ch0 - 2500)
            & (seg.chainage_start_m <= ch0 + 2500)
        ].copy()
        # Do not truncate with .head before grouping by terrain treatment.
        for ver, lab, color in [
            ("stored", "stored DEM", "#0072B2"),
            ("glo30_ma30", "MA30 window", "#009E73"),
            ("glo30_ma90", "MA90 window", "#D55E00"),
        ]:
            sub = window[window.terrain_profile_version == ver].sort_values("chainage_start_m")
            if not len(sub):
                continue
            x = sub["chainage_start_m"].to_numpy(dtype=float) / 1000.0
            y = pd.to_numeric(sub["elevation_start_m"], errors="coerce").to_numpy(dtype=float)
            ax.plot(x, y, color=color, lw=1.1, label=lab)
        ax.axvline(ch0 / 1000.0, color="#111", ls=":", lw=0.9, label="first peak-power failure")
        ax.set_xlabel("Chainage on critical parent arc (km)")
        ax.set_ylabel("Elevation (m)")
        ax.set_title("DEM elevation near first failure (not pavement survey)", fontsize=7)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(frameon=False, fontsize=5.5, loc="best")
    else:
        ax.text(0.5, 0.5, "No peak-power violation rows", ha="center", va="center")
        ax.set_axis_off()
    panel_label(ax, "(b)")

    # (c) required motor power vs available peak/continuous near first failure
    ax = axes[1, 0]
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
        avail = float(pd.to_numeric(sub["available_power_kw"], errors="coerce").dropna().iloc[0]) if len(sub) else 600.0
        cont = float(pd.to_numeric(sub["available_continuous_power_kw"], errors="coerce").dropna().iloc[0]) if len(sub) else 400.0
        ax.plot(x, req, color="#0072B2", lw=1.2, label="Required motor power")
        ax.axhline(avail, color="#D55E00", ls="--", lw=1.0, label=f"Peak limit {avail:.0f} kW")
        ax.axhline(cont, color="#E69F00", ls=":", lw=1.0, label=f"Continuous {cont:.0f} kW")
        peak_req = float(focus.required_motor_power_kw)
        ax.plot(ch0 / 1000.0, peak_req, "k*", ms=9, zorder=5)
        ax.set_xlabel("Chainage (km)")
        ax.set_ylabel("Motor power (kW)")
        ax.set_title(f"{ver} · first failure {peak_req:.0f} kW", fontsize=7)
        ax.legend(frameon=False, fontsize=5.5, loc="best")
        ax.set_ylim(0, max(peak_req * 1.08, avail * 1.2))
    else:
        ax.text(0.5, 0.5, "No power-limit witness", ha="center")
        ax.set_axis_off()
    panel_label(ax, "(c)")

    # (d) matched robustness counts — separate denominators (20 / 16 / 18)
    ax = axes[1, 1]
    tr = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
    c4b = pd.read_csv(CLOSE / "phase_c/c4/C4_STORED_MA30_MA90_MATCHED.csv")
    fx = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    vc = tr["outcome_cell"].astype(str).value_counts()
    order = [k for k in ["both_served", "ma90_only", "ma30_only", "neither"] if k in vc.index]
    order += [k for k in vc.index if k not in order]
    vals = [int(vc[k]) for k in order]
    ax.barh(range(len(order)), vals, color="#0072B2")
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order, fontsize=7)
    for i, v in enumerate(vals):
        ax.text(v + 0.1, i, str(v), va="center", fontsize=7)
    ax.set_xlabel("Matched reoptimization keys")
    n3 = int(c4b["fully_matched_three_profile"].astype(bool).sum()) if "fully_matched_three_profile" in c4b.columns else len(c4b)
    n_fix_pass = int(bool_series(fx["replay_ok"]).sum()) if "replay_ok" in fx.columns else 0
    n_fix = len(fx)
    ax.set_title(
        f"MA30/MA90 reopt n={len(tr)}\n"
        f"Three-profile matched n={n3} · Fixed itinerary {n_fix_pass}/{n_fix} pass",
        fontsize=7,
    )
    ax.set_xlim(0, max(vals) * 1.25 if vals else 1)
    panel_label(ax, "(d)")
    fig.subplots_adjust(hspace=0.35, wspace=0.28)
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
