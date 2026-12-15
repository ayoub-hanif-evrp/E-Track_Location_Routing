"""Geospatial helpers for publication maps (projected Morocco CRS)."""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Iterable

import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from shapely.geometry import LineString, Point, box

from .io_utils import load_road_edges, load_road_nodes
from .paths import MR
from .style import PAL

CRS_GEO = "EPSG:4326"
CRS_MOROCCO = "EPSG:26192"  # Morocco / Nord Maroc — metric scale bars
NE_50M = "https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip"
NE_110M = "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"


def study_bounds() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=[box(-9.85, 30.15, -1.55, 36.05)], crs=CRS_GEO)


@lru_cache(maxsize=1)
def morocco_outline(*, resolution: str = "50m") -> gpd.GeoDataFrame:
    urls = [NE_50M, NE_110M] if resolution == "50m" else [NE_110M, NE_50M]
    for url in urls:
        try:
            world = gpd.read_file(url)
            name_col = "ADMIN" if "ADMIN" in world.columns else "name"
            ma = world[world[name_col] == "Morocco"]
            if len(ma):
                return ma.to_crs(CRS_GEO)
        except OSError:
            continue
    return gpd.GeoDataFrame(geometry=[box(-17.1, 21.5, -1.0, 35.8)], crs=CRS_GEO)


def load_city_anchors() -> gpd.GeoDataFrame:
    anchors = json.loads((MR / "build_manifest.json").read_text(encoding="utf-8"))["anchors"]
    nodes = load_road_nodes().set_index("osm_node_id")
    rows = []
    for name, key in [
        ("Tangier", "tangier"),
        ("Rabat", "rabat"),
        ("Casablanca", "casablanca"),
        ("Fès", "fes"),
        ("Oujda", "oujda"),
        ("Marrakech", "marrakech"),
        ("Agadir", "agadir"),
    ]:
        nid = int(anchors[key])
        r = nodes.loc[nid]
        rows.append({"name": name, "osm_node_id": nid, "lon": float(r.lon), "lat": float(r.lat)})
    df = pd.DataFrame(rows)
    return gpd.GeoDataFrame(df, geometry=[Point(xy) for xy in zip(df.lon, df.lat)], crs=CRS_GEO)


@lru_cache(maxsize=8)
def _edge_gdf_cached(highway_key: str, sample_every: int) -> gpd.GeoDataFrame:
    nodes = load_road_nodes()
    edges = load_road_edges()
    classes = {
        "motorway": {"motorway", "motorway_link"},
        "trunk": {"trunk", "trunk_link"},
        "primary": {"primary", "primary_link"},
        "expanded": {
            "motorway",
            "motorway_link",
            "trunk",
            "trunk_link",
            "primary",
            "primary_link",
        },
    }[highway_key]
    return edges_to_gdf(nodes, edges, highway_in=classes, sample_every=sample_every)


def edges_to_gdf(
    nodes: pd.DataFrame,
    edges: pd.DataFrame,
    *,
    highway_in: set[str] | None = None,
    sample_every: int = 1,
) -> gpd.GeoDataFrame:
    id_col = "osm_node_id" if "osm_node_id" in nodes.columns else "node_id"
    xy = nodes.set_index(id_col)[["lon", "lat"]]
    e = edges if highway_in is None else edges[edges["highway"].isin(highway_in)]
    if sample_every > 1:
        e = e.iloc[::sample_every]
    u = e["u"].astype(int).to_numpy()
    v = e["v"].astype(int).to_numpy()
    try:
        a = xy.loc[u]
        b = xy.loc[v]
        ok = np.ones(len(e), dtype=bool)
    except KeyError:
        # fall back to row loop when some node ids missing
        geoms, keep = [], []
        for i, r in e.iterrows():
            try:
                pa = xy.loc[int(r.u)]
                pb = xy.loc[int(r.v)]
            except (KeyError, ValueError, TypeError):
                continue
            geoms.append(LineString([(float(pa.lon), float(pa.lat)), (float(pb.lon), float(pb.lat))]))
            keep.append(i)
        g = e.loc[keep].copy()
        return gpd.GeoDataFrame(g, geometry=geoms, crs=CRS_GEO)

    # vectorized where possible — still build LineStrings
    geoms = [
        LineString([(float(lon1), float(lat1)), (float(lon2), float(lat2))])
        for lon1, lat1, lon2, lat2 in zip(
            a["lon"].to_numpy(), a["lat"].to_numpy(), b["lon"].to_numpy(), b["lat"].to_numpy()
        )
    ]
    g = e.copy()
    return gpd.GeoDataFrame(g, geometry=geoms, crs=CRS_GEO)


def path_nodes_to_line(nodes: pd.DataFrame, npath: Iterable[int]) -> LineString | None:
    id_col = "osm_node_id" if "osm_node_id" in nodes.columns else "node_id"
    xy = nodes.set_index(id_col)[["lon", "lat"]]
    coords = []
    for nid in npath:
        try:
            r = xy.loc[int(nid)]
        except KeyError:
            continue
        coords.append((float(r.lon), float(r.lat)))
    if len(coords) < 2:
        return None
    return LineString(coords)


def draw_basemap(ax, *, clip: bool = True) -> None:
    """Soft land/ocean basemap in Morocco projected CRS."""
    bounds = study_bounds().to_crs(CRS_MOROCCO)
    xmin, ymin, xmax, ymax = bounds.total_bounds
    clip_poly = box(xmin, ymin, xmax, ymax)
    ma = morocco_outline(resolution="50m").to_crs(CRS_MOROCCO)
    # Ocean first
    ax.set_facecolor("#e8f2f8")
    try:
        land = ma.geometry.intersection(clip_poly) if clip else ma.geometry
        land_gdf = gpd.GeoDataFrame(geometry=land, crs=CRS_MOROCCO)
        land_gdf = land_gdf[~land_gdf.geometry.is_empty & land_gdf.geometry.notna()]
        if len(land_gdf):
            land_gdf.plot(
                ax=ax,
                facecolor="#f4f1ea",
                edgecolor="#9aa3a8",
                linewidth=0.45,
                zorder=0,
            )
    except Exception:  # noqa: BLE001
        ax.add_patch(
            mpatches.Rectangle(
                (xmin, ymin),
                xmax - xmin,
                ymax - ymin,
                facecolor="#f4f1ea",
                edgecolor="none",
                zorder=0,
                transform=ax.transData,
            )
        )
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)


def plot_road_layers(
    ax,
    *,
    motorway: bool = True,
    trunk: bool = True,
    primary: bool = False,
    mw_sample: int = 1,
    trunk_sample: int = 8,
    primary_sample: int = 40,
) -> None:
    """Visual hierarchy: pale primary → trunk → motorway casing + core."""
    if primary:
        pr = _edge_gdf_cached("primary", primary_sample).to_crs(CRS_MOROCCO)
        if len(pr) and not pr.empty:
            pr.plot(ax=ax, color="#d9d4cc", linewidth=0.22, zorder=1)
    if trunk:
        tr = _edge_gdf_cached("trunk", trunk_sample).to_crs(CRS_MOROCCO)
        if len(tr) and not tr.empty:
            tr.plot(ax=ax, color="#b8b0a4", linewidth=0.35, zorder=2)
    if motorway:
        mw = _edge_gdf_cached("motorway", mw_sample).to_crs(CRS_MOROCCO)
        if len(mw) and not mw.empty:
            # casing then core for journal look
            mw.plot(ax=ax, color="#ffffff", linewidth=1.55, zorder=3)
            mw.plot(ax=ax, color="#1f4e79", linewidth=0.85, zorder=4)


def plot_network_context(
    ax,
    *,
    mw_sample: int = 1,
    trunk_sample: int = 8,
    coastline: bool = True,
    primary: bool = False,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    if coastline:
        draw_basemap(ax)
    else:
        bounds = study_bounds().to_crs(CRS_MOROCCO)
        ax.set_xlim(bounds.total_bounds[0], bounds.total_bounds[2])
        ax.set_ylim(bounds.total_bounds[1], bounds.total_bounds[3])
        ax.set_facecolor("#fafafa")
    plot_road_layers(
        ax,
        motorway=True,
        trunk=True,
        primary=primary,
        mw_sample=mw_sample,
        trunk_sample=trunk_sample,
    )
    ax.set_axis_off()
    mw = _edge_gdf_cached("motorway", mw_sample)
    tr = _edge_gdf_cached("trunk", trunk_sample)
    return mw, tr


_CITY_OFFSETS = {
    "Tangier": (6, 5),
    "Rabat": (-36, -4),
    "Casablanca": (6, -12),
    "Fès": (6, 6),
    "Oujda": (6, 6),
    "Marrakech": (-42, -2),
    "Agadir": (-6, 14),
}


def annotate_cities(ax, cities: gpd.GeoDataFrame, *, fontsize: int = 8, weight: str = "semibold") -> None:
    for _, r in cities.iterrows():
        dx, dy = _CITY_OFFSETS.get(r["name"], (4, 4))
        ax.annotate(
            r["name"],
            (r.geometry.x, r.geometry.y),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=fontsize,
            fontweight=weight,
            color="#1a1a1a",
            ha="left",
            va="bottom",
            zorder=8,
        )


def plot_locator(ax) -> None:
    ma = morocco_outline(resolution="50m")
    study = study_bounds()
    ma.plot(ax=ax, facecolor="#f4f1ea", edgecolor="#555555", linewidth=0.7, zorder=1)
    study.plot(ax=ax, facecolor="#0072B233", edgecolor=PAL["blue"], linewidth=1.5, zorder=3)
    ax.set_xlim(-18.5, 0.5)
    ax.set_ylim(20.5, 37.5)
    ax.set_aspect("equal")
    ax.set_axis_off()


def plot_study_locator_inset(fig, parent_ax, *, rect=(0.015, 0.55, 0.22, 0.40)) -> plt.Axes:
    ax_ins = fig.add_axes(rect)
    plot_locator(ax_ins)
    ax_ins.text(0.06, 0.94, "(a)", transform=ax_ins.transAxes, fontsize=10, fontweight="bold", va="top")
    for spine in ax_ins.spines.values():
        spine.set_edgecolor("#888888")
        spine.set_linewidth(0.6)
    return ax_ins


def add_north_arrow(ax, *, x_frac: float = 0.93, y_frac: float = 0.88) -> None:
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    x = xmin + (xmax - xmin) * x_frac
    y = ymin + (ymax - ymin) * y_frac
    dy = (ymax - ymin) * 0.06
    ax.annotate(
        "",
        xy=(x, y + dy),
        xytext=(x, y),
        arrowprops=dict(arrowstyle="-|>", color="k", lw=1.2),
        zorder=25,
    )
    ax.text(x, y + dy * 1.15, "N", ha="center", va="bottom", fontsize=8, fontweight="bold", zorder=25)


def add_scale_bar_km(ax, length_km: float = 100.0, y_frac: float = 0.07) -> None:
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    x0 = xmin + (xmax - xmin) * 0.07
    y0 = ymin + (ymax - ymin) * y_frac
    length_m = length_km * 1000.0
    # bar with end ticks
    ax.plot([x0, x0 + length_m], [y0, y0], color="k", lw=2.2, solid_capstyle="butt", zorder=20)
    tick = (ymax - ymin) * 0.012
    for xx in (x0, x0 + length_m / 2, x0 + length_m):
        ax.plot([xx, xx], [y0 - tick, y0 + tick], color="k", lw=1.2, zorder=20)
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (x0 - (xmax - xmin) * 0.01, y0 - tick * 2.2),
            length_m + (xmax - xmin) * 0.02,
            tick * 5.5,
            boxstyle="round,pad=0.0,rounding_size=2000",
            facecolor="white",
            edgecolor="none",
            alpha=0.75,
            zorder=19,
        )
    )
    ax.text(
        x0 + length_m / 2,
        y0 + tick * 2.0,
        f"{length_km:.0f} km",
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="medium",
        zorder=21,
    )


def attribution(ax, extra: str = "") -> None:
    txt = "© OpenStreetMap contributors (ODbL) · Hypothetical chargers · HGV access not field-verified"
    if extra:
        txt += " · " + extra
    ax.text(
        0.01,
        0.015,
        txt,
        transform=ax.transAxes,
        fontsize=5.5,
        va="bottom",
        ha="left",
        zorder=30,
        color="#444444",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="none", alpha=0.85),
    )


def access_arrow(
    ax,
    nodes: pd.DataFrame,
    entrance_node_id: float | int | None,
    exit_node_id: float | int | None,
    site_lon: float,
    site_lat: float,
    *,
    crs_plot: str = CRS_MOROCCO,
    color: str = PAL["orange"],
) -> None:
    id_col = "osm_node_id" if "osm_node_id" in nodes.columns else "node_id"
    xy = nodes.set_index(id_col)[["lon", "lat"]]
    site = gpd.GeoSeries([Point(site_lon, site_lat)], crs=CRS_GEO).to_crs(crs_plot).iloc[0]
    for nid, style in ((entrance_node_id, "-"), (exit_node_id, "--")):
        if pd.isna(nid):
            continue
        try:
            n = xy.loc[int(nid)]
        except (KeyError, ValueError, TypeError):
            continue
        p = gpd.GeoSeries([Point(float(n.lon), float(n.lat))], crs=CRS_GEO).to_crs(crs_plot).iloc[0]
        ax.plot([p.x, site.x], [p.y, site.y], color=color, lw=0.9, ls=style, zorder=5, alpha=0.9)


def road_legend_handles() -> list:
    return [
        Line2D([0], [0], color="#1f4e79", lw=2.0, label="Motorway"),
        Line2D([0], [0], color="#b8b0a4", lw=1.2, label="Trunk"),
        Line2D([0], [0], color="#d9d4cc", lw=0.8, label="Primary"),
    ]
