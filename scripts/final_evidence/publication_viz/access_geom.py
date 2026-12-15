"""Parse candidate entrance/exit edge sequences into map geometries.

Prefer OSM ``geometry_wkt`` from ``road_edges.csv`` so access paths follow
carriageways rather than invented straight chords.
"""
from __future__ import annotations

import re
from typing import Iterable

import geopandas as gpd
import pandas as pd
from shapely import wkt as shapely_wkt
from shapely.geometry import LineString, MultiLineString, Point
from shapely.ops import linemerge

from .geo import CRS_GEO, CRS_MOROCCO
from .io_utils import load_road_edges, load_road_nodes

_EDGE_RE = re.compile(r"(?P<u>\d+)\s*->\s*(?P<v>\d+)")


def parse_edge_id_list(raw: object) -> list[tuple[int, int]]:
    if raw is None or (isinstance(raw, float) and pd.isna(raw)):
        return []
    text = str(raw).strip()
    if not text or text.lower() in {"nan", "none"}:
        return []
    pairs: list[tuple[int, int]] = []
    for part in text.replace(";", "|").split("|"):
        m = _EDGE_RE.search(part)
        if m:
            pairs.append((int(m.group("u")), int(m.group("v"))))
    return pairs


def _wkt_for_pairs(pairs: list[tuple[int, int]]) -> list:
    if not pairs:
        return []
    edges = load_road_edges()
    want = set(pairs) | {(v, u) for u, v in pairs}
    ukey = edges["u"].astype(int).to_numpy()
    vkey = edges["v"].astype(int).to_numpy()
    mask = [(int(u), int(v)) in want for u, v in zip(ukey, vkey)]
    sub = edges.loc[mask]
    by_uv = {}
    for _, r in sub.iterrows():
        key = (int(r.u), int(r.v))
        try:
            by_uv[key] = shapely_wkt.loads(str(r.geometry_wkt))
        except Exception:  # noqa: BLE001
            continue
    geoms = []
    for u, v in pairs:
        g = by_uv.get((u, v)) or by_uv.get((v, u))
        if g is not None:
            geoms.append(g)
    return geoms


def edge_pairs_to_line(nodes: pd.DataFrame, pairs: Iterable[tuple[int, int]]) -> LineString | MultiLineString | None:
    """Build access polyline from OSM edge WKT when available; else node chords."""
    pairs = list(pairs)
    if not pairs:
        return None
    geoms = _wkt_for_pairs(pairs)
    if geoms:
        try:
            merged = linemerge(geoms)
            if merged.geom_type in {"LineString", "MultiLineString"}:
                return merged
        except Exception:  # noqa: BLE001
            if len(geoms) == 1:
                return geoms[0]

    id_col = "osm_node_id" if "osm_node_id" in nodes.columns else "node_id"
    xy = nodes.set_index(id_col)[["lon", "lat"]]
    coords: list[tuple[float, float]] = []
    for u, v in pairs:
        for nid in (u, v):
            try:
                r = xy.loc[int(nid)]
            except KeyError:
                continue
            pt = (float(r.lon), float(r.lat))
            if not coords or coords[-1] != pt:
                coords.append(pt)
    if len(coords) < 2:
        return None
    return LineString(coords)


def candidate_access_geoms(row: pd.Series, nodes: pd.DataFrame | None = None) -> dict:
    nodes = nodes if nodes is not None else load_road_nodes()
    out: dict = {"site": None, "entrance": None, "exit": None}
    if pd.notna(row.get("lon")) and pd.notna(row.get("lat")):
        out["site"] = Point(float(row.lon), float(row.lat))
    out["entrance"] = edge_pairs_to_line(nodes, parse_edge_id_list(row.get("entrance_edge_ids")))
    out["exit"] = edge_pairs_to_line(nodes, parse_edge_id_list(row.get("exit_edge_ids")))
    return out


def benguerir_ca_ac_rows(cand: pd.DataFrame) -> tuple[pd.Series | None, pd.Series | None]:
    """Map Benguerir CA (Casa→Agadir) and AC (Agadir→Casa) inventory rows."""
    beng = cand[cand["name_token"].astype(str).str.lower() == "benguerir"].copy()
    ca = ac = None
    for _, r in beng.iterrows():
        td = str(r.get("travel_direction", "")).lower()
        if "casablanca" in td and "agadir" in td and td.find("casablanca") < td.find("agadir"):
            ca = r
        elif "agadir" in td and "casablanca" in td:
            ac = r
    if ca is None or ac is None:
        for _, r in beng.iterrows():
            name = str(r.get("official_name", "")).lower()
            if "casablanca" in name and "agadir" in name and "de casablanca" in name:
                ca = r
            if "agadir" in name and "casablanca" in name and "de agadir" in name:
                ac = r
    return ca, ac


def to_plot_gdf(geom, crs=CRS_GEO) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(geometry=[geom], crs=crs).to_crs(CRS_MOROCCO)
