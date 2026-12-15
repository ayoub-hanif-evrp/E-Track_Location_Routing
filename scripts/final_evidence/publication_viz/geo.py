"""Geospatial helpers for publication maps (projected Morocco CRS).

Motorways and trunks are drawn from OSM ``geometry_wkt`` (not node–node chords)
so carriageways stay continuous. Sampling is never applied to motorways.
"""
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
from shapely import wkt as shapely_wkt
from shapely.geometry import LineString, Point, box
from shapely.ops import linemerge, unary_union

from .io_utils import load_road_edges, load_road_nodes, parse_node_path
from .paths import MR
from .style import PAL

CRS_GEO = "EPSG:4326"
CRS_MOROCCO = "EPSG:26192"  # Morocco / Nord Maroc — metric scale bars
NE_50M = "https://naciscdn.org/naturalearth/50m/cultural/ne_50m_admin_0_countries.zip"
NE_110M = "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"


def study_bounds() -> gpd.GeoDataFrame:
    # Tight around headline corridors (Atlantic + Tangier–Oujda axis); not full Sahara.
    return gpd.GeoDataFrame(geometry=[box(-9.95, 30.05, -1.45, 36.15)], crs=CRS_GEO)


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


def _parse_wkt_series(series: pd.Series) -> list:
    out = []
    for s in series.astype(str):
        try:
            out.append(shapely_wkt.loads(s))
        except Exception:  # noqa: BLE001
            out.append(None)
    return out


def edges_to_gdf(
    nodes: pd.DataFrame,
    edges: pd.DataFrame,
    *,
    highway_in: set[str] | None = None,
    sample_every: int = 1,
    prefer_wkt: bool = True,
) -> gpd.GeoDataFrame:
    """Build edge GeoDataFrame. Prefer OSM WKT polylines for continuous roads."""
    e = edges if highway_in is None else edges[edges["highway"].isin(highway_in)].copy()
    if sample_every > 1:
        e = e.iloc[::sample_every].copy()
    if prefer_wkt and "geometry_wkt" in e.columns and len(e):
        geoms = _parse_wkt_series(e["geometry_wkt"])
        g = e.copy()
        gdf = gpd.GeoDataFrame(g, geometry=geoms, crs=CRS_GEO)
        gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]
        return gdf

    # Fallback: node–node chords (last resort only)
    id_col = "osm_node_id" if "osm_node_id" in nodes.columns else "node_id"
    xy = nodes.set_index(id_col)[["lon", "lat"]]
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


def _merge_by_osm_way(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Merge consecutive edge pieces that share ``osm_way_id`` into continuous polylines."""
    if gdf is None or gdf.empty or "osm_way_id" not in gdf.columns:
        return gdf
    rows = []
    for wid, grp in gdf.groupby("osm_way_id", sort=False):
        geoms = [g for g in grp.geometry if g is not None and not g.is_empty]
        if not geoms:
            continue
        try:
            merged = linemerge(geoms)
        except Exception:  # noqa: BLE001
            merged = unary_union(geoms)
        if merged is None or merged.is_empty:
            continue
        if merged.geom_type == "LineString":
            rows.append({"osm_way_id": wid, "geometry": merged})
        elif merged.geom_type == "MultiLineString":
            for part in merged.geoms:
                rows.append({"osm_way_id": wid, "geometry": part})
        else:
            rows.append({"osm_way_id": wid, "geometry": merged})
    if not rows:
        return gdf
    return gpd.GeoDataFrame(rows, crs=gdf.crs)


@lru_cache(maxsize=8)
def _edge_gdf_cached(highway_key: str, sample_every: int) -> gpd.GeoDataFrame:
    nodes = load_road_nodes()
    edges = load_road_edges()
    classes = {
        "motorway": {"motorway", "motorway_link"},
        "motorway_core": {"motorway"},
        "motorway_link": {"motorway_link"},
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
    # Never thin motorways — sampling creates false gaps.
    if highway_key.startswith("motorway"):
        sample_every = 1
    gdf = edges_to_gdf(nodes, edges, highway_in=classes, sample_every=sample_every, prefer_wkt=True)
    if highway_key in {"motorway", "motorway_core", "trunk"}:
        gdf = _merge_by_osm_way(gdf)
    return gdf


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


def decision_arc_lines() -> gpd.GeoDataFrame:
    """Continuous decision-graph arcs (restricted optimization network)."""
    dg = json.loads((MR / "decision_graph.json").read_text(encoding="utf-8"))
    nodes = load_road_nodes()
    geoms = []
    for arc in dg.get("arcs", []):
        pn = arc.get("path_nodes") or []
        line = path_nodes_to_line(nodes, pn)
        if line is not None:
            geoms.append(line)
    return gpd.GeoDataFrame(geometry=geoms, crs=CRS_GEO)


@lru_cache(maxsize=1)
def _directed_edge_wkt() -> dict[tuple[int, int], object]:
    edges = load_road_edges()
    out: dict[tuple[int, int], object] = {}
    for u, v, raw in zip(
        edges["u"].astype(int).to_numpy(),
        edges["v"].astype(int).to_numpy(),
        edges["geometry_wkt"].astype(str).to_numpy(),
    ):
        try:
            out[(int(u), int(v))] = shapely_wkt.loads(raw)
        except Exception:  # noqa: BLE001
            continue
    return out


def path_nodes_to_road_line(npath: Iterable[int]) -> LineString | None:
    """Build a continuous OD polyline from consecutive OSM edge WKTs (not node chords)."""
    nodes = [int(n) for n in npath]
    if len(nodes) < 2:
        return None
    idx = _directed_edge_wkt()
    geoms = []
    for u, v in zip(nodes[:-1], nodes[1:]):
        g = idx.get((u, v))
        if g is None:
            g = idx.get((v, u))
        if g is not None:
            geoms.append(g)
    if not geoms:
        # last resort: node chords
        return path_nodes_to_line(load_road_nodes(), nodes)
    try:
        merged = linemerge(geoms)
        if merged.geom_type == "LineString":
            return merged
        if merged.geom_type == "MultiLineString":
            # Keep as MultiLineString; GeoPandas will plot all parts continuously enough
            return merged
    except Exception:  # noqa: BLE001
        return unary_union(geoms)
    return None


def od_route_line(od_id: str, *, method_contains: str = "shortest") -> LineString | None:
    paths = pd.read_csv(MR / "path_alternatives.csv")
    hit = paths[
        (paths.od_id == od_id)
        & (paths.method.astype(str).str.contains(method_contains, case=False, na=False))
    ]
    if not len(hit):
        hit = paths[paths.od_id == od_id]
    if not len(hit):
        return None
    return path_nodes_to_road_line(parse_node_path(hit.iloc[0]["node_path_json"]))


def headline_od_routes(od_ids: Iterable[str] | None = None) -> gpd.GeoDataFrame:
    paths = pd.read_csv(MR / "path_alternatives.csv")
    if od_ids is not None:
        paths = paths[paths.od_id.isin(set(od_ids))]
    rows = []
    for od, grp in paths.groupby("od_id"):
        short = grp[grp.method.astype(str).str.contains("shortest", case=False, na=False)]
        row = short.iloc[0] if len(short) else grp.iloc[0]
        line = path_nodes_to_road_line(parse_node_path(row["node_path_json"]))
        if line is not None and not line.is_empty:
            rows.append({"od_id": od, "length_m": float(row["length_m"]), "geometry": line})
    return gpd.GeoDataFrame(rows, crs=CRS_GEO) if rows else gpd.GeoDataFrame(geometry=[], crs=CRS_GEO)


def merge_lines_for_plot(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Optional visual merge of touching segments (does not alter topology claim)."""
    if gdf is None or gdf.empty:
        return gdf
    try:
        merged = linemerge(unary_union(list(gdf.geometry)))
        if merged.geom_type == "LineString":
            return gpd.GeoDataFrame(geometry=[merged], crs=gdf.crs)
        if merged.geom_type == "MultiLineString":
            return gpd.GeoDataFrame(geometry=list(merged.geoms), crs=gdf.crs)
    except Exception:  # noqa: BLE001
        pass
    return gdf


def draw_basemap(
    ax,
    *,
    clip: bool = True,
    real_tiles: bool = True,
    provider: str = "esri",
    zoom: int | str | None = "auto",
) -> None:
    """Publication basemap in Morocco projected CRS.

    Prefers Esri WorldStreetMap tiles (contextily). OSM volunteer tiles are
    often blocked without a custom User-Agent; CartoDB requires an API key.
    Falls back to Natural-Earth land fill when tiles are unavailable.
    """
    bounds = study_bounds().to_crs(CRS_MOROCCO)
    xmin, ymin, xmax, ymax = bounds.total_bounds
    # Caller may already have set a tighter zoom; only expand if unset.
    cur = ax.get_xlim()
    if cur == (0.0, 1.0):
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
    ax.set_facecolor("#e8eef3")

    if real_tiles:
        try:
            import contextily as ctx  # noqa: PLC0415

            sources = {
                # Gray canvas: real geography, sparse labels → our city tags stay readable
                "esri": ctx.providers.Esri.WorldGrayCanvas,
                "esri_street": ctx.providers.Esri.WorldStreetMap,
                "esri_topo": ctx.providers.Esri.WorldTopoMap,
                "esri_imagery": ctx.providers.Esri.WorldImagery,
                "esri_relief": ctx.providers.Esri.WorldShadedRelief,
                "osm": ctx.providers.Esri.WorldGrayCanvas,
                "positron": ctx.providers.Esri.WorldGrayCanvas,
                "positron_nolabels": ctx.providers.Esri.WorldGrayCanvas,
                "voyager": ctx.providers.Esri.WorldGrayCanvas,
            }
            src = sources.get(provider, ctx.providers.Esri.WorldGrayCanvas)
            kwargs = dict(crs=CRS_MOROCCO, source=src, attribution=False, zorder=0)
            if zoom is not None:
                kwargs["zoom"] = zoom
            ctx.add_basemap(ax, **kwargs)
            return
        except Exception as exc:  # noqa: BLE001
            print(f"[geo] tile basemap unavailable ({exc}); using NE fallback")

    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    clip_poly = box(x0, y0, x1, y1)
    ma = morocco_outline(resolution="50m").to_crs(CRS_MOROCCO)
    try:
        land = ma.geometry.intersection(clip_poly) if clip else ma.geometry
        land_gdf = gpd.GeoDataFrame(geometry=land, crs=CRS_MOROCCO)
        land_gdf = land_gdf[~land_gdf.geometry.is_empty & land_gdf.geometry.notna()]
        if len(land_gdf):
            land_gdf.plot(
                ax=ax,
                facecolor="#f7f4ef",
                edgecolor="#6f7b82",
                linewidth=0.55,
                zorder=0,
            )
    except Exception:  # noqa: BLE001
        ax.add_patch(
            mpatches.Rectangle(
                (x0, y0),
                x1 - x0,
                y1 - y0,
                facecolor="#f7f4ef",
                edgecolor="none",
                zorder=0,
                transform=ax.transData,
            )
        )


def plot_road_layers(
    ax,
    *,
    motorway: bool = True,
    trunk: bool = True,
    primary: bool = False,
    include_motorway_links: bool = False,
    mw_sample: int = 1,
    trunk_sample: int = 1,
    primary_sample: int = 20,
    clip_gdf: gpd.GeoDataFrame | None = None,
) -> None:
    """Visual hierarchy from OSM WKT.

    National maps use ``motorway`` core only by default. Including ``motorway_link``
    adds interchange ramps that read as broken stubs at publication scale.
    """

    def _clip(g: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
        if g is None or g.empty:
            return g
        g = g.to_crs(CRS_MOROCCO)
        if clip_gdf is not None:
            try:
                clipped = gpd.clip(g, clip_gdf.to_crs(CRS_MOROCCO))
                if clipped is not None and len(clipped) and not clipped.empty:
                    return clipped
            except Exception:  # noqa: BLE001
                pass
        return g

    if primary:
        pr = _clip(_edge_gdf_cached("primary", primary_sample))
        if pr is not None and len(pr) and not pr.empty:
            pr.plot(ax=ax, color="#cfc8bf", linewidth=0.25, zorder=1)
    if trunk:
        tr = _clip(_edge_gdf_cached("trunk", max(1, int(trunk_sample))))
        if tr is not None and len(tr) and not tr.empty:
            tr.plot(ax=ax, color="#a8b0b7", linewidth=0.65, zorder=2)
    if motorway:
        key = "motorway" if include_motorway_links else "motorway_core"
        mw = _clip(_edge_gdf_cached(key, 1))
        if mw is not None and len(mw) and not mw.empty:
            mw.plot(ax=ax, color="#ffffff", linewidth=2.35, zorder=3)
            mw.plot(ax=ax, color="#1f4e79", linewidth=1.25, zorder=4)


def _undirected_od_key(od_id: str) -> str:
    a, b = str(od_id).split("_", 1)
    return "|".join(sorted([a, b]))


def plot_study_corridors(
    ax,
    od_ids: Iterable[str] | None = None,
    *,
    color: str = "#1f4e79",
    linewidth: float = 2.4,
    zorder: int = 5,
    alpha: float = 1.0,
    casing: bool = True,
) -> gpd.GeoDataFrame:
    """Overlay continuous headline OD routes (one line per undirected city pair)."""
    routes = headline_od_routes(od_ids)
    if routes is None or routes.empty:
        return routes
    routes = routes.copy()
    routes["_pair"] = routes["od_id"].map(_undirected_od_key)
    # Keep the longer directional record per city pair (usually more complete geometry).
    routes = routes.sort_values("length_m", ascending=False).drop_duplicates("_pair", keep="first")
    g = routes.to_crs(CRS_MOROCCO)
    if casing:
        g.plot(ax=ax, color="#ffffff", linewidth=linewidth + 1.4, zorder=zorder, alpha=1.0)
    g.plot(ax=ax, color=color, linewidth=linewidth, zorder=zorder + 1, alpha=alpha)
    return g


def plot_network_context(
    ax,
    *,
    mw_sample: int = 1,
    trunk_sample: int = 1,
    coastline: bool = True,
    primary: bool = False,
    motorway: bool = True,
    include_motorway_links: bool = False,
    overlay_study_corridors: bool = True,
    fit_to: str = "corridors",
    pad_m: float = 45000.0,
    real_tiles: bool = True,
    tile_provider: str = "esri",
) -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame]:
    clip = study_bounds()
    mw = _edge_gdf_cached("motorway_core", 1)
    tr = _edge_gdf_cached("trunk", max(1, int(trunk_sample)))

    # Fit extent BEFORE tiles so contextily downloads the right window.
    corridors_preview = None
    if overlay_study_corridors or fit_to == "corridors":
        from .paths import HEADLINE_ODS  # local import avoids cycle at module load

        corridors_preview = headline_od_routes(HEADLINE_ODS)

    fit_gdf = None
    if fit_to == "corridors" and corridors_preview is not None and len(corridors_preview):
        fit_gdf = corridors_preview.to_crs(CRS_MOROCCO)
    elif motorway and mw is not None and len(mw):
        fit_gdf = mw.to_crs(CRS_MOROCCO)
        try:
            clipped = gpd.clip(fit_gdf, clip.to_crs(CRS_MOROCCO))
            if clipped is not None and len(clipped):
                fit_gdf = clipped
        except Exception:  # noqa: BLE001
            pass
    if fit_gdf is not None and len(fit_gdf):
        xmin, ymin, xmax, ymax = fit_gdf.total_bounds
        ax.set_xlim(xmin - pad_m, xmax + pad_m)
        ax.set_ylim(ymin - pad_m, ymax + pad_m)
        ax.set_aspect("equal", adjustable="box")

    if coastline:
        draw_basemap(ax, real_tiles=real_tiles, provider=tile_provider)
    else:
        ax.set_facecolor("#fafafa")

    plot_road_layers(
        ax,
        motorway=motorway,
        trunk=True,
        primary=primary,
        include_motorway_links=include_motorway_links,
        mw_sample=1,
        trunk_sample=trunk_sample,
        clip_gdf=clip,
    )
    corridors = None
    if overlay_study_corridors:
        from .paths import HEADLINE_ODS  # noqa: PLC0415

        corridors = plot_study_corridors(
            ax, HEADLINE_ODS, color="#1f4e79", linewidth=2.0, zorder=5, alpha=0.96
        )
    ax.set_axis_off()
    return mw, tr


_CITY_OFFSETS = {
    "Tangier": (8, 8),
    "Rabat": (-40, -2),
    "Casablanca": (8, -14),
    "Fès": (8, 8),
    "Oujda": (8, 6),
    "Marrakech": (-48, -2),
    "Agadir": (-4, 14),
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
    for spine in ax_ins.spines.values():
        spine.set_edgecolor("#888888")
        spine.set_linewidth(0.6)
    return ax_ins


def add_north_arrow(ax, *, x_frac: float = 0.93, y_frac: float = 0.88) -> None:
    """No-op: north arrows omitted from publication maps by design."""
    return None


def add_scale_bar_km(ax, length_km: float = 100.0, y_frac: float = 0.07) -> None:
    xmin, xmax = ax.get_xlim()
    ymin, ymax = ax.get_ylim()
    x0 = xmin + (xmax - xmin) * 0.07
    y0 = ymin + (ymax - ymin) * y_frac
    length_m = length_km * 1000.0
    ax.plot([x0, x0 + length_m], [y0, y0], color="k", lw=2.2, solid_capstyle="butt", zorder=20)
    tick = (ymax - ymin) * 0.012
    for xx in (x0, x0 + length_m / 2, x0 + length_m):
        ax.plot([xx, xx], [y0 - tick, y0 + tick], color="k", lw=1.2, zorder=20)
    # Rounding must scale with the map window — a fixed 2000 m radius
    # explodes into a white wing on ~1 km local access maps.
    round_r = max(min(length_m * 0.08, (xmax - xmin) * 0.01), 5.0)
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (x0 - (xmax - xmin) * 0.01, y0 - tick * 2.2),
            length_m + (xmax - xmin) * 0.02,
            tick * 5.5,
            boxstyle=f"round,pad=0.0,rounding_size={round_r}",
            facecolor="white",
            edgecolor="none",
            alpha=0.75,
            zorder=19,
        )
    )
    if length_km >= 1.0:
        label = f"{length_km:.0f} km"
    elif length_km >= 0.1:
        label = f"{length_km * 1000:.0f} m"
    else:
        label = f"{length_km * 1000:.0f} m"
    ax.text(
        x0 + length_m / 2,
        y0 + tick * 2.0,
        label,
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="medium",
        zorder=21,
    )


def attribution(ax, extra: str = "") -> None:
    """No-op: map footers omitted from panels (credit lives in captions/README)."""
    return None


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
        Line2D([0], [0], color="#9aa3ab", lw=1.2, label="Trunk"),
        Line2D([0], [0], color="#cfc8bf", lw=0.8, label="Primary"),
    ]
