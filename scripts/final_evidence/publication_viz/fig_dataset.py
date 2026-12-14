"""Dataset figures D01–D06 (maps + quantitative characterization; no schemas)."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from shapely.geometry import LineString, box

from .geo import (
    CRS_MOROCCO,
    access_arrow,
    add_north_arrow,
    add_scale_bar_km,
    annotate_cities,
    attribution,
    draw_basemap,
    edges_to_gdf,
    load_city_anchors,
    load_road_edges,
    load_road_nodes,
    plot_network_context,
    plot_road_layers,
    plot_study_locator_inset,
    road_legend_handles,
    study_bounds,
    _edge_gdf_cached,
)
from .io_utils import parse_node_path
from .paths import FE, HEADLINE_ODS, MR, OUJDA_ODS
from .style import COL_DOUBLE_IN, PAL, panel_label, save_figure


def fig_d01(out: Path) -> dict:
    """Regional study-area map with locator inset — full motorway casing."""
    fig = plt.figure(figsize=(COL_DOUBLE_IN, 5.2))
    ax = fig.add_axes([0.04, 0.08, 0.92, 0.88])
    plot_network_context(ax, mw_sample=1, trunk_sample=6, coastline=True, primary=True)
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    main_c = cities[cities.name != "Oujda"]
    oujda_c = cities[cities.name == "Oujda"]
    if len(main_c):
        main_c.plot(ax=ax, color="#222222", markersize=28, marker="o", zorder=6, edgecolor="white", linewidth=0.6)
    if len(oujda_c):
        oujda_c.plot(ax=ax, color=PAL["grey"], markersize=18, marker="o", zorder=6, edgecolor="white", linewidth=0.5)
    annotate_cities(ax, cities, fontsize=8)
    oujda = cities[cities.name == "Oujda"]
    if len(oujda):
        ax.annotate(
            "4 Oujda ODs\nexcluded from\nheadline panel",
            (oujda.geometry.x.iloc[0], oujda.geometry.y.iloc[0]),
            xytext=(-12, 22),
            textcoords="offset points",
            fontsize=6.5,
            color="#555555",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.9),
        )
    add_scale_bar_km(ax, 100)
    add_north_arrow(ax)
    handles = road_legend_handles() + [
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#222", markersize=7, label="City anchor"),
    ]
    ax.legend(handles=handles, loc="lower right", frameon=True, fontsize=6.5, framealpha=0.92)
    attribution(ax)
    panel_label(ax, "(b)")
    plot_study_locator_inset(fig, ax, rect=(0.06, 0.62, 0.20, 0.30))
    return save_figure(fig, out, width_mm=180)


def fig_d02(out: Path) -> dict:
    """Network construction counts (data, not flowchart schema)."""
    stats = pd.read_csv(FE / "tables/dataset/D-T02_road_network_and_decision_graph_stats.csv")
    ver = pd.read_csv(FE / "tables/dataset/D-T02_network_counts_verification.csv")
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.4), gridspec_kw={"width_ratios": [1.35, 1]})

    order = ["motorway_only", "expanded_motorway_trunk_primary", "decision_graph"]
    labels = ["Motorway\nnetwork", "Expanded\nmotorway+trunk+primary", "Decision\ngraph"]
    sub = stats.set_index("network").reindex(order)
    x = np.arange(len(order))
    w = 0.36
    axes[0].bar(x - w / 2, sub["n_nodes"] / 1000.0, width=w, color=PAL["blue"], label="Nodes (×10³)")
    axes[0].bar(x + w / 2, sub["n_edges"] / 1000.0, width=w, color=PAL["orange"], label="Edges (×10³)")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, fontsize=7)
    axes[0].set_ylabel("Count × 10³")
    axes[0].legend(frameon=False, fontsize=7)
    for i, net in enumerate(order):
        axes[0].text(i - w / 2, sub.loc[net, "n_nodes"] / 1000.0 + 2, f"{int(sub.loc[net, 'n_nodes']):,}", ha="center", fontsize=5.5, rotation=90)
        axes[0].text(i + w / 2, sub.loc[net, "n_edges"] / 1000.0 + 2, f"{int(sub.loc[net, 'n_edges']):,}", ha="center", fontsize=5.5, rotation=90)
    panel_label(axes[0], "(a)")

    # inventory verification metrics
    show = ver[ver["metric"].isin(["od_pairs", "path_records", "service_area_inventory", "headline_missions"])].copy()
    y = np.arange(len(show))
    axes[1].barh(y, show["verified"], color=PAL["green"], height=0.55)
    axes[1].set_yticks(y)
    axes[1].set_yticklabels(
        ["18 directional ODs", "36 path records", "19 candidate rows", "14 headline ODs"],
        fontsize=7,
    )
    axes[1].set_xlabel("Count (verified)")
    for i, v in enumerate(show["verified"]):
        axes[1].text(v + 0.3, i, str(int(v)), va="center", fontsize=7)
    axes[1].set_xlim(0, max(show["verified"]) * 1.25)
    panel_label(axes[1], "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_d03(out: Path) -> dict:
    """Three aligned maps: expanded context, path union, decision arcs."""
    nodes = load_road_nodes()
    paths = pd.read_csv(MR / "path_alternatives.csv")
    dg = json.loads((MR / "decision_graph.json").read_text(encoding="utf-8"))
    bounds = study_bounds().to_crs(CRS_MOROCCO)

    # Build path-union polylines from actual node sequences
    union_geoms = []
    for _, r in paths.iterrows():
        line = None
        npath = parse_node_path(r.get("node_path_json", "[]"))
        if npath:
            from .geo import path_nodes_to_line

            line = path_nodes_to_line(nodes, npath)
        if line is not None:
            union_geoms.append(line)
    union_gdf = gpd.GeoDataFrame(geometry=union_geoms, crs="EPSG:4326").to_crs(CRS_MOROCCO)

    # Decision arcs: prefer embedded OSM path_nodes (u/v are canonical labels, not OSM ids)
    from .geo import path_nodes_to_line

    d_geoms = []
    for arc in dg.get("arcs", []):
        npath = arc.get("path_nodes") or []
        if npath:
            line = path_nodes_to_line(nodes, npath)
            if line is not None:
                d_geoms.append(line)
                continue
        # fallback: first/last osm edge pair endpoints
        pairs = arc.get("osm_edge_pairs") or []
        if pairs:
            line = path_nodes_to_line(nodes, [pairs[0][0], pairs[-1][1]])
            if line is not None:
                d_geoms.append(line)
    dec_gdf = gpd.GeoDataFrame(geometry=d_geoms, crs="EPSG:4326").to_crs(CRS_MOROCCO)

    fig, axes = plt.subplots(1, 3, figsize=(COL_DOUBLE_IN, 3.8), sharex=True, sharey=True)
    titles = [
        "(a) Expanded graph\n(motorway · trunk · primary)",
        "(b) Path union\n(36 route records)",
        "(c) Decision graph\n(198 nodes · 293 arcs)",
    ]
    for ax, title in zip(axes, titles):
        draw_basemap(ax)
        ax.set_xlim(bounds.total_bounds[0], bounds.total_bounds[2])
        ax.set_ylim(bounds.total_bounds[1], bounds.total_bounds[3])
        ax.set_axis_off()
        ax.set_title(title, fontsize=7.5, pad=4)

    # (a) full hierarchy
    plot_road_layers(axes[0], motorway=True, trunk=True, primary=True, mw_sample=1, trunk_sample=8, primary_sample=40)
    # (b)/(c) faint motorway skeleton only, then distinctive overlays
    mw_faint = _edge_gdf_cached("motorway", 1).to_crs(CRS_MOROCCO)
    for ax in (axes[1], axes[2]):
        mw_faint.plot(ax=ax, color="#c5cdd4", linewidth=0.35, zorder=2)
    if len(union_gdf):
        union_gdf.plot(ax=axes[1], color="#0072B2", linewidth=1.25, zorder=5, alpha=0.95)
    if len(dec_gdf):
        dec_gdf.plot(ax=axes[2], color="#D55E00", linewidth=1.15, zorder=5, alpha=0.95)

    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    for ax in axes:
        cities.plot(ax=ax, color="#222222", markersize=10, zorder=6, edgecolor="white", linewidth=0.3)
    add_scale_bar_km(axes[0], 100, y_frac=0.05)
    fig.tight_layout(w_pad=0.4)
    return save_figure(fig, out, width_mm=180)


def fig_d04(out: Path) -> dict:
    """All 18 directional ODs: shortest vs longest alternative lengths."""
    inv = pd.read_csv(FE / "tables/dataset/D-T03_od_inventory.csv").copy()
    inv["od_label"] = inv["od_id"].astype(str).str.replace("_", " → ", regex=False)
    inv["excluded"] = inv["od_id"].astype(str).isin(OUJDA_ODS)
    # sort headline first, then excluded
    inv = pd.concat(
        [inv[~inv.excluded].sort_values("length_m_shortest"), inv[inv.excluded].sort_values("length_m_shortest")],
        ignore_index=True,
    )
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 5.0))
    y = np.arange(len(inv))
    short = inv["length_m_shortest"].astype(float) / 1000.0
    long = inv["length_m_longest"].astype(float) / 1000.0
    for i, r in inv.iterrows():
        c = PAL["grey"] if r["excluded"] else "#1f4e79"
        ax.plot([short.iloc[i], long.iloc[i]], [i, i], color=c, lw=2.2, solid_capstyle="round", zorder=2)
        ax.plot(short.iloc[i], i, "o", color=PAL["green"], ms=5.5, zorder=3)
        ax.plot(long.iloc[i], i, "s", color=PAL["orange"], ms=5.0, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels(inv["od_label"], fontsize=7)
    ax.set_xlabel("Route length (km)")
    ax.axhline(len(inv[~inv.excluded]) - 0.5, color="#cccccc", lw=0.8, ls="--")
    ax.text(
        0.99,
        0.02,
        "muted = Oujda-related ODs excluded from headline 14",
        transform=ax.transAxes,
        ha="right",
        fontsize=6,
        color="#666666",
    )
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["green"], markersize=7, label="Shortest"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor=PAL["orange"], markersize=7, label="Longest alternative"),
        ],
        loc="lower right",
        frameon=False,
        fontsize=7,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    panel_label(ax, "(a)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def _cand_class(row: pd.Series) -> str:
    if row.get("location_match_status") != "matched_osm":
        return "unmatched"
    if str(row.get("directed_access_status")) == "opposite_carriageway_only":
        return "opposite_only"
    if bool(row.get("retained_in_headline_candidate_pool")):
        return "retained_topology"
    return "matched_other"


def _draw_candidate_inset(fig, rect, cand_rows: pd.DataFrame, *, title: str, radius_km: float = 6.0) -> None:
    nodes = load_road_nodes()
    ax = fig.add_axes(rect)
    if not len(cand_rows):
        ax.set_axis_off()
        return
    lon = float(cand_rows.lon.astype(float).mean())
    lat = float(cand_rows.lat.astype(float).mean())
    pad = radius_km / 111.0
    bbox = box(lon - pad, lat - pad * 1.15, lon + pad, lat + pad * 1.15)
    clip = gpd.GeoDataFrame(geometry=[bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO)
    ax.set_facecolor("#e8f2f8")
    mw = _edge_gdf_cached("motorway", 1).to_crs(CRS_MOROCCO)
    tr = _edge_gdf_cached("trunk", 1).to_crs(CRS_MOROCCO)
    for layer, color, lw in ((tr, "#b8b0a4", 0.7), (mw, "#1f4e79", 1.4)):
        clipped = gpd.clip(layer, clip)
        if len(clipped):
            clipped.plot(ax=ax, color=color, linewidth=lw, zorder=2)
    for _, r in cand_rows.iterrows():
        gpt = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy([float(r.lon)], [float(r.lat)]),
            crs="EPSG:4326",
        ).to_crs(CRS_MOROCCO)
        gpt.plot(ax=ax, color=PAL["orange"], markersize=55, marker="^", zorder=6, edgecolor="white", linewidth=0.5)
        access_arrow(ax, nodes, r.get("entrance_node_id"), r.get("exit_node_id"), float(r.lon), float(r.lat))
    xmin, ymin, xmax, ymax = clip.total_bounds
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_aspect("equal", adjustable="box")
    ax.set_title(title, fontsize=7, pad=3)
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.7)
        spine.set_edgecolor("#888888")
    ax.set_xticks([])
    ax.set_yticks([])


def fig_d05(out: Path) -> dict:
    cand = pd.read_csv(FE / "tables/dataset/D-T04_candidate_inventory.csv")
    cand["map_class"] = cand.apply(_cand_class, axis=1)
    matched = cand[cand["map_class"] != "unmatched"].copy()
    matched = matched[pd.to_numeric(matched["lon"], errors="coerce").notna()]
    nodes = load_road_nodes()
    style = {
        "retained_topology": ("^", "#D55E00", 55, "Retained / topology OK"),
        "matched_other": ("^", "#0072B2", 40, "Matched (other)"),
        "opposite_only": ("x", "#666666", 35, "Opposite carriageway only"),
    }
    fig = plt.figure(figsize=(COL_DOUBLE_IN, 5.0))
    ax = fig.add_axes([0.05, 0.10, 0.58, 0.84])
    plot_network_context(ax, mw_sample=1, trunk_sample=8, coastline=True, primary=False)
    for cls, (marker, color, ms, _lbl) in style.items():
        sub = matched[matched.map_class == cls]
        if not len(sub):
            continue
        gdf = gpd.GeoDataFrame(
            sub,
            geometry=gpd.points_from_xy(sub.lon.astype(float), sub.lat.astype(float)),
            crs="EPSG:4326",
        )
        plot_kw = dict(ax=ax, color=color, markersize=ms, marker=marker, zorder=6)
        if marker != "x":
            plot_kw["edgecolor"] = "white"
            plot_kw["linewidth"] = 0.4
        gdf.to_crs(CRS_MOROCCO).plot(**plot_kw)
        if cls == "retained_topology":
            for _, r in sub.iterrows():
                access_arrow(ax, nodes, r.get("entrance_node_id"), r.get("exit_node_id"), float(r.lon), float(r.lat))
    handles = [
        Line2D([0], [0], marker=m, color="w", markerfacecolor=c, markersize=8, label=lbl)
        for m, c, _, lbl in style.values()
    ]
    handles += [
        Line2D([0], [0], color=PAL["orange"], lw=1.2, ls="-", label="Entrance probe"),
        Line2D([0], [0], color=PAL["orange"], lw=1.2, ls="--", label="Exit probe"),
    ]
    ax.legend(handles=handles, loc="upper right", frameon=True, fontsize=6, framealpha=0.92)
    add_scale_bar_km(ax, 100)
    add_north_arrow(ax, x_frac=0.92, y_frac=0.18)
    attribution(ax, "12 geocoded of 19 ADM rows; 7 unmatched omitted")
    panel_label(ax, "(a)")

    beng = matched[matched.name_token.astype(str).str.lower() == "benguerir"]
    lara = matched[matched.name_token.astype(str).str.lower() == "larache"]
    _draw_candidate_inset(fig, (0.66, 0.55, 0.30, 0.36), beng, title="(b) Benguerir CA", radius_km=4.5)
    fig.text(0.81, 0.52, "AC: no separate coordinate (I3 ladder)", ha="center", fontsize=5.5, color="#666")
    _draw_candidate_inset(fig, (0.66, 0.10, 0.30, 0.36), lara, title="(c) Larache RT", radius_km=5.0)
    return save_figure(fig, out, width_mm=180)


def fig_d06(out: Path) -> dict:
    """Elevation profile + grade histogram for a representative corridor."""
    prof_path = FE / "figures/dataset/source_data/D-Fig5_casa_agadir_shortest_profile.csv"
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.3), gridspec_kw={"width_ratios": [1.4, 1]})
    if prof_path.is_file():
        prof = pd.read_csv(prof_path)
        axes[0].fill_between(prof["distance_km"], prof["elevation_m"], color="#cfe2f3", alpha=0.85, zorder=1)
        axes[0].plot(prof["distance_km"], prof["elevation_m"], color="#1f4e79", lw=1.0, zorder=2)
        axes[0].set_xlabel("Distance along route (km)")
        axes[0].set_ylabel("Elevation (m, DEM-derived)")
        axes[0].spines["top"].set_visible(False)
        axes[0].spines["right"].set_visible(False)
        d_m = prof["distance_m"].astype(float).to_numpy()
        z_m = prof["elevation_m"].astype(float).to_numpy()
        grades = 100.0 * np.diff(z_m) / np.maximum(np.diff(d_m), 1.0)
        axes[1].hist(grades, bins=45, color="#56B4E9", edgecolor="white", linewidth=0.3, range=(-10, 10))
        axes[1].axvline(0, color="#333", lw=0.6)
        axes[1].set_xlabel("Segment grade (%)")
        axes[1].set_ylabel("Count")
        axes[1].spines["top"].set_visible(False)
        axes[1].spines["right"].set_visible(False)
        axes[0].text(0.02, 0.95, "Casablanca → Agadir (shortest)", transform=axes[0].transAxes, fontsize=7, va="top")
    panel_label(axes[0], "(a)")
    panel_label(axes[1], "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def render_all(fig_dir: Path) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    meta = {}
    for fn, func in [
        ("D01_study_area.png", fig_d01),
        ("D02_dataset_construction.png", fig_d02),
        ("D03_network_construction.png", fig_d03),
        ("D04_od_characteristics.png", fig_d04),
        ("D05_charging_candidates.png", fig_d05),
        ("D06_environmental_characterization.png", fig_d06),
    ]:
        meta[fn] = func(fig_dir / fn)
    return meta
