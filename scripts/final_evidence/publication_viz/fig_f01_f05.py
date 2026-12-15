"""Principal figures F01–F05."""
from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle, FancyArrow
from shapely.geometry import Point, box

from .access_geom import benguerir_ca_ac_rows, candidate_access_geoms, to_plot_gdf
from .geo import (
    CRS_MOROCCO,
    add_north_arrow,
    add_scale_bar_km,
    annotate_cities,
    attribution,
    draw_basemap,
    load_city_anchors,
    path_nodes_to_line,
    plot_network_context,
    plot_road_layers,
    plot_study_locator_inset,
    study_bounds,
    _edge_gdf_cached,
)
from .io_utils import bool_series, load_road_nodes, parse_node_path
from .paths import (
    DT02,
    DT04,
    I_MAP,
    I_ORDER,
    MR,
    PANEL,
    PANEL_RECIPROCAL,
    STRESSED_ODS,
)
from .style import COL_DOUBLE_IN, PAL, panel_label, save_figure, veh_label


def _od_label(od: str) -> str:
    parts = str(od).split("_")
    names = {
        "casa": "Casablanca",
        "agadir": "Agadir",
        "marrakech": "Marrakech",
        "tangier": "Tangier",
        "rabat": "Rabat",
        "fes": "Fès",
        "oujda": "Oujda",
    }
    if len(parts) == 2:
        return f"{names.get(parts[0], parts[0])} → {names.get(parts[1], parts[1])}"
    return od.replace("_", " ")


def fig_f01(out: Path) -> dict:
    """Study area + directional charging candidates with Benguerir/Larache insets."""
    cand = pd.read_csv(DT04)
    nodes = load_road_nodes()
    ca, ac = benguerir_ca_ac_rows(cand)
    retained = cand[cand["retained_in_headline_candidate_pool"] == True].copy()  # noqa: E712
    retained = retained[pd.to_numeric(retained["lon"], errors="coerce").notna()]
    lara = cand[
        (cand["name_token"].astype(str).str.lower() == "larache")
        & pd.to_numeric(cand["lon"], errors="coerce").notna()
    ]

    fig = plt.figure(figsize=(COL_DOUBLE_IN, 5.4))
    ax = fig.add_axes([0.04, 0.08, 0.58, 0.86])
    # Corridor-first: continuous 14-OD shortest paths as the study network.
    # Suppress raw OSM motorway dual-carriageway clutter (reads as broken at national scale).
    plot_network_context(
        ax,
        mw_sample=1,
        trunk_sample=4,  # light context only; corridors carry continuity
        coastline=True,
        primary=False,
        motorway=False,
        include_motorway_links=False,
        overlay_study_corridors=True,
        fit_to="corridors",
    )
    cities = load_city_anchors().to_crs(CRS_MOROCCO)
    # Keep Oujda in frame for the exclusion callout even though its ODs are not studied.
    if len(cities):
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
        cx = float(cities.geometry.x.max())
        cy = float(cities.geometry.y.max())
        ax.set_xlim(min(xmin, cities.geometry.x.min() - 40000), max(xmax, cx + 40000))
        ax.set_ylim(min(ymin, cities.geometry.y.min() - 40000), max(ymax, cy + 40000))
    main_c = cities[cities.name != "Oujda"]
    oujda_c = cities[cities.name == "Oujda"]
    if len(main_c):
        main_c.plot(ax=ax, color="#222", markersize=26, zorder=6, edgecolor="white", linewidth=0.5)
    if len(oujda_c):
        oujda_c.plot(ax=ax, color=PAL["grey"], markersize=16, zorder=6, edgecolor="white", linewidth=0.4)
    annotate_cities(ax, cities, fontsize=7.5)

    # Retained directional candidates (neutral); special sites overplotted below.
    special_lons = set()
    for row in (ca, ac):
        if row is not None and pd.notna(row.get("lon")):
            special_lons.add(round(float(row.lon), 5))
    if len(lara):
        special_lons.update(round(float(x), 5) for x in lara.lon.astype(float))
    other = retained[~retained.lon.astype(float).round(5).isin(special_lons)]
    if len(other):
        g = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy(other.lon.astype(float), other.lat.astype(float)), crs="EPSG:4326"
        )
        g.to_crs(CRS_MOROCCO).plot(
            ax=ax, color="#888888", marker="o", markersize=28, zorder=7, edgecolor="white", linewidth=0.4
        )

    # Benguerir CA / AC (separate inventory coordinates) and Larache
    for row, marker, color in [
        (ca, "^", "#D55E00"),
        (ac, "v", "#0072B2"),
    ]:
        if row is not None:
            g = gpd.GeoDataFrame(geometry=gpd.points_from_xy([float(row.lon)], [float(row.lat)]), crs="EPSG:4326")
            g.to_crs(CRS_MOROCCO).plot(ax=ax, color=color, marker=marker, markersize=70, zorder=8, edgecolor="white", linewidth=0.5)

    if len(lara):
        g = gpd.GeoDataFrame(
            geometry=gpd.points_from_xy(lara.lon.astype(float), lara.lat.astype(float)), crs="EPSG:4326"
        )
        g.to_crs(CRS_MOROCCO).plot(ax=ax, color="#009E73", marker="s", markersize=45, zorder=8, edgecolor="white", linewidth=0.4)

    if len(oujda_c):
        ax.annotate(
            "4 Oujda ODs\nexcluded",
            (oujda_c.geometry.x.iloc[0], oujda_c.geometry.y.iloc[0]),
            xytext=(-10, 18),
            textcoords="offset points",
            fontsize=6,
            color="#555",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#ccc", alpha=0.9),
        )

    add_scale_bar_km(ax, 100)
    add_north_arrow(ax, x_frac=0.93, y_frac=0.2)
    handles = [
        Line2D([0], [0], color="#1f4e79", lw=2.4, label="Study corridors (14 ODs)"),
        Line2D([0], [0], color="#a8b0b7", lw=1.0, label="Trunk context"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#888888", markersize=6, label="Retained candidate"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#D55E00", markersize=8, label="Benguerir CA"),
        Line2D([0], [0], marker="v", color="w", markerfacecolor="#0072B2", markersize=8, label="Benguerir AC"),
        Line2D([0], [0], marker="s", color="w", markerfacecolor="#009E73", markersize=7, label="Larache RT"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor="#222", markersize=6, label="City anchor"),
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=6, framealpha=0.92)
    attribution(ax, "Topological access ≠ verified HGV legality")
    panel_label(ax, "(a)")
    plot_study_locator_inset(fig, ax, rect=(0.05, 0.62, 0.18, 0.28))

    def _inset(rect, row, title, color):
        ax_i = fig.add_axes(rect)
        if row is None or pd.isna(row.get("lon")):
            ax_i.set_axis_off()
            return
        lon, lat = float(row.lon), float(row.lat)
        # Local window (~1.2 km) showing dual carriageways + facility access edges.
        pad = 0.012
        bbox = box(lon - pad, lat - pad * 1.15, lon + pad, lat + pad * 1.15)
        clip = gpd.GeoDataFrame(geometry=[bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO)
        ax_i.set_facecolor("#e8f2f8")
        mw = _edge_gdf_cached("motorway", 1).to_crs(CRS_MOROCCO)
        clipped = gpd.clip(mw, clip)
        if clipped is not None and len(clipped) and not clipped.empty:
            clipped.plot(ax=ax_i, color="#ffffff", linewidth=3.2, zorder=2)
            clipped.plot(ax=ax_i, color="#1f4e79", linewidth=1.8, zorder=3)
        # Also show motorway_link if present in expanded cache context via primary=False motorway only.
        geoms = candidate_access_geoms(row, nodes)
        if geoms["entrance"] is not None:
            eg = to_plot_gdf(geoms["entrance"])
            if len(eg) and not eg.empty:
                eg.plot(ax=ax_i, color="#E69F00", linewidth=3.2, zorder=5)
        if geoms["exit"] is not None:
            xg = to_plot_gdf(geoms["exit"])
            if len(xg) and not xg.empty:
                xg.plot(ax=ax_i, color="#56B4E9", linewidth=3.0, linestyle="--", zorder=5)
        if geoms["site"] is not None:
            sg = to_plot_gdf(geoms["site"])
            if len(sg) and not sg.empty:
                sg.plot(ax=ax_i, color=color, marker="^", markersize=90, zorder=7, edgecolor="white", linewidth=0.6)
        xmin, ymin, xmax, ymax = clip.total_bounds
        ax_i.set_xlim(xmin, xmax)
        ax_i.set_ylim(ymin, ymax)
        ax_i.set_aspect("equal", adjustable="box")
        ax_i.set_title(title, fontsize=7, pad=2)
        ax_i.set_xticks([])
        ax_i.set_yticks([])
        for spine in ax_i.spines.values():
            spine.set_edgecolor("#888")
            spine.set_linewidth(0.7)

    _inset((0.66, 0.58, 0.30, 0.34), ca, "(b) Benguerir CA — Casa→Agadir", "#D55E00")
    _inset((0.66, 0.12, 0.30, 0.34), ac, "(c) Benguerir AC — Agadir→Casa", "#0072B2")
    fig.text(0.81, 0.48, "Solid = entrance edges · Dashed = exit edges\n(from D-T04 edge IDs)", ha="center", fontsize=5.5, color="#555")
    return save_figure(fig, out, width_mm=180)


def fig_f02(out: Path) -> dict:
    """Dataset construction: counts + local decision-arc contraction example."""
    stats = pd.read_csv(DT02)
    nodes = load_road_nodes()
    dg = json.loads((MR / "decision_graph.json").read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.6), gridspec_kw={"width_ratios": [1.05, 1.15]})

    order = ["motorway_only", "expanded_motorway_trunk_primary", "decision_graph"]
    labels = ["Motorway", "Expanded", "Decision"]
    sub = stats.set_index("network").reindex(order)
    x = np.arange(3)
    w = 0.35
    nodes_k = sub["n_nodes"].astype(float).to_numpy()
    edges_k = sub["n_edges"].astype(float).to_numpy()
    axes[0].bar(x - w / 2, nodes_k / 1e3, width=w, color=PAL["blue"], label="Nodes")
    axes[0].bar(x + w / 2, edges_k / 1e3, width=w, color=PAL["orange"], label="Arcs")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_ylabel("Count × 10³")
    axes[0].legend(frameon=False, fontsize=7)
    # Decision graph is tiny vs expanded — annotate absolute counts so it is not invisible.
    for i, lab in enumerate(labels):
        n_n = int(nodes_k[i]) if np.isfinite(nodes_k[i]) else 0
        n_e = int(edges_k[i]) if np.isfinite(edges_k[i]) else 0
        if lab == "Decision":
            axes[0].annotate(
                f"{n_n} nodes\n{n_e} arcs",
                xy=(i, max(n_n, n_e) / 1e3 + 8),
                ha="center",
                va="bottom",
                fontsize=6.5,
                color="#333",
            )
    axes[0].text(
        0.02,
        0.97,
        "18 OD · 36 path records · 14 headline",
        transform=axes[0].transAxes,
        fontsize=6.5,
        va="top",
    )
    axes[0].spines["top"].set_visible(False)
    axes[0].spines["right"].set_visible(False)
    panel_label(axes[0], "(a)")

    # Local contraction near Rabat using one decision arc with many OSM edges
    ax = axes[1]
    draw_basemap(ax)
    # pick longest OSM path among decision arcs near Atlantic corridor
    best = None
    for arc in dg.get("arcs", []):
        pn = arc.get("path_nodes") or []
        if len(pn) > 40:
            best = arc
            break
    if best is None and dg.get("arcs"):
        best = max(dg["arcs"], key=lambda a: len(a.get("path_nodes") or []))
    if best:
        pn = best.get("path_nodes") or []
        line = path_nodes_to_line(nodes, pn)
        if line is not None:
            gdf = gpd.GeoDataFrame(geometry=[line], crs="EPSG:4326").to_crs(CRS_MOROCCO)
            # zoom to arc
            xmin, ymin, xmax, ymax = gdf.total_bounds
            pad_x = (xmax - xmin) * 0.25 + 2000
            pad_y = (ymax - ymin) * 0.25 + 2000
            ax.set_xlim(xmin - pad_x, xmax + pad_x)
            ax.set_ylim(ymin - pad_y, ymax + pad_y)
            # underlying motorway
            mw = _edge_gdf_cached("motorway", 1).to_crs(CRS_MOROCCO)
            clip = box(xmin - pad_x, ymin - pad_y, xmax + pad_x, ymax + pad_y)
            clipped_mw = gpd.clip(mw, gpd.GeoDataFrame(geometry=[clip], crs=CRS_MOROCCO))
            if clipped_mw is not None and len(clipped_mw) and not clipped_mw.empty:
                clipped_mw.plot(ax=ax, color="#c5cdd4", linewidth=0.5, zorder=1)
            if len(gdf) and not gdf.empty:
                gdf.plot(ax=ax, color="#0072B2", linewidth=2.0, zorder=3)
            # intermediate OSM nodes
            idc = "osm_node_id"
            xy = nodes.set_index(idc)
            pts = []
            for nid in pn[:: max(1, len(pn) // 25)]:
                try:
                    r = xy.loc[int(nid)]
                    pts.append(Point(float(r.lon), float(r.lat)))
                except KeyError:
                    continue
            if pts:
                gpd.GeoDataFrame(geometry=pts, crs="EPSG:4326").to_crs(CRS_MOROCCO).plot(
                    ax=ax, color="#999", markersize=6, zorder=4
                )
            ends = []
            for nid in (pn[0], pn[-1]):
                try:
                    r = xy.loc[int(nid)]
                    ends.append(Point(float(r.lon), float(r.lat)))
                except KeyError:
                    pass
            if ends:
                gpd.GeoDataFrame(geometry=ends, crs="EPSG:4326").to_crs(CRS_MOROCCO).plot(
                    ax=ax, color="#D55E00", markersize=28, zorder=5, edgecolor="white", linewidth=0.5
                )
    ax.set_axis_off()
    ax.set_title("Local reduction: OSM nodes → retained decision endpoints", fontsize=7.5)
    ax.legend(
        handles=[
            Line2D([0], [0], color="#0072B2", lw=2, label="Decision arc geometry"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#999", markersize=5, label="Intermediate OSM nodes"),
            Line2D([0], [0], marker="o", color="w", markerfacecolor="#D55E00", markersize=7, label="Retained endpoints"),
        ],
        loc="lower left",
        fontsize=5.5,
        frameon=True,
    )
    panel_label(ax, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f03(out: Path) -> dict:
    """Engineering schematic of modeled vehicle energy architecture (Configuration A)."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.4), gridspec_kw={"width_ratios": [1.35, 1]})
    ax = axes[0]
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#eef6fc", ec="#0072B2"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.15", fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7.5, fontweight="medium")

    def arrow(x1, y1, x2, y2, color="#333"):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.2))

    box(0.3, 3.4, 2.2, 1.2, "External\nCCS charge")
    box(3.2, 3.4, 2.4, 1.2, "Tractor\nbattery")
    box(6.4, 5.4, 2.4, 1.2, "Traction\ndrivetrain")
    box(6.4, 3.4, 2.4, 1.2, "Auxiliaries")
    box(6.4, 1.4, 2.4, 1.2, "Refrigeration\n(config. A)")
    box(9.6, 5.4, 2.0, 1.2, "Regen\nto battery", fc="#fff4e8", ec="#D55E00")
    arrow(2.5, 4.0, 3.2, 4.0)
    arrow(5.6, 4.0, 6.4, 6.0)
    arrow(5.6, 4.0, 6.4, 4.0)
    arrow(5.6, 4.0, 6.4, 2.0)
    arrow(8.8, 6.0, 9.6, 6.0, color="#D55E00")
    arrow(9.6, 5.4, 5.6, 4.6, color="#D55E00")
    ax.text(6.0, 7.4, "Configuration A — modeled energy flows", ha="center", fontsize=8, fontweight="bold")
    ax.text(0.3, 0.4, "Manufacturer vs assumed parameters: see vehicle table", fontsize=5.5, color="#555")
    panel_label(ax, "(a)")

    # compact taper sketch from research envelope (illustrative shape, labeled as model)
    ax2 = axes[1]
    soc = np.linspace(0, 1, 50)
    # conservative CCS taper factor shape used in research (qualitative panel)
    taper = np.where(soc < 0.8, 1.0, np.maximum(0.15, 1.0 - 2.5 * (soc - 0.8)))
    ax2.plot(soc * 100, taper, color=PAL["blue"], lw=2.0, label="eActros CCS envelope")
    ax2.plot(soc * 100, np.where(soc < 0.8, 1.0, np.maximum(0.2, 1.0 - 2.0 * (soc - 0.8))), color=PAL["orange"], lw=2.0, ls="--", label="Volvo CCS envelope")
    ax2.set_xlabel("SOC (%)")
    ax2.set_ylabel("Relative charge power (−)")
    ax2.set_xlim(0, 100)
    ax2.set_ylim(0, 1.15)
    ax2.legend(frameon=False, fontsize=6)
    ax2.set_title("Model taper envelopes (research)", fontsize=8)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    panel_label(ax2, "(b)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_f04(out: Path, panel: pd.DataFrame) -> dict:
    """Infrastructure coverage: served ODs / 14 by vehicle × policy."""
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
                ax.text(float(x), float(y) + 0.25, str(int(y)), ha="center", va="bottom", fontsize=7, color=color)
        ax.set_xticks(xs)
        ax.set_xticklabels(I_ORDER)
        ax.set_ylim(0, 15)
        ax.set_ylabel("Served directional ODs / 14")
        ax.set_title("Common 80% SOC" if scen == "common_soc_80" else "Mixed stressed dispatch", fontsize=8)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=False, fontsize=7, loc="lower right")
        panel_label(ax, lab)
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def first_served_matrix(panel: pd.DataFrame, scen: str) -> tuple[pd.DataFrame, list[str]]:
    """Return OD×vehicle first-served infra; verify nesting."""
    sub = panel[panel["soc_scenario"] == scen]
    ods: list[str] = []
    for a, b in PANEL_RECIPROCAL:
        ods.extend([a, b])
    vehs = sorted(sub["vehicle_key"].unique())
    data = {veh_label(v): [] for v in vehs}
    regressions = []
    for od in ods:
        for veh in vehs:
            levels = []
            for infra in I_ORDER:
                hit = sub[(sub.vehicle_key == veh) & (sub.od_id == od) & (sub.infra_tag == infra)]
                if not len(hit):
                    levels.append(None)
                else:
                    levels.append(bool(bool_series(hit["operationally_served"]).iloc[0]))
            first = "—"
            seen = False
            for i, v in enumerate(levels):
                if v is True and first == "—":
                    first = I_ORDER[i]
                if seen and v is False:
                    regressions.append((veh, od, I_ORDER[i]))
                if v:
                    seen = True
            data[veh_label(veh)].append(first)
    if regressions:
        raise RuntimeError(f"Nesting regressions in {scen}: {regressions[:5]}")
    df = pd.DataFrame(data, index=[_od_label(o) for o in ods])
    return df, ods


def fig_f05(out: Path, panel: pd.DataFrame) -> dict:
    """Compressed first-served infrastructure matrix (nesting-verified)."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 5.0), sharey=True)
    cmap = {"I0": "#009E73", "I1": "#56B4E9", "I2": "#0072B2", "I3": "#CC79A7", "—": "#f0f0f0"}
    for ax, scen, lab in zip(axes, ["common_soc_80", "stressed_mixed"], ["(a)", "(b)"]):
        mat, _ = first_served_matrix(panel, scen)
        n_r, n_c = mat.shape
        for i in range(n_r):
            for j in range(n_c):
                val = mat.iloc[i, j]
                ax.add_patch(
                    plt.Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=cmap.get(val, "#ddd"), edgecolor="white", lw=0.8)
                )
                ax.text(j, i, val, ha="center", va="center", fontsize=7, fontweight="medium", color="#111" if val != "—" else "#888")
        ax.set_xticks(range(n_c))
        ax.set_xticklabels(mat.columns, fontsize=8)
        ax.set_yticks(range(n_r))
        ax.set_yticklabels(mat.index, fontsize=6.5)
        ax.set_xlim(-0.5, n_c - 0.5)
        ax.set_ylim(n_r - 0.5, -0.5)
        ax.set_title("Common 80% SOC" if "common" in scen else "Mixed stressed policy", fontsize=8)
        # stressed OD emphasis
        for i, od in enumerate(mat.index):
            raw = [a for a, b in PANEL_RECIPROCAL for x in (a, b)][i] if i < 14 else ""
        panel_label(ax, lab)
    handles = [Line2D([0], [0], marker="s", color="w", markerfacecolor=c, markersize=9, label=k) for k, c in cmap.items()]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return save_figure(fig, out, width_mm=180)


def render_f01_f05(fig_dir: Path, panel: pd.DataFrame) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    return {
        "F01_study_area_charging.png": fig_f01(fig_dir / "F01_study_area_charging.png"),
        "F02_dataset_decision_graph.png": fig_f02(fig_dir / "F02_dataset_decision_graph.png"),
        "F03_vehicle_architecture.png": fig_f03(fig_dir / "F03_vehicle_architecture.png"),
        "F04_infrastructure_coverage.png": fig_f04(fig_dir / "F04_infrastructure_coverage.png", panel),
        "F05_first_served_matrix.png": fig_f05(fig_dir / "F05_first_served_matrix.png", panel),
    }
