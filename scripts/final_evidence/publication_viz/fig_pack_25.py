"""Publication pack: 25 figures, max 2 panels each.

Rules enforced here:
- real Carto/OSM basemap on national/local maps
- no under-map footer text, no north arrow
- no vehicle-architecture schematics
- ≤2 subplots per figure
"""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from shapely.geometry import box

from .access_geom import benguerir_ca_ac_rows, candidate_access_geoms, to_plot_gdf
from .fig_f01_f05 import first_served_matrix
from .fig_f06_f10 import _load_actions, _od_city, _resolve_b3_trace
from .geo import (
    CRS_MOROCCO,
    add_scale_bar_km,
    annotate_cities,
    draw_basemap,
    load_city_anchors,
    path_nodes_to_line,
    plot_network_context,
    plot_study_corridors,
    plot_study_locator_inset,
    _edge_gdf_cached,
)
from .io_utils import bool_series, load_road_nodes, parse_node_path
from .paths import (
    CLOSE,
    DEM_PROFILE_CASA_AGADIR,
    DEM_PROFILE_RABAT_FES,
    DT02,
    DT03,
    DT04,
    FC,
    HEADLINE_ODS,
    I_ORDER,
    MARGINS,
    MR,
    OUJDA_ODS,
    PANEL_RECIPROCAL,
    PHYS_KEY_COLS,
    R17,
    R28C,
    RESERVE_FRAC,
    THERMAL_GRID,
    UNLOCKS,
)
from .style import COL_DOUBLE_IN, COL_SINGLE_IN, PAL, panel_label, save_figure, veh_label
from .verify import unlock_margins_pp


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _od_label(od: str) -> str:
    names = {
        "casa": "Casablanca",
        "agadir": "Agadir",
        "marrakech": "Marrakech",
        "tangier": "Tangier",
        "rabat": "Rabat",
        "fes": "Fès",
        "oujda": "Oujda",
    }
    parts = str(od).split("_")
    if len(parts) == 2:
        return f"{names.get(parts[0], parts[0])} → {names.get(parts[1], parts[1])}"
    return od.replace("_", " ")


def _clean_map_ax(ax) -> None:
    ax.set_axis_off()
    ax.set_xlabel("")
    ax.set_ylabel("")


def _site_markers(ax, cand: pd.DataFrame) -> tuple:
    ca, ac = benguerir_ca_ac_rows(cand)
    retained = cand[cand["retained_in_headline_candidate_pool"] == True].copy()  # noqa: E712
    retained = retained[pd.to_numeric(retained["lon"], errors="coerce").notna()]
    lara = cand[
        (cand["name_token"].astype(str).str.lower() == "larache")
        & pd.to_numeric(cand["lon"], errors="coerce").notna()
    ]
    special = set()
    for row in (ca, ac):
        if row is not None and pd.notna(row.get("lon")):
            special.add(round(float(row.lon), 5))
    if len(lara):
        special.update(round(float(x), 5) for x in lara.lon.astype(float))
    other = retained[~retained.lon.astype(float).round(5).isin(special)]
    if len(other):
        g = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy(other.lon.astype(float), other.lat.astype(float)),
            crs="EPSG:4326",
        )
        g.to_crs(CRS_MOROCCO).plot(
            ax=ax, color="#666666", marker="o", markersize=26, zorder=7, edgecolor="white", linewidth=0.35
        )
    for row, marker, color in [(ca, "^", "#D55E00"), (ac, "v", "#0072B2")]:
        if row is not None and pd.notna(row.get("lon")):
            g = gpd.GeoDataFrame(
                geometry=gpd.points_from_xy([float(row.lon)], [float(row.lat)]), crs="EPSG:4326"
            )
            g.to_crs(CRS_MOROCCO).plot(
                ax=ax, color=color, marker=marker, markersize=70, zorder=8, edgecolor="white", linewidth=0.5
            )
    if len(lara):
        g = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy(lara.lon.astype(float), lara.lat.astype(float)), crs="EPSG:4326"
        )
        g.to_crs(CRS_MOROCCO).plot(
            ax=ax, color="#009E73", marker="s", markersize=45, zorder=8, edgecolor="white", linewidth=0.4
        )
    return ca, ac, lara


def _access_panel(ax, row, title: str, color: str, lab: str) -> None:
    if row is None or pd.isna(row.get("lon")):
        ax.set_axis_off()
        return
    nodes = load_road_nodes()
    lon, lat = float(row.lon), float(row.lat)
    pad = 0.014
    bbox = box(lon - pad, lat - pad * 1.2, lon + pad, lat + pad * 1.2)
    clip = gpd.GeoDataFrame(geometry=[bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO)
    xmin, ymin, xmax, ymax = clip.total_bounds
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal", adjustable="box")
    draw_basemap(ax, provider="esri_street", zoom="auto")
    mw = _edge_gdf_cached("motorway", 1).to_crs(CRS_MOROCCO)
    clipped = gpd.clip(mw, clip)
    if clipped is not None and len(clipped) and not clipped.empty:
        clipped.plot(ax=ax, color="#ffffff", linewidth=4.2, zorder=2)
        clipped.plot(ax=ax, color="#1f4e79", linewidth=2.4, zorder=3)
    try:
        links = _edge_gdf_cached("motorway_link", 1).to_crs(CRS_MOROCCO)
        clipped_l = gpd.clip(links, clip)
        if clipped_l is not None and len(clipped_l) and not clipped_l.empty:
            clipped_l.plot(ax=ax, color="#5a7385", linewidth=1.3, zorder=3)
    except Exception:  # noqa: BLE001
        pass
    geoms = candidate_access_geoms(row, nodes)
    if geoms["entrance"] is not None:
        eg = to_plot_gdf(geoms["entrance"])
        if len(eg) and not eg.empty:
            eg.plot(ax=ax, color="#E69F00", linewidth=3.6, zorder=5)
    if geoms["exit"] is not None:
        xg = to_plot_gdf(geoms["exit"])
        if len(xg) and not xg.empty:
            xg.plot(ax=ax, color="#56B4E9", linewidth=3.2, linestyle="--", zorder=5)
    if geoms["site"] is not None:
        sg = to_plot_gdf(geoms["site"])
        if len(sg) and not sg.empty:
            sg.plot(ax=ax, color=color, marker="^", markersize=120, zorder=7, edgecolor="white", linewidth=0.7)
    _clean_map_ax(ax)
    ax.set_title(title, fontsize=8, pad=4)
    add_scale_bar_km(ax, 0.5, y_frac=0.08)
    if lab:
        panel_label(ax, lab)


def _soc_panel(ax, veh: str, od: str, soc: float, infra: str, lab: str) -> None:
    row = _resolve_b3_trace(veh, od, soc, infra)
    acts, _, _ = _load_actions(str(row.trace_path))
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
            site = str(a.get("site") or a.get("node") or "chg").replace("_", " ")
            charges.append((dk, sb, sa, site))
            dist.extend([dk, dk])
            socs.extend([sb, sa])
    route_km = max(dist) if dist else 1.0
    color = PAL["eactros"] if "eactros" in veh else PAL["volvo"]
    prof = pd.read_csv(DEM_PROFILE_CASA_AGADIR) if DEM_PROFILE_CASA_AGADIR.exists() else None
    if prof is not None:
        ax_e = ax.twinx()
        ax_e.fill_between(prof["distance_km"], prof["elevation_m"], color="#d9e8f5", alpha=0.55, zorder=1)
        ax_e.plot(prof["distance_km"], prof["elevation_m"], color="#9bb4c9", lw=0.7, zorder=2)
        ax_e.set_ylabel("Elevation (m)", color="#7a8690", fontsize=7)
        ax_e.tick_params(axis="y", labelsize=6, colors="#7a8690")
        ax_e.set_ylim(0, max(float(prof["elevation_m"].max()) * 1.4, 1))
    soc_pct = [s * 100.0 for s in socs]
    ax.plot(dist, soc_pct, color=color, lw=1.7, marker="o", ms=2.6, zorder=5)
    ax.axhline(RESERVE_FRAC * 100.0, color=PAL["orange"], ls="--", lw=0.9, zorder=4)
    ax.text(route_km * 0.98, RESERVE_FRAC * 100.0 + 3.0, "reserve", ha="right", fontsize=6, color=PAL["orange"])
    for dk, sb, sa, site in charges:
        ax.plot([dk, dk], [sb * 100.0, sa * 100.0], color="#555", lw=1.5, zorder=5)
        ax.plot(dk, sa * 100.0, "o", mfc="white", mec=PAL["orange"], ms=5.5, zorder=6)
        ax.annotate(
            site,
            (dk, sa * 100.0),
            xytext=(0, 8),
            textcoords="offset points",
            fontsize=5.5,
            ha="center",
            color="#333",
        )
    idx = int(np.argmin(np.asarray(socs, dtype=float)))
    min_soc = (
        float(row["panel_min_soc"])
        if "panel_min_soc" in row.index and pd.notna(row.get("panel_min_soc"))
        else float(socs[idx])
    )
    ax.plot(dist[idx], socs[idx] * 100.0, marker="v", color="#111", ms=6, zorder=7)
    ax.annotate(
        f"min {min_soc * 100:.1f}%",
        (dist[idx], socs[idx] * 100.0),
        xytext=(0, -12),
        textcoords="offset points",
        fontsize=5.5,
        ha="center",
    )
    ax.set_ylim(0, 108)
    ax.set_xlim(0, route_km * 1.02)
    ax.set_ylabel("SOC (%)")
    ax.set_xlabel("Executed route distance (km)")
    ax.set_title(f"{veh_label(veh)} · {_od_city(od)} · dep. {int(soc * 100)}% · {infra}", fontsize=8)
    if lab:
        panel_label(ax, lab)


def _schedule_panel(ax, veh: str, od: str, soc: float, infra: str, lab: str) -> None:
    row = _resolve_b3_trace(veh, od, soc, infra)
    acts, _, _ = _load_actions(str(row.trace_path))
    t_end = 0.0
    for a in acts:
        typ = str(a.get("action_type") or "").upper()
        t0 = float(a.get("t_start_s", 0.0)) / 60.0
        t1 = float(a.get("t_end_s", t0)) / 60.0
        c = "#0072B2" if typ == "DRIVE" else ("#E69F00" if typ == "CHARGE" else "#999999")
        ax.barh(0, max(t1 - t0, 0.0), left=t0, height=0.5, color=c, edgecolor="white", linewidth=0.25)
        t_end = max(t_end, t1)
    ax.set_yticks([])
    ax.set_xlabel("Elapsed time (min)")
    ax.set_xlim(0, max(t_end * 1.05, 1))
    ax.set_title(f"{veh_label(veh)} schedule", fontsize=8)
    ax.legend(
        handles=[
            Line2D([0], [0], color="#0072B2", lw=6, label="Driving"),
            Line2D([0], [0], color="#E69F00", lw=6, label="Charging"),
            Line2D([0], [0], color="#999999", lw=6, label="Wait / other"),
        ],
        loc="upper right",
        fontsize=6,
        frameon=False,
    )
    panel_label(ax, lab)


def _matrix_panel(ax, panel: pd.DataFrame, scen: str, lab: str) -> None:
    cmap = {"I0": "#009E73", "I1": "#56B4E9", "I2": "#0072B2", "I3": "#CC79A7", "—": "#f0f0f0"}
    mat, _ = first_served_matrix(panel, scen)
    n_r, n_c = mat.shape
    for i in range(n_r):
        for j in range(n_c):
            val = mat.iloc[i, j]
            ax.add_patch(
                plt.Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=cmap.get(val, "#ddd"), edgecolor="white", lw=0.8)
            )
            ax.text(
                j,
                i,
                val,
                ha="center",
                va="center",
                fontsize=7,
                fontweight="medium",
                color="#111" if val != "—" else "#888",
            )
    ax.set_xticks(range(n_c))
    ax.set_xticklabels(mat.columns, fontsize=8)
    ax.set_yticks(range(n_r))
    ax.set_yticklabels(mat.index, fontsize=6.5)
    ax.set_xlim(-0.5, n_c - 0.5)
    ax.set_ylim(n_r - 0.5, -0.5)
    ax.set_title("Common 80% SOC" if "common" in scen else "Mixed stressed policy", fontsize=8)
    if lab:
        panel_label(ax, lab)


# ---------------------------------------------------------------------------
# F01–F12
# ---------------------------------------------------------------------------

def fig_f01(out: Path) -> dict:
    cand = pd.read_csv(DT04)
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.6))
    plot_network_context(
        ax,
        trunk_sample=4,
        coastline=True,
        primary=False,
        motorway=False,
        include_motorway_links=False,
        overlay_study_corridors=True,
        fit_to="corridors",
        real_tiles=True,
        tile_provider="esri",
    )
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    if len(cities):
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
        ax.set_xlim(min(xmin, cities.geometry.x.min() - 40000), max(xmax, cities.geometry.x.max() + 40000))
        ax.set_ylim(min(ymin, cities.geometry.y.min() - 40000), max(ymax, cities.geometry.y.max() + 40000))
        # Re-apply tiles after extent change so labels match the frame.
        draw_basemap(ax, provider="esri")
        plot_study_corridors(ax, HEADLINE_ODS, color="#1f4e79", linewidth=2.2, zorder=5)
    main_c = cities[cities.name != "Oujda"]
    oujda_c = cities[cities.name == "Oujda"]
    if len(main_c):
        main_c.plot(ax=ax, color="#111", markersize=28, zorder=6, edgecolor="white", linewidth=0.5)
    if len(oujda_c):
        oujda_c.plot(ax=ax, color=PAL["grey"], markersize=16, zorder=6, edgecolor="white", linewidth=0.4)
    annotate_cities(ax, cities, fontsize=7.5)
    _site_markers(ax, cand)
    if len(oujda_c):
        ax.annotate(
            "4 Oujda ODs excluded",
            (oujda_c.geometry.x.iloc[0], oujda_c.geometry.y.iloc[0]),
            xytext=(-12, 16),
            textcoords="offset points",
            fontsize=6,
            color="#444",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#ccc", alpha=0.92),
        )
    add_scale_bar_km(ax, 100)
    ax.legend(
        handles=[
            Line2D([0], [0], color="#1f4e79", lw=2.4, label="Study corridors (14 ODs)"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#666", markersize=6, label="Retained candidate"),
            Line2D([0], [0], marker="^", color="w", markerfacecolor="#D55E00", markersize=8, label="Benguerir CA"),
            Line2D([0], [0], marker="v", color="w", markerfacecolor="#0072B2", markersize=8, label="Benguerir AC"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor="#009E73", markersize=7, label="Larache RT"),
        ],
        loc="lower right",
        fontsize=6.5,
        framealpha=0.95,
    )
    _clean_map_ax(ax)
    plot_study_locator_inset(fig, ax, rect=(0.08, 0.70, 0.15, 0.22))
    return save_figure(fig, out, width_mm=180)


def fig_f02(out: Path) -> dict:
    """Directional candidates by access status on real basemap."""
    cand = pd.read_csv(DT04)
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.4))
    plot_network_context(
        ax,
        trunk_sample=5,
        motorway=False,
        overlay_study_corridors=True,
        fit_to="corridors",
        real_tiles=True,
        tile_provider="esri",
    )
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    if len(cities):
        cities.plot(ax=ax, color="#111", markersize=18, zorder=6, edgecolor="white", linewidth=0.35)
        annotate_cities(ax, cities, fontsize=7)
    status_style = {
        "entrance_and_exit": ("o", "#009E73", 32),
        "entrance_only": ("s", "#E69F00", 28),
        "exit_only": ("D", "#56B4E9", 28),
        "none": ("x", "#999999", 22),
    }
    sub = cand[pd.to_numeric(cand["lon"], errors="coerce").notna()].copy()
    for st, (mk, col, ms) in status_style.items():
        hit = sub[sub["directed_access_status"].astype(str) == st]
        if not len(hit):
            continue
        g = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy(hit.lon.astype(float), hit.lat.astype(float)), crs="EPSG:4326"
        )
        g.to_crs(CRS_MOROCCO).plot(ax=ax, marker=mk, color=col, markersize=ms, zorder=7, edgecolor="white", linewidth=0.3)
    add_scale_bar_km(ax, 100)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#009E73", markersize=7, label="Entrance + exit"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor="#E69F00", markersize=7, label="Entrance only"),
            Line2D([0], [0], marker="D", color="w", markerfacecolor="#56B4E9", markersize=7, label="Exit only"),
            Line2D([0], [0], marker="x", color="#999", markersize=7, label="No directed access"),
        ],
        loc="lower right",
        fontsize=6.5,
        framealpha=0.95,
    )
    _clean_map_ax(ax)
    return save_figure(fig, out, width_mm=180)


def fig_f03(out: Path) -> dict:
    cand = pd.read_csv(DT04)
    ca, _ = benguerir_ca_ac_rows(cand)
    fig, ax = plt.subplots(figsize=(COL_SINGLE_IN * 1.35, 4.2))
    _access_panel(ax, ca, "Benguerir CA — Casa→Agadir", "#D55E00", "")
    ax.legend(
        handles=[
            Line2D([0], [0], color="#1f4e79", lw=2.2, label="Motorway"),
            Line2D([0], [0], color="#E69F00", lw=2.5, label="Entrance"),
            Line2D([0], [0], color="#56B4E9", lw=2.2, ls="--", label="Exit"),
        ],
        loc="upper right",
        fontsize=6,
        frameon=True,
        framealpha=0.95,
    )
    fig.tight_layout()
    return save_figure(fig, out, width_mm=110)


def fig_f04(out: Path) -> dict:
    cand = pd.read_csv(DT04)
    _, ac = benguerir_ca_ac_rows(cand)
    fig, ax = plt.subplots(figsize=(COL_SINGLE_IN * 1.35, 4.2))
    _access_panel(ax, ac, "Benguerir AC — Agadir→Casa", "#0072B2", "")
    ax.legend(
        handles=[
            Line2D([0], [0], color="#1f4e79", lw=2.2, label="Motorway"),
            Line2D([0], [0], color="#E69F00", lw=2.5, label="Entrance"),
            Line2D([0], [0], color="#56B4E9", lw=2.2, ls="--", label="Exit"),
        ],
        loc="upper right",
        fontsize=6,
        frameon=True,
        framealpha=0.95,
    )
    fig.tight_layout()
    return save_figure(fig, out, width_mm=110)


def fig_f05(out: Path) -> dict:
    inv = pd.read_csv(DT03).copy()
    inv["excluded"] = inv["od_id"].astype(str).isin(OUJDA_ODS)
    inv = pd.concat(
        [inv[~inv.excluded].sort_values("length_m_shortest"), inv[inv.excluded].sort_values("length_m_shortest")],
        ignore_index=True,
    )
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 4.8))
    short = inv["length_m_shortest"].astype(float) / 1000.0
    long = inv["length_m_longest"].astype(float) / 1000.0
    for i in range(len(inv)):
        c = PAL["grey"] if inv.iloc[i]["excluded"] else "#1f4e79"
        ax.plot([short.iloc[i], long.iloc[i]], [i, i], color=c, lw=2.0)
        ax.plot(short.iloc[i], i, "o", color=PAL["green"], ms=5)
        ax.plot(long.iloc[i], i, "s", color=PAL["orange"], ms=4.5)
    ax.set_yticks(range(len(inv)))
    ax.set_yticklabels(inv["od_id"].astype(str).str.replace("_", " → "), fontsize=6.5)
    ax.set_xlabel("Route length (km)")
    ax.axhline(len(inv[~inv.excluded]) - 0.5, color="#ccc", ls="--", lw=0.8)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["green"], markersize=6, label="Shortest"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor=PAL["orange"], markersize=6, label="Longest alt."),
        ],
        frameon=False,
        fontsize=7,
        loc="lower right",
    )
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f06(out: Path) -> dict:
    stats = pd.read_csv(DT02)
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.7, 3.5))
    order = ["motorway_only", "expanded_motorway_trunk_primary", "decision_graph"]
    labels = ["Motorway", "Expanded", "Decision"]
    sub = stats.set_index("network").reindex(order)
    x = np.arange(3)
    w = 0.35
    nodes_k = sub["n_nodes"].astype(float).to_numpy()
    edges_k = sub["n_edges"].astype(float).to_numpy()
    ax.bar(x - w / 2, nodes_k, width=w, color=PAL["blue"], label="Nodes", log=True)
    ax.bar(x + w / 2, edges_k, width=w, color=PAL["orange"], label="Arcs", log=True)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Count (log scale)")
    for i in range(3):
        ax.text(i - w / 2, nodes_k[i] * 1.18, f"{int(nodes_k[i]):,}", ha="center", fontsize=6.5, color=PAL["blue"])
        ax.text(i + w / 2, edges_k[i] * 1.18, f"{int(edges_k[i]):,}", ha="center", fontsize=6.5, color=PAL["orange"])
    ax.legend(frameon=False, fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=120)


def fig_f07(out: Path) -> dict:
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.2))
    for ax, path, title, lab in [
        (axes[0], DEM_PROFILE_CASA_AGADIR, "Casablanca → Agadir", "(a)"),
        (axes[1], DEM_PROFILE_RABAT_FES, "Rabat → Fès", "(b)"),
    ]:
        if path.exists():
            p = pd.read_csv(path)
            ax.fill_between(p["distance_km"], p["elevation_m"], color="#cfe2f3")
            ax.plot(p["distance_km"], p["elevation_m"], color="#1f4e79", lw=1.0)
        ax.set_xlabel("Distance (km)")
        ax.set_ylabel("Elevation (m)")
        ax.set_title(title, fontsize=8)
        panel_label(ax, lab)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f08(out: Path) -> dict:
    """CCS research taper envelopes (relative power vs SOC)."""
    fig, ax = plt.subplots(figsize=(COL_SINGLE_IN * 1.4, 3.2))
    soc = np.linspace(0, 1, 80)
    e_taper = np.where(soc < 0.8, 1.0, np.maximum(0.15, 1.0 - 2.5 * (soc - 0.8)))
    v_taper = np.where(soc < 0.8, 1.0, np.maximum(0.2, 1.0 - 2.0 * (soc - 0.8)))
    ax.plot(soc * 100, e_taper, color=PAL["eactros"], lw=2.0, label="eActros CCS envelope")
    ax.plot(soc * 100, v_taper, color=PAL["volvo"], lw=2.0, ls="--", label="Volvo CCS envelope")
    ax.axvline(80, color="#bbb", ls=":", lw=0.9)
    ax.set_xlabel("SOC (%)")
    ax.set_ylabel("Relative charge power (−)")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1.15)
    ax.legend(frameon=False, fontsize=7)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=110)


def fig_f09(out: Path) -> dict:
    """I0–I3 infrastructure ladder (sites entering at each rung)."""
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.85, 2.8))
    rungs = ["I0", "I1", "I2", "I3"]
    sites = ["None", "+ Benguerir CA", "+ Larache RT", "+ Benguerir AC"]
    colors = ["#bbbbbb", "#D55E00", "#009E73", "#0072B2"]
    y = np.arange(len(rungs))[::-1]
    ax.barh(y, [1, 1, 1, 1], color=colors, height=0.55, edgecolor="white")
    for yi, r, s in zip(y, rungs, sites):
        ax.text(0.5, yi, f"{r}:  {s}", ha="center", va="center", fontsize=9, fontweight="medium", color="#111")
    ax.set_xlim(0, 1)
    ax.set_yticks([])
    ax.set_xticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_title("Infrastructure ladder used in the 224-row panel", fontsize=9)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=150)


def fig_f10(out: Path, panel: pd.DataFrame) -> dict:
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.2), sharey=True)
    markers = {"eactros_600": "o", "volvo_475": "s"}
    xs = list(range(len(I_ORDER)))
    for ax, scen, lab in zip(axes, ["common_soc_80", "stressed_mixed"], ["(a)", "(b)"]):
        sub = panel[panel["soc_scenario"] == scen]
        for veh in sorted(sub["vehicle_key"].unique()):
            ys = []
            for infra in I_ORDER:
                hit = sub[(sub.vehicle_key == veh) & (sub.infra_tag == infra)]
                n = int(hit.loc[bool_series(hit["operationally_served"]), "od_id"].nunique()) if len(hit) else 0
                ys.append(n)
            color = PAL["eactros"] if "eactros" in veh else PAL["volvo"]
            ax.plot(xs, ys, marker=markers[veh], color=color, lw=1.8, ms=7, label=veh_label(veh))
            for x, y in zip(xs, ys):
                ax.text(float(x), float(y) + 0.28, str(int(y)), ha="center", va="bottom", fontsize=7, color=color)
        ax.set_xticks(xs)
        ax.set_xticklabels(I_ORDER)
        ax.set_ylim(0, 15.5)
        ax.set_ylabel("Served ODs / 14")
        ax.set_title("Common 80% SOC" if "common" in scen else "Mixed stressed", fontsize=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=False, fontsize=7, loc="lower right")
        panel_label(ax, lab)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f11(out: Path, panel: pd.DataFrame) -> dict:
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.72, 5.0))
    _matrix_panel(ax, panel, "common_soc_80", "")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=130)


def fig_f12(out: Path, panel: pd.DataFrame) -> dict:
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.72, 5.0))
    _matrix_panel(ax, panel, "stressed_mixed", "")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=130)


# ---------------------------------------------------------------------------
# F13–F25
# ---------------------------------------------------------------------------

def fig_f13(out: Path) -> dict:
    from .geo import od_route_line

    unlocks = pd.read_csv(UNLOCKS)
    cand = pd.read_csv(DT04)
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.2))
    plot_network_context(
        ax,
        trunk_sample=4,
        motorway=False,
        overlay_study_corridors=False,
        fit_to="corridors",
        real_tiles=True,
        tile_provider="esri",
    )
    base = plot_study_corridors(ax, HEADLINE_ODS, color="#8a949c", linewidth=1.6, zorder=4, casing=True)
    if base is not None and len(base):
        xmin, ymin, xmax, ymax = base.total_bounds
        pad = 45000.0
        ax.set_xlim(xmin - pad, xmax + pad)
        ax.set_ylim(ymin - pad, ymax + pad)
        draw_basemap(ax, provider="esri")
        plot_study_corridors(ax, HEADLINE_ODS, color="#8a949c", linewidth=1.6, zorder=4, casing=True)
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    if len(cities):
        cities.plot(ax=ax, color="#111", markersize=20, zorder=6, edgecolor="white", linewidth=0.35)
        annotate_cities(ax, cities, fontsize=7)
    _site_markers(ax, cand)
    for _, r in unlocks.iterrows():
        line = od_route_line(str(r.od_id))
        if line is None:
            continue
        plot_g = gpd.GeoDataFrame(geometry=[line], crs="EPSG:4326").to_crs(CRS_MOROCCO)
        is_e = "eactros" in str(r.vehicle_key)
        color = PAL["eactros"] if is_e else PAL["volvo"]
        ls = "-" if float(r.soc_frac) >= 0.75 else (0, (2.5, 1.4))
        lw = 2.4 if is_e else 1.7
        plot_g.plot(ax=ax, color=color, linewidth=lw, linestyle=ls, zorder=5, alpha=0.9)
    add_scale_bar_km(ax, 100)
    ax.legend(
        handles=[
            Line2D([0], [0], color=PAL["eactros"], lw=2.2, label="eActros unlock"),
            Line2D([0], [0], color=PAL["volvo"], lw=1.8, label="Volvo unlock"),
            Line2D([0], [0], color="#333", lw=1.2, ls="--", label="50% departure SOC"),
            Line2D([0], [0], marker="^", color="w", markerfacecolor="#D55E00", markersize=8, label="Benguerir CA"),
            Line2D([0], [0], marker="v", color="w", markerfacecolor="#0072B2", markersize=8, label="Benguerir AC"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor="#009E73", markersize=7, label="Larache"),
        ],
        loc="lower right",
        fontsize=6,
        framealpha=0.95,
    )
    _clean_map_ax(ax)
    return save_figure(fig, out, width_mm=180)


def fig_f14(out: Path) -> dict:
    """Unlock mechanism: pred → succ with charged node and margin."""
    unlocks = pd.read_csv(UNLOCKS)
    unlocks = unlocks.copy()
    unlocks["margin_pp"] = unlock_margins_pp(unlocks)
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 4.2))
    y = np.arange(len(unlocks))
    labels = [
        f"{r.pair_id} · {veh_label(r.vehicle_key)} · {_od_label(r.od_id)} · {int(float(r.soc_frac)*100)}%"
        for r in unlocks.itertuples()
    ]
    ax.hlines(y, 0, 1, color="#ddd", lw=6)
    for i, r in enumerate(unlocks.itertuples()):
        ax.plot(0.15, i, "x", color=PAL["infeasible"], ms=9, mew=2)
        ax.plot(0.85, i, "o", color=PAL["served"], ms=8)
        ax.annotate(
            "",
            xy=(0.78, i),
            xytext=(0.22, i),
            arrowprops=dict(arrowstyle="-|>", color="#555", lw=1.1),
        )
        ax.text(0.5, i + 0.22, f"{r.pred_infra}→{r.succ_infra} · {str(r.delta_site).replace('y_', '')}", ha="center", fontsize=6)
        ax.text(0.98, i, f"{float(r.margin_pp):+.1f} pp", ha="right", va="center", fontsize=6.5, color="#333")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6)
    ax.set_xlim(0, 1.05)
    ax.set_xticks([0.15, 0.85])
    ax.set_xticklabels(["Predecessor\n(infeasible)", "Successor\n(feasible)"])
    ax.set_title("Strict infrastructure unlocks — mechanism strip", fontsize=8)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f15(out: Path, panel: pd.DataFrame) -> dict:
    """Coverage gain attributed to each added site (distinct OD counts)."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.2), sharey=True)
    rung_colors = ["#bbbbbb", "#D55E00", "#009E73", "#0072B2"]
    vehs = ["eactros_600", "volvo_475"]
    for ax, scen, lab in zip(axes, ["common_soc_80", "stressed_mixed"], ["(a)", "(b)"]):
        sub = panel[panel["soc_scenario"] == scen]
        for xi, veh in enumerate(vehs):
            counts = []
            for infra in I_ORDER:
                hit = sub[(sub.vehicle_key == veh) & (sub.infra_tag == infra)]
                n = int(hit.loc[bool_series(hit["operationally_served"]), "od_id"].nunique()) if len(hit) else 0
                counts.append(n)
            gains = [counts[0]] + [max(0, counts[i] - counts[i - 1]) for i in range(1, 4)]
            bottom = 0.0
            for g, c in zip(gains, rung_colors):
                ax.bar(xi, g, bottom=bottom, width=0.55, color=c, edgecolor="white")
                if g:
                    ax.text(
                        xi,
                        bottom + g / 2,
                        str(int(g)),
                        ha="center",
                        va="center",
                        fontsize=7,
                        color="white" if g > 1 else "#111",
                    )
                bottom += g
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["eActros", "Volvo"])
        ax.set_ylabel("Served ODs / 14 (stacked gains)")
        ax.set_title("Common 80%" if "common" in scen else "Stressed", fontsize=8)
        ax.set_ylim(0, 15)
        panel_label(ax, lab)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    axes[0].legend(
        handles=[
            Line2D([0], [0], color="#bbbbbb", lw=8, label="I0 base"),
            Line2D([0], [0], color="#D55E00", lw=8, label="I0→I1 (CA)"),
            Line2D([0], [0], color="#009E73", lw=8, label="I1→I2 (Larache)"),
            Line2D([0], [0], color="#0072B2", lw=8, label="I2→I3 (AC)"),
        ],
        frameon=False,
        fontsize=6,
        loc="upper left",
    )
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f16(out: Path, panel: pd.DataFrame) -> dict:
    """Reciprocal OD first-served comparison (common 80%)."""
    mat, ods = first_served_matrix(panel, "common_soc_80")
    # rebuild with raw od ids for pairing
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 3.8))
    pairs = PANEL_RECIPROCAL
    y = np.arange(len(pairs))
    vehs = list(mat.columns)
    for i, (a, b) in enumerate(pairs):
        for j, veh in enumerate(vehs):
            va = mat.loc[_od_label(a), veh]
            vb = mat.loc[_od_label(b), veh]
            x0 = j * 2.2
            ax.text(x0, i, f"{va}", ha="center", va="center", fontsize=7, bbox=dict(boxstyle="round,pad=0.2", fc="#e8f5ef" if va != "—" else "#f3f3f3", ec="none"))
            ax.text(x0 + 0.7, i, f"{vb}", ha="center", va="center", fontsize=7, bbox=dict(boxstyle="round,pad=0.2", fc="#e8f0f8" if vb != "—" else "#f3f3f3", ec="none"))
            if va != vb:
                ax.plot([x0 + 0.25, x0 + 0.45], [i, i], color=PAL["vermillion"], lw=1.5)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{_od_label(a).split(' → ')[0]} ↔ {_od_label(b).split(' → ')[0]}" for a, b in pairs], fontsize=7)
    ax.set_xticks([j * 2.2 + 0.35 for j in range(len(vehs))])
    ax.set_xticklabels(vehs, fontsize=8)
    ax.set_xlim(-0.6, len(vehs) * 2.2 - 0.6)
    ax.set_ylim(-0.6, len(pairs) - 0.4)
    ax.set_title("First-served infra for reciprocal ODs (common 80%) — left A→B, right B→A", fontsize=8)
    ax.set_axis_off()
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f17(out: Path) -> dict:
    """Matched U2: eActros Casa→Agadir 80% I1 (not the 50% illustrative case)."""
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 3.4))
    _soc_panel(ax, "eactros_600", "casa_agadir", 0.8, "I1", "")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f18(out: Path) -> dict:
    """Matched U4: Volvo Casa→Agadir 80% I1."""
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 3.4))
    _soc_panel(ax, "volvo_475", "casa_agadir", 0.8, "I1", "")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f19(out: Path) -> dict:
    """Matched U2/U4 schedules at common 80% departure SOC."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 2.6))
    _schedule_panel(axes[0], "eactros_600", "casa_agadir", 0.8, "I1", "(a)")
    _schedule_panel(axes[1], "volvo_475", "casa_agadir", 0.8, "I1", "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f20(out: Path) -> dict:
    m = pd.read_csv(MARGINS)
    served = m[bool_series(m["operationally_served"])].copy()
    uniq = served.drop_duplicates(PHYS_KEY_COLS).copy()
    uniq["reserve_margin_pp"] = uniq["reserve_margin_pp"].astype(float)
    unlocks = pd.read_csv(UNLOCKS)
    unlocks["margin_pp"] = unlock_margins_pp(unlocks)
    unlock_keys = set(
        zip(unlocks.vehicle_key, unlocks.od_id, unlocks.soc_frac.round(2), unlocks.payload_kg.round(1), unlocks.succ_infra)
    )
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.3), gridspec_kw={"width_ratios": [1.25, 1]})
    ax = axes[0]
    x = np.sort(uniq["reserve_margin_pp"].to_numpy())
    y = np.arange(1, len(x) + 1) / len(x)
    ax.step(x, y, where="post", color="#333", lw=1.5)
    ax.axvline(2, color=PAL["orange"], ls="--", lw=0.9)
    ax.axvline(5, color=PAL["vermillion"], ls="--", lw=0.9)
    ax.set_xlabel("Reserve margin (pp)")
    ax.set_ylabel("Empirical CDF")
    ax.text(0.98, 0.05, f"n = {len(uniq)}", transform=ax.transAxes, ha="right", fontsize=6.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")
    ax2 = axes[1]
    for i, veh in enumerate(sorted(uniq.vehicle_key.unique())):
        sub = uniq[uniq.vehicle_key == veh].sort_values("reserve_margin_pp")
        n = len(sub)
        jitter = (np.arange(n) - (n - 1) / 2) / max(n, 1) * 0.25
        is_u = [
            (r.vehicle_key, r.od_id, round(float(r.soc_frac), 2), round(float(r.payload_kg), 1), r.infra_tag) in unlock_keys
            for r in sub.itertuples()
        ]
        base = PAL["eactros"] if "eactros" in veh else PAL["volvo"]
        for xv, yv, u in zip(sub["reserve_margin_pp"], i + jitter, is_u):
            ax2.scatter([xv], [yv], c="#000" if u else base, s=36 if u else 14, marker="*" if u else "o", zorder=4 if u else 3)
    ax2.axvline(2, color=PAL["orange"], ls="--", lw=0.9)
    ax2.axvline(5, color=PAL["vermillion"], ls="--", lw=0.9)
    ax2.set_yticks([0, 1])
    ax2.set_yticklabels([veh_label(v) for v in sorted(uniq.vehicle_key.unique())])
    ax2.set_xlabel("Reserve margin (pp)")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    panel_label(ax2, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f21(out: Path) -> dict:
    """Terrain: corridor pin + DEM near failure (2 panels)."""
    seg = pd.read_csv(CLOSE / "phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv", low_memory=False)
    viol = seg[seg["violation_type"].astype(str) == "peak_motor_power_exceeded"].copy()
    prefer = viol[(viol.od_id == "casa_agadir") & (viol.terrain_profile_version == "glo30_ma30")]
    focus = prefer.iloc[0] if len(prefer) else (viol.iloc[0] if len(viol) else None)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.5), gridspec_kw={"width_ratios": [1.05, 1.15]})
    ax = axes[0]
    plot_network_context(
        ax, trunk_sample=4, motorway=False, overlay_study_corridors=False, fit_to="corridors", real_tiles=True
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
                gdf.plot(ax=ax, color=PAL["vermillion"], linewidth=2.2, zorder=6)
                xmin, ymin, xmax, ymax = gdf.total_bounds
                pad = 35000.0
                ax.set_xlim(xmin - pad, xmax + pad)
                ax.set_ylim(ymin - pad, ymax + pad)
                draw_basemap(ax, provider="esri")
                gdf.plot(ax=ax, color=PAL["vermillion"], linewidth=2.2, zorder=6)
    if focus is not None and pd.notna(focus.get("lon_start")):
        pt = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy([float(focus.lon_start)], [float(focus.lat_start)]), crs="EPSG:4326"
        ).to_crs(CRS_MOROCCO)
        pt.plot(ax=ax, color="#111", marker="*", markersize=100, zorder=8)
    _clean_map_ax(ax)
    ax.set_title("First peak-power failure", fontsize=8)
    panel_label(ax, "(a)")
    ax = axes[1]
    if focus is not None:
        parent = focus.get("parent_arc_id")
        ch0 = float(focus.chainage_start_m)
        window = seg[
            (seg.parent_arc_id.astype(str) == str(parent))
            & (seg.chainage_start_m >= ch0 - 2500)
            & (seg.chainage_start_m <= ch0 + 2500)
        ]
        for ver, lab, color in [
            ("stored", "stored DEM", "#0072B2"),
            ("glo30_ma30", "MA30", "#009E73"),
            ("glo30_ma90", "MA90", "#D55E00"),
        ]:
            sub = window[window.terrain_profile_version == ver].sort_values("chainage_start_m")
            if not len(sub):
                continue
            ax.plot(
                sub["chainage_start_m"].to_numpy(dtype=float) / 1000.0,
                pd.to_numeric(sub["elevation_start_m"], errors="coerce"),
                color=color,
                lw=1.2,
                label=lab,
            )
        ax.axvline(ch0 / 1000.0, color="#111", ls=":", lw=0.9, label="first failure")
        ax.set_xlabel("Chainage (km)")
        ax.set_ylabel("Elevation (m)")
        ax.set_title("DEM near failure", fontsize=8)
        ax.legend(frameon=False, fontsize=5.5)
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f22(out: Path) -> dict:
    seg = pd.read_csv(CLOSE / "phase_c/c1/C1_FIRST_FAILURE_SEGMENTS.csv", low_memory=False)
    viol = seg[seg["violation_type"].astype(str) == "peak_motor_power_exceeded"].copy()
    prefer = viol[(viol.od_id == "casa_agadir") & (viol.terrain_profile_version == "glo30_ma30")]
    focus = prefer.iloc[0] if len(prefer) else None
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN * 0.75, 3.4))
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
        avail = float(pd.to_numeric(sub["available_power_kw"], errors="coerce").dropna().iloc[0])
        cont = float(pd.to_numeric(sub["available_continuous_power_kw"], errors="coerce").dropna().iloc[0])
        ax.plot(x, req, color="#0072B2", lw=1.4, label="Required")
        ax.axhline(avail, color="#D55E00", ls="--", lw=1.0, label=f"Peak {avail:.0f} kW")
        ax.axhline(cont, color="#E69F00", ls=":", lw=1.0, label=f"Cont. {cont:.0f} kW")
        peak = float(focus.required_motor_power_kw)
        ax.plot(ch0 / 1000.0, peak, "k*", ms=10)
        ax.set_xlabel("Chainage (km)")
        ax.set_ylabel("Motor power (kW)")
        ax.set_title(f"{ver} · fail @ {peak:.0f} kW", fontsize=8)
        ax.legend(frameon=False, fontsize=6.5)
        ax.set_ylim(0, max(peak * 1.08, avail * 1.2))
    fig.tight_layout()
    return save_figure(fig, out, width_mm=130)


def fig_f23(out: Path) -> dict:
    tr = pd.read_csv(FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv")
    fx = pd.read_csv(FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.2))
    vc = tr["outcome_cell"].astype(str).value_counts()
    order = [k for k in ["both_served", "ma90_only", "ma30_only", "neither"] if k in vc.index]
    order += [k for k in vc.index if k not in order]
    vals = [int(vc[k]) for k in order]
    axes[0].barh(range(len(order)), vals, color="#0072B2")
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels(order, fontsize=7)
    for i, v in enumerate(vals):
        axes[0].text(v + 0.1, i, str(v), va="center", fontsize=7)
    axes[0].set_xlabel("Matched reopt keys")
    axes[0].set_title(f"MA30/MA90 reopt (n={len(tr)})", fontsize=8)
    panel_label(axes[0], "(a)")
    n_pass = int(bool_series(fx["replay_ok"]).sum()) if "replay_ok" in fx.columns else 0
    axes[1].bar(["Pass", "Fail"], [n_pass, len(fx) - n_pass], color=["#009E73", "#E69F00"])
    axes[1].set_ylabel("Fixed itinerary keys")
    axes[1].set_title(f"Fixed itinerary replay (n={len(fx)})", fontsize=8)
    panel_label(axes[1], "(b)")
    for ax in axes:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f24(out: Path) -> dict:
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.5))
    cool = pd.read_csv(R17)
    if "weather_id" in cool.columns:
        cool = cool[cool["weather_id"].astype(str).str.lower() == "cool"].copy()
    rows = []
    if {"vehicle_key", "od_id", "soc_frac", "refrigeration_on", "E_refrig_kwh_trace"}.issubset(cool.columns):
        for keys, g in cool.groupby(["vehicle_key", "od_id", "soc_frac"]):
            off = g[g["refrigeration_on"] == False]  # noqa: E712
            on = g[g["refrigeration_on"] == True]  # noqa: E712
            if len(off) and len(on):
                rows.append(
                    {
                        "label": f"{veh_label(keys[0])} · {keys[1].replace('_','→')} · {int(float(keys[2])*100)}%",
                        "off": float(off.iloc[0]["E_refrig_kwh_trace"]),
                        "on": float(on.iloc[0]["E_refrig_kwh_trace"]),
                        "veh": keys[0],
                    }
                )
    for i, r in enumerate(rows):
        color = PAL["eactros"] if "eactros" in r["veh"] else PAL["volvo"]
        axes[0].plot([r["off"], r["on"]], [i, i], color=color, lw=1.5)
        axes[0].plot(r["off"], i, "o", color="#999", ms=6)
        axes[0].plot(r["on"], i, "o", color=color, ms=6)
    if rows:
        axes[0].set_yticks(range(len(rows)))
        axes[0].set_yticklabels([r["label"] for r in rows], fontsize=5.5)
    axes[0].set_xlabel("Refrigeration energy (kWh)")
    axes[0].set_title("Cool: off → on", fontsize=8)
    panel_label(axes[0], "(a)")
    g = pd.read_csv(THERMAL_GRID)
    for i, r in g.iterrows():
        color = PAL["eactros"] if "eactros" in str(r.vehicle_key) else PAL["volvo"]
        axes[1].plot([r.off_charge_min_phys, r.on_charge_min_phys], [i, i], color=color, lw=2.0)
        axes[1].plot(r.off_charge_min_phys, i, "o", color="#999", ms=7)
        axes[1].plot(r.on_charge_min_phys, i, "o", color=color, ms=7)
        axes[1].text(
            max(r.off_charge_min_phys, r.on_charge_min_phys) + 0.5,
            i,
            f"{r.off_charge_min_phys:.0f}→{r.on_charge_min_phys:.0f}",
            va="center",
            fontsize=6.5,
        )
    axes[1].set_yticks(range(len(g)))
    axes[1].set_yticklabels(
        [f"{veh_label(r.vehicle_key)} · {r.od_id.replace('_','→')}" for r in g.itertuples()], fontsize=6
    )
    axes[1].set_xlabel("Charge duration (min)")
    axes[1].set_title("Hot: charge time off → on", fontsize=8)
    axes[1].spines["top"].set_visible(False)
    axes[1].spines["right"].set_visible(False)
    panel_label(axes[1], "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f25(out: Path, panel: pd.DataFrame) -> dict:
    """Negative / unresolved outcomes: never-served + LIMIT + exclusions."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 4.0), gridspec_kw={"width_ratios": [1.15, 1]})
    # (a) never served through I3 under common 80%
    mat, ods = first_served_matrix(panel, "common_soc_80")
    never = []
    for od_lab in mat.index:
        for veh in mat.columns:
            if mat.loc[od_lab, veh] == "—":
                never.append(f"{od_lab} · {veh}")
    ax = axes[0]
    if never:
        ax.barh(range(len(never)), [1] * len(never), color="#E69F00")
        ax.set_yticks(range(len(never)))
        ax.set_yticklabels(never, fontsize=6)
    else:
        ax.text(0.5, 0.5, "All headline ODs served by I3\n(common 80%)", ha="center", va="center", transform=ax.transAxes)
    ax.set_xticks([])
    ax.set_title("Never served through I3 (common 80%)", fontsize=8)
    panel_label(ax, "(a)")
    # (b) payload LIMIT / INFEASIBLE counts from R-T28c
    ax = axes[1]
    df = pd.read_csv(R28C)
    status_col = "status" if "status" in df.columns else df.columns[-1]
    vc = df[status_col].astype(str).str.upper().value_counts()
    labels = list(vc.index)
    vals = [int(vc[k]) for k in labels]
    colors = []
    for k in labels:
        if "OPT" in k:
            colors.append(PAL["served"])
        elif "INFEAS" in k:
            colors.append(PAL["infeasible"])
        elif "LIMIT" in k:
            colors.append(PAL["limit"])
        else:
            colors.append("#999")
    ax.bar(range(len(labels)), vals, color=colors)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, fontsize=6.5, rotation=20, ha="right")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.3, str(v), ha="center", fontsize=7)
    ax.set_ylabel("R-T28c cells")
    ax.set_title("Payload envelope statuses (+ Oujda excluded in dataset)", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def render_pack_25(fig_dir: Path, panel: pd.DataFrame) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, dict] = {}
    mapping = [
        ("F01_study_area_map.png", lambda p: fig_f01(p)),
        ("F02_directional_candidates.png", lambda p: fig_f02(p)),
        ("F03_benguerir_ca_access.png", lambda p: fig_f03(p)),
        ("F04_benguerir_ac_access.png", lambda p: fig_f04(p)),
        ("F05_od_portfolio.png", lambda p: fig_f05(p)),
        ("F06_network_reduction_counts.png", lambda p: fig_f06(p)),
        ("F07_elevation_profiles.png", lambda p: fig_f07(p)),
        ("F08_charging_taper.png", lambda p: fig_f08(p)),
        ("F09_infrastructure_ladder.png", lambda p: fig_f09(p)),
        ("F10_coverage_ladders.png", lambda p: fig_f10(p, panel)),
        ("F11_first_served_common80.png", lambda p: fig_f11(p, panel)),
        ("F12_first_served_stressed.png", lambda p: fig_f12(p, panel)),
        ("F13_geographic_unlocks.png", lambda p: fig_f13(p)),
        ("F14_unlock_mechanism.png", lambda p: fig_f14(p)),
        ("F15_coverage_gains.png", lambda p: fig_f15(p, panel)),
        ("F16_reciprocity.png", lambda p: fig_f16(p, panel)),
        ("F17_soc_trajectory_eactros.png", lambda p: fig_f17(p)),
        ("F18_soc_trajectory_volvo.png", lambda p: fig_f18(p)),
        ("F19_operational_schedules.png", lambda p: fig_f19(p)),
        ("F20_reserve_margins.png", lambda p: fig_f20(p)),
        ("F21_terrain_location_elevation.png", lambda p: fig_f21(p)),
        ("F22_terrain_power_limit.png", lambda p: fig_f22(p)),
        ("F23_terrain_robustness.png", lambda p: fig_f23(p)),
        ("F24_refrigeration_thermal.png", lambda p: fig_f24(p)),
        # F25 payload matrix rendered in fig_enrich.render_enrichment
    ]
    for name, fn in mapping:
        print(f"Rendering {name} ...")
        out[name] = fn(fig_dir / name)
    return out
