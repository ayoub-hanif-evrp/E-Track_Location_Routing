"""Geospatial helpers for publication maps."""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Iterable

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from shapely.geometry import LineString, Point, box

from .io_utils import load_road_edges, load_road_nodes
from .paths import MR, ROOT
from .style import PAL

CRS_GEO = "EPSG:4326"
CRS_MOROCCO = "EPSG:26192"  # Morocco / Lambert zone II — metric for scale bars
NE_COUNTRIES_URL = "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"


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
    geoms, keep = [], []
    for i, r in e.iterrows():
        try:
            a = xy.loc[int(r.u)]
            b = xy.loc[int(r.v)]
        except (KeyError, ValueError, TypeError):
            continue
        geoms.append(LineString([(float(a.lon), float(a.lat)), (float(b.lon), float(b.lat))]))
        keep.append(i)
    g = e.loc[keep].copy()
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


def study_bounds() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=[box(-9.9, 30.1, -1.6, 36.0)], crs=CRS_GEO)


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


@lru_cache(maxsize=1)
def morocco_outline() -> gpd.GeoDataFrame:
    try:
        world = gpd.read_file(NE_COUNTRIES_URL)
        ma = world[world["ADMIN"] == "Morocco"]
        if len(ma):
            return ma.to_crs(CRS_GEO)
    except OSError:
        pass
    return gpd.GeoDataFrame(geometry=[box(-17.1, 21.5, -1.0, 35.8)], crs=CRS_GEO)


def plot_network_context(
    ax,
    *,
    mw_sample: int = 2,
    trunk_sample: int = 30,
    coastline: bool = True,
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    nodes = load_road_nodes()
    edges = load_road_edges()
    mw = edges_to_gdf(
        nodes,
        edges,
        highway_in={"motorway", "motorway_link"},
        sample_every=mw_sample,
    )
    tr = edges_to_gdf(
        nodes,
        edges,
        highway_in={"trunk", "trunk_link", "primary", "primary_link"},
        sample_every=trunk_sample,
    )
    bounds = study_bounds().to_crs(CRS_MOROCCO)
    if coastline:
        ma = morocco_outline().to_crs(CRS_MOROCCO)
        clip = box(*bounds.total_bounds)
        try:
            land = ma.geometry.intersection(clip)
            gpd.GeoDataFrame(geometry=land, crs=CRS_MOROCCO).plot(
                ax=ax, facecolor=PAL["land"], edgecolor="#bbbbbb", linewidth=0.35, zorder=0
            )
            union = ma.geometry.union_all() if hasattr(ma.geometry, "union_all") else ma.geometry.unary_union
            ocean = clip.difference(union)
            if not ocean.is_empty:
                gpd.GeoDataFrame(geometry=[ocean], crs=CRS_MOROCCO).plot(
                    ax=ax, facecolor=PAL["water"], edgecolor="none", zorder=0
                )
        except Exception:  # noqa: BLE001
            ax.set_facecolor(PAL["land"])
    for gdf, color, lw, z in [
        (tr, "#cccccc", 0.25, 1),
        (mw, "#0072B2", 0.55, 2),
    ]:
        g = gdf.to_crs(CRS_MOROCCO)
        g.plot(ax=ax, color=color, linewidth=lw, zorder=z)
    ax.set_xlim(bounds.total_bounds[0], bounds.total_bounds[2])
    ax.set_ylim(bounds.total_bounds[1], bounds.total_bounds[3])
    ax.set_axis_off()
    return mw, tr


def plot_locator(ax) -> None:
    """NW Africa locator: Natural Earth Morocco outline and study extent."""
    ma = morocco_outline()
    study = study_bounds()
    ma.plot(ax=ax, facecolor="#f0f0f0", edgecolor="#666666", linewidth=0.6, zorder=1)
    study.plot(ax=ax, facecolor="none", edgecolor=PAL["blue"], linewidth=1.4, zorder=3)
    xmin, ymin, xmax, ymax = -19.5, 20.0, 1.0, 38.5
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_axis_off()
    ax.text(0.02, 0.04, "Natural Earth 1:110m (display)", transform=ax.transAxes, fontsize=5, color="#666666")


# City label offsets (points) tuned to reduce overlap on regional map.
_CITY_OFFSETS = {
    "Tangier": (5, 4),
    "Rabat": (-28, -6),
    "Casablanca": (5, -10),
    "Fès": (5, 5),
    "Oujda": (5, 5),
    "Marrakech": (-34, -4),
    "Agadir": (-8, 14),
}


def annotate_cities(ax, cities: gpd.GeoDataFrame) -> None:
    for _, r in cities.iterrows():
        dx, dy = _CITY_OFFSETS.get(r["name"], (3, 3))
        ax.annotate(
            r["name"],
            (r.geometry.x, r.geometry.y),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=7,
            ha="left",
            va="bottom",
            zorder=7,
        )


def plot_study_locator_inset(fig, parent_ax, *, rect=(0.02, 0.58, 0.20, 0.36)) -> plt.Axes:
    ax_ins = fig.add_axes(rect)
    plot_locator(ax_ins)
    ax_ins.text(0.05, 0.92, "(a)", transform=ax_ins.transAxes, fontsize=9, fontweight="bold", va="top")
    return ax_ins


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
    """Directed entrance/exit segments toward a matched site (when node IDs exist)."""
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
        ax.plot(
            [p.x, site.x],
            [p.y, site.y],
            color=color,
            lw=0.7,
            ls=style,
            zorder=5,
            alpha=0.85,
        )


def add_scale_bar_km(ax, length_km: float = 100.0, y_frac: float = 0.06) -> None:
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    x0 = xmin + (xmax - xmin) * 0.08
    y0 = ymin + (ymax - ymin) * y_frac
    length_m = length_km * 1000.0
    ax.plot([x0, x0 + length_m], [y0, y0], color="k", lw=2.0, solid_capstyle="butt", zorder=20)
    ax.text(x0 + length_m / 2, y0 + (ymax - ymin) * 0.015, f"{length_km:.0f} km", ha="center", va="bottom", fontsize=7)


def attribution(ax, extra: str = "") -> None:
    txt = (
        "Road geometry © OpenStreetMap contributors (ODbL). "
        "Hypothetical chargers; HGV access not field-verified."
    )
    if extra:
        txt += " " + extra
    ax.text(0.01, 0.01, txt, transform=ax.transAxes, fontsize=5.5, va="bottom", ha="left", zorder=30)