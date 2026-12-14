"""Dataset figures D01–D06."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from shapely.geometry import box, mapping

from .geo import (
    CRS_MOROCCO,
    access_arrow,
    add_scale_bar_km,
    annotate_cities,
    attribution,
    edges_to_gdf,
    load_city_anchors,
    load_road_edges,
    load_road_nodes,
    path_nodes_to_line,
    plot_network_context,
    plot_study_locator_inset,
    study_bounds,
)
from .io_utils import parse_node_path
from .paths import FE, HEADLINE_ODS, MR, OUJDA_ODS, ROOT
from .style import COL_DOUBLE_IN, COL_SINGLE_IN, PAL, panel_label, save_figure


def fig_d01(out: Path) -> dict:
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 3.6))
    plot_network_context(ax, mw_sample=2, trunk_sample=25, coastline=True)
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    cities.plot(ax=ax, color="k", markersize=12, zorder=5)
    annotate_cities(ax, cities)
    oujda = cities[cities.name == "Oujda"]
    if len(oujda):
        ax.annotate(
            "4 Oujda ODs excluded\nfrom headline panel",
            (oujda.geometry.x.iloc[0], oujda.geometry.y.iloc[0]),
            xytext=(-8, 18),
            textcoords="offset points",
            fontsize=6,
            color=PAL["grey"],
            ha="right",
        )
    add_scale_bar_km(ax, 100)
    attribution(ax)
    panel_label(ax, "(b)")
    plot_study_locator_inset(fig, ax)
    return save_figure(fig, out, width_mm=180)


def fig_d02(out: Path) -> dict:
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 2.8))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3)
    ax.axis("off")
    boxes = [
        (0.2, 1.2, "OSM / ADM / DEM\nweather / OEM"),
        (2.0, 1.2, "Graph build\nanchors + directed arcs"),
        (3.8, 1.2, "36 route records\n18 directional ODs"),
        (5.6, 1.2, "Candidate access\nmatching"),
        (7.4, 1.2, "Decision graph\n198×293"),
        (9.0, 1.2, "Panel subset\n14 ODs · 224 rows"),
    ]
    for i, (x, y, txt) in enumerate(boxes):
        ax.add_patch(FancyBboxPatch((x, y), 1.4, 1.0, boxstyle="round,pad=0.05", fc="#eef6fc", ec="#0072B2"))
        ax.text(x + 0.7, y + 0.5, txt, ha="center", va="center", fontsize=7)
        if i < len(boxes) - 1:
            ax.annotate("", xy=(boxes[i + 1][0] - 0.05, y + 0.5), xytext=(x + 1.45, y + 0.5),
                        arrowprops=dict(arrowstyle="->", color="#333"))
    panel_label(ax, "(a)")
    return save_figure(fig, out, width_mm=180)


def fig_d03(out: Path) -> dict:
    nodes = load_road_nodes()
    edges = load_road_edges()
    dg = json.loads((MR / "decision_graph.json").read_text(encoding="utf-8"))
    paths = pd.read_csv(MR / "path_alternatives.csv")
    union_arcs: set[str] = set()
    for _, r in paths.iterrows():
        npath = parse_node_path(r["node_path_json"])
        for a, b in zip(npath[:-1], npath[1:]):
            union_arcs.add(f"{a}-{b}")

    fig, axes = plt.subplots(1, 3, figsize=(COL_DOUBLE_IN, 3.5))
    bounds = study_bounds().to_crs(CRS_MOROCCO)
    panels = [
        ("(a) Expanded road graph", edges_to_gdf(nodes, edges, highway_in=None, sample_every=80)),
        ("(b) Path union (36 records)", edges_to_gdf(nodes, edges, highway_in={"motorway", "motorway_link"}, sample_every=1)),
        ("(c) Decision graph arcs", None),
    ]
    for ax, (title, gdf) in zip(axes, panels):
        if gdf is not None:
            gdf.to_crs(CRS_MOROCCO).plot(ax=ax, color="#0072B2", linewidth=0.35, alpha=0.7)
        else:
            arcs = dg.get("arcs", [])
            geoms = []
            node_xy = nodes.set_index("osm_node_id")
            for arc in arcs[:400]:
                try:
                    u = int(arc["u"])
                    v = int(arc["v"])
                    a = node_xy.loc[u]
                    b = node_xy.loc[v]
                    from shapely.geometry import LineString

                    geoms.append(LineString([(a.lon, a.lat), (b.lon, b.lat)]))
                except Exception:  # noqa: BLE001
                    continue
            if geoms:
                gpd.GeoDataFrame(geometry=geoms, crs="EPSG:4326").to_crs(CRS_MOROCCO).plot(
                    ax=ax, color="#D55E00", linewidth=0.5
                )
        ax.set_xlim(bounds.total_bounds[0], bounds.total_bounds[2])
        ax.set_ylim(bounds.total_bounds[1], bounds.total_bounds[3])
        ax.set_axis_off()
        ax.set_title(title.split(") ")[1], fontsize=8)
        panel_label(ax, title.split(" ")[0] + ")")
    stats = pd.read_csv(FE / "tables/dataset/D-T02_road_network_and_decision_graph_stats.csv")
    fig.text(0.5, 0.02, f"Counts per D-T02: {stats['network'].tolist()}", ha="center", fontsize=6)
    return save_figure(fig, out, width_mm=180)


def fig_d04(out: Path) -> dict:
    inv = pd.read_csv(FE / "tables/dataset/D-T03_od_inventory.csv")
    excluded = OUJDA_ODS
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 4.5))
    y_pos = np.arange(len(inv))
    colors = [PAL["grey"] if str(o) in excluded else PAL["blue"] for o in inv["od_id"]]
    shortest = inv["length_m_shortest"].astype(float) / 1000.0
    longest = inv["length_m_longest"].astype(float) / 1000.0
    ax.hlines(y_pos, shortest, longest, color=colors, lw=2, alpha=0.8)
    ax.plot(shortest, y_pos, "o", color=PAL["green"], ms=4, label="shortest_distance")
    ax.plot(longest, y_pos, "s", color=PAL["orange"], ms=4, label="longest alternative")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(inv["od_id"], fontsize=6)
    ax.set_xlabel("Route length (km)")
    ax.legend(frameon=False, fontsize=7)
    panel_label(ax, "(a)")
    return save_figure(fig, out, width_mm=180)


def _cand_class(row: pd.Series) -> str:
    if row.get("location_match_status") != "matched_osm":
        return "unmatched"
    if str(row.get("directed_access_status")) == "opposite_carriageway_only":
        return "opposite_only"
    if bool(row.get("retained_in_headline_candidate_pool")):
        return "retained_topology"
    return "matched_other"


def _draw_candidate_inset(
    fig,
    rect: tuple[float, float, float, float],
    cand_rows: pd.DataFrame,
    *,
    title: str,
    radius_km: float = 6.0,
) -> None:
    nodes = load_road_nodes()
    ax = fig.add_axes(rect)
    if not len(cand_rows):
        ax.set_axis_off()
        return
    lon = float(cand_rows.lon.astype(float).mean())
    lat = float(cand_rows.lat.astype(float).mean())
    pad = radius_km / 111.0
    bbox = box(lon - pad, lat - pad * 1.2, lon + pad, lat + pad * 1.2)
    mw = edges_to_gdf(
        load_road_nodes(),
        load_road_edges(),
        highway_in={"motorway", "motorway_link"},
        sample_every=1,
    ).to_crs(CRS_MOROCCO)
    mw_clip = gpd.clip(mw, gpd.GeoDataFrame(geometry=[bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO))
    if len(mw_clip):
        mw_clip.plot(ax=ax, color="#0072B2", linewidth=1.0, zorder=2)
    for _, r in cand_rows.iterrows():
        gpt = gpd.GeoDataFrame(
            geometry=[gpd.points_from_xy([r.lon], [r.lat])[0]],
            crs="EPSG:4326",
        ).to_crs(CRS_MOROCCO)
        gpt.plot(ax=ax, color=PAL["orange"], markersize=40, marker="^", zorder=6)
        access_arrow(
            ax,
            nodes,
            r.get("entrance_node_id"),
            r.get("exit_node_id"),
            float(r.lon),
            float(r.lat),
        )
    ax.set_xlim(
        gpd.GeoSeries([bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO).total_bounds[0],
        gpd.GeoSeries([bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO).total_bounds[2],
    )
    ax.set_ylim(
        gpd.GeoSeries([bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO).total_bounds[1],
        gpd.GeoSeries([bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO).total_bounds[3],
    )
    ax.set_title(title, fontsize=6.5, pad=2)
    ax.set_aspect("equal", adjustable="box")
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(0.6)
        spine.set_edgecolor("#999999")
    ax.set_axis_off()


def fig_d05(out: Path) -> dict:
    cand = pd.read_csv(FE / "tables/dataset/D-T04_candidate_inventory.csv")
    cand["map_class"] = cand.apply(_cand_class, axis=1)
    matched = cand[cand["map_class"] != "unmatched"].copy()
    matched = matched[pd.to_numeric(matched["lon"], errors="coerce").notna()]
    nodes = load_road_nodes()
    style = {
        "retained_topology": ("^", PAL["orange"], 28, "Retained / topology OK"),
        "matched_other": ("^", PAL["blue"], 22, "Matched (not in headline pool)"),
        "opposite_only": ("x", PAL["grey"], 22, "Opposite carriageway only"),
    }
    fig = plt.figure(figsize=(COL_DOUBLE_IN, 4.2))
    ax = fig.add_axes([0.07, 0.11, 0.56, 0.82])
    plot_network_context(ax, mw_sample=3, trunk_sample=40, coastline=True)
    for cls, (marker, color, ms, _lbl) in style.items():
        sub = matched[matched.map_class == cls]
        if not len(sub):
            continue
        gdf = gpd.GeoDataFrame(
            sub,
            geometry=gpd.points_from_xy(sub.lon.astype(float), sub.lat.astype(float)),
            crs="EPSG:4326",
        )
        gdf.to_crs(CRS_MOROCCO).plot(ax=ax, color=color, markersize=ms, marker=marker, zorder=6)
        if cls == "retained_topology":
            for _, r in sub.iterrows():
                access_arrow(
                    ax,
                    nodes,
                    r.get("entrance_node_id"),
                    r.get("exit_node_id"),
                    float(r.lon),
                    float(r.lat),
                )
    from matplotlib.lines import Line2D

    handles = [
        Line2D([0], [0], marker=m, color="w", markerfacecolor=c, markersize=7, label=lbl)
        for m, c, _, lbl in style.values()
    ]
    handles.append(
        Line2D([0], [0], color=PAL["orange"], lw=1, ls="-", label="Entrance ramp (OSM probe)"),
    )
    handles.append(
        Line2D([0], [0], color=PAL["orange"], lw=1, ls="--", label="Exit ramp (OSM probe)"),
    )
    ax.legend(handles=handles, loc="upper right", frameon=True, fontsize=5, borderaxespad=0.4)
    attribution(
        ax,
        "19 ADM directional rows; 12 geocoded; 7 unmatched omitted. "
        "Benguerir AC (I3 ladder) has no separate ADM/OSM coordinate — shown in CA inset only.",
    )
    panel_label(ax, "(a)")

    beng = matched[matched.name_token.str.lower() == "benguerir"]
    lara = matched[matched.name_token.str.lower() == "larache"]
    _draw_candidate_inset(
        fig,
        (0.66, 0.54, 0.30, 0.38),
        beng,
        title="Benguerir CA (both carriageways)",
        radius_km=4.5,
    )
    fig.text(0.81, 0.52, "AC hypothetical\n(no sep. coord)", ha="center", fontsize=5, color=PAL["grey"])
    _draw_candidate_inset(
        fig,
        (0.66, 0.12, 0.30, 0.36),
        lara,
        title="Larache RT",
        radius_km=5.0,
    )
    return save_figure(fig, out, width_mm=180)


def fig_d06(out: Path) -> dict:
    prof_path = FE / "figures/dataset/source_data/D-Fig5_casa_agadir_shortest_profile.csv"
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.0))
    if prof_path.is_file():
        prof = pd.read_csv(prof_path)
        axes[0].plot(prof["distance_km"], prof["elevation_m"], color=PAL["blue"], lw=0.7)
        axes[0].set_xlabel("Cumulative distance (km)")
        axes[0].set_ylabel("Elevation (m, stored profile)")
        d_m = prof["distance_m"].astype(float).values
        z_m = prof["elevation_m"].astype(float).values
        grades = 100.0 * np.diff(z_m) / np.maximum(np.diff(d_m), 1.0)
        axes[1].hist(grades, bins=50, color=PAL["cyan"], edgecolor="white", range=(-12, 12))
        axes[1].set_xlabel("|grade| along profile samples (%)")
        axes[1].set_ylabel("Count")
    else:
        elev = pd.read_csv(FE / "tables/dataset/D-T05_elevation_by_mission.csv")
        sub = elev[elev["od_id"] == "casa_agadir"].iloc[0]
        axes[0].bar([0], [float(sub["cum_gain_m"])], label="cum gain m")
        axes[0].bar([1], [float(sub["max_abs_grade"]) * 100], label="max |grade| %")
        axes[0].legend(fontsize=6)
    panel_label(axes[0], "(a)")
    panel_label(axes[1], "(b)")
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