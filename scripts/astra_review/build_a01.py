#!/usr/bin/env python3
"""A01 directional access map from local graph and candidate inventory."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART, FE, ROOT

MR = ROOT / "data/processed/multiroute"
CITIES = [
    ("Tangier", "tangier"),
    ("Rabat", "rabat"),
    ("Casablanca", "casablanca"),
    ("Fès", "fes"),
    ("Marrakech", "marrakech"),
    ("Agadir", "agadir"),
]
CITY_OFFSETS = {
    "Tangier": (6, 6),
    "Rabat": (6, 6),
    "Casablanca": (-58, -12),
    "Fès": (6, 4),
    "Marrakech": (6, -12),
    "Agadir": (6, -10),
}
PRIMARY_ODS = [
    "agadir_casa",
    "agadir_marrakech",
    "casa_agadir",
    "casa_marrakech",
    "casa_rabat",
    "casa_tangier",
    "fes_rabat",
    "marrakech_agadir",
    "marrakech_casa",
    "rabat_casa",
    "rabat_fes",
    "rabat_tangier",
    "tangier_casa",
    "tangier_rabat",
]
ADDITIONS = {
    "benguerir_ca": "1",
    "larache_rt": "2",
    "benguerir_ac": "3",
}


def load_nodes() -> pd.DataFrame:
    return pd.read_csv(MR / "road_nodes.csv")


def node_xy(nidx: pd.DataFrame, nid: int) -> tuple[float, float]:
    r = nidx.loc[int(nid)]
    if isinstance(r, pd.DataFrame):
        r = r.iloc[0]
    return float(r.lon), float(r.lat)


def path_xy(nidx: pd.DataFrame, node_ids: list[int], step: int = 4) -> tuple[np.ndarray, np.ndarray]:
    xs, ys = [], []
    seq = node_ids[::step]
    if seq[-1] != node_ids[-1]:
        seq = list(seq) + [node_ids[-1]]
    for nid in seq:
        if nid not in nidx.index:
            continue
        lon, lat = node_xy(nidx, nid)
        xs.append(lon)
        ys.append(lat)
    return np.asarray(xs), np.asarray(ys)


def parse_wkt_line(wkt: str) -> tuple[list[float], list[float]]:
    body = wkt.strip()
    if body.upper().startswith("LINESTRING"):
        body = body[body.find("(") + 1 : body.rfind(")")]
    xs, ys = [], []
    for part in body.split(","):
        bits = part.strip().split()
        if len(bits) >= 2:
            xs.append(float(bits[0]))
            ys.append(float(bits[1]))
    return xs, ys


def edge_key_from_token(token: str) -> tuple[int, int, str, int] | None:
    token = token.strip()
    if not token or "->" not in token:
        return None
    left, rest = token.split("->", 1)
    bits = rest.split(":")
    if len(bits) < 3:
        return None
    return int(left), int(bits[0]), bits[1], int(bits[2])


def load_needed_edges(tokens: list[str]) -> dict[tuple[int, int, str, int], tuple[list[float], list[float]]]:
    wanted = set()
    for tok in tokens:
        parsed = edge_key_from_token(tok)
        if parsed:
            wanted.add(parsed)
    found: dict[tuple[int, int, str, int], tuple[list[float], list[float]]] = {}
    if not wanted:
        return found
    usecols = ["u", "v", "edge_key", "osm_way_id", "geometry_wkt"]
    for chunk in pd.read_csv(MR / "road_edges.csv", usecols=usecols, chunksize=20000):
        for r in chunk.itertuples(index=False):
            key = (int(r.u), int(r.v), str(r.osm_way_id), int(r.edge_key))
            alt = (int(r.u), int(r.v), str(int(r.osm_way_id)), int(r.edge_key))
            if key in wanted or alt in wanted:
                found[key] = parse_wkt_line(str(r.geometry_wkt))
                found[alt] = found[key]
        if len(found) >= len(wanted):
            break
    return found


def addition_key(name: str) -> str | None:
    low = name.lower()
    if "benguerir" in low and "casablanca --> agadir" in low:
        return "benguerir_ca"
    if "larache" in low:
        return "larache_rt"
    if "benguerir" in low and "agadir --> casablanca" in low:
        return "benguerir_ac"
    return None


def km_per_deg(lat: float) -> tuple[float, float]:
    return 111.32 * np.cos(np.deg2rad(lat)), 110.57


def add_scale_bar(ax, *, length_km: float, lat: float) -> None:
    x0, x1 = ax.get_xlim()
    y0, y1 = ax.get_ylim()
    km_lon, _ = km_per_deg(lat)
    dx = length_km / km_lon
    x = x0 + 0.08 * (x1 - x0)
    y = y0 + 0.08 * (y1 - y0)
    ax.plot([x, x + dx], [y, y], color=INK, lw=1.6, solid_capstyle="butt", zorder=8)
    ax.text(x + dx / 2, y + 0.015 * (y1 - y0), f"{length_km:g} km", ha="center", va="bottom", fontsize=8, color=INK)


def main() -> int:
    apply_style()
    out = ART / "phase4" / "figures"
    plot_data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    plot_data.mkdir(parents=True, exist_ok=True)

    nodes = load_nodes()
    nidx = nodes.set_index("osm_node_id")
    anchors = json.loads((MR / "od_anchors.json").read_text(encoding="utf-8"))
    manifest = json.loads((MR / "build_manifest.json").read_text(encoding="utf-8"))
    paths = pd.read_csv(MR / "path_alternatives.csv")
    cand = pd.read_csv(FE / "tables/dataset/D-T04_candidate_inventory.csv", dtype=str)
    retained = cand[cand["retained_in_headline_candidate_pool"].str.lower().isin(["true", "1"])].copy()
    retained["lon"] = retained["lon"].astype(float)
    retained["lat"] = retained["lat"].astype(float)

    fig = plt.figure(figsize=mm_figsize(180, 126), layout="constrained")
    gs = fig.add_gridspec(2, 2, width_ratios=[0.64, 0.36], height_ratios=[1.0, 0.16])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax_leg = fig.add_subplot(gs[1, :])
    ax_leg.axis("off")

    corridors = []
    path_nodes: dict[str, list[int]] = {}
    for od in PRIMARY_ODS:
        g = paths[paths["od_id"] == od]
        row = g[g["method"] == "shortest_distance"]
        if row.empty:
            row = g.iloc[[0]]
        node_ids = [int(x) for x in json.loads(row.iloc[0]["node_path_json"])]
        path_nodes[od] = node_ids
        xs, ys = path_xy(nidx, node_ids, step=6)
        ax.plot(xs, ys, color="#8AA0B2", lw=1.05, zorder=2, solid_capstyle="round")
        corridors.append({"od_id": od, "n_nodes": len(node_ids), "length_m": float(row.iloc[0]["length_m"])})

    city_rows = []
    for label, key in CITIES:
        nid = int(anchors["city_anchors"][key])
        lon, lat = node_xy(nidx, nid)
        ax.plot(lon, lat, "o", color=INK, ms=4.8, zorder=4)
        dx, dy = CITY_OFFSETS[label]
        ax.annotate(label, (lon, lat), textcoords="offset points", xytext=(dx, dy), fontsize=8.5, color=INK)
        city_rows.append({"city": label, "osm_node_id": nid, "lon": lon, "lat": lat})

    casa_anchor = int(anchors["city_anchors"]["casablanca"])
    casa_od = int(anchors["od_snaps"]["casa_agadir"]["origin"])
    casa_note = {
        "city_anchor": casa_anchor,
        "casa_agadir_origin_snap": casa_od,
        "same_node": casa_anchor == casa_od,
    }
    a_lon, a_lat = node_xy(nidx, casa_anchor)
    b_lon, b_lat = node_xy(nidx, casa_od)
    casa_note.update({"anchor_lon": a_lon, "anchor_lat": a_lat, "snap_lon": b_lon, "snap_lat": b_lat})

    site_rows = []
    add_offsets = {"1": (-10, -11), "2": (7, -10), "3": (8, 6)}
    for r in retained.itertuples(index=False):
        key = addition_key(str(r.official_name))
        if key in ADDITIONS:
            ax.plot(r.lon, r.lat, "D", color=VERM, ms=6.2, zorder=5)
            num = ADDITIONS[key]
            ox, oy = add_offsets[num]
            ax.annotate(num, (r.lon, r.lat), textcoords="offset points", xytext=(ox, oy), fontsize=8.5, color=VERM, fontweight="bold")
        else:
            ax.plot(r.lon, r.lat, "o", color=GREY, ms=3.6, zorder=3)
        site_rows.append({"name": r.official_name, "lon": r.lon, "lat": r.lat, "addition_key": key})

    beng_preview = retained[retained["official_name"].str.contains("BENGUERIR", case=False, na=False)]
    if len(beng_preview):
        cx = float(beng_preview.lon.mean())
        cy = float(beng_preview.lat.mean())
        ax.add_patch(
            plt.Circle((cx, cy), 0.18, fill=False, edgecolor=VERM, lw=0.9, zorder=6)
        )
        ax.annotate(
            "Benguerir inset",
            (cx, cy),
            textcoords="offset points",
            xytext=(14, 12),
            fontsize=7.5,
            color=VERM,
            arrowprops={"arrowstyle": "-", "color": VERM, "lw": 0.6},
        )
    ax.set_xlabel("Longitude (°)")
    ax.set_ylabel("Latitude (°)")
    mean_lat = float(np.mean([c["lat"] for c in city_rows]))
    ax.set_aspect(1.0 / np.cos(np.deg2rad(mean_lat)), adjustable="datalim")
    ax.text(0.02, 0.98, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", va="top", color=INK)
    add_scale_bar(ax, length_km=100, lat=mean_lat)

    beng = retained[retained["official_name"].str.contains("BENGUERIR", case=False, na=False)].copy()
    tokens: list[str] = []
    access_pts = []
    for r in beng.itertuples(index=False):
        tokens.extend(str(r.entrance_edge_ids).split("|"))
        tokens.extend(str(r.exit_edge_ids).split("|"))
        for col in ("entrance_node_id", "exit_node_id", "connected_node_id"):
            nid = int(float(getattr(r, col)))
            lon, lat = node_xy(nidx, nid)
            access_pts.append((lon, lat, col, r.official_name, nid))
    edges = load_needed_edges(tokens)

    local_lons = list(beng.lon) + [p[0] for p in access_pts]
    local_lats = list(beng.lat) + [p[1] for p in access_pts]
    for xs, ys in edges.values():
        local_lons.extend(xs)
        local_lats.extend(ys)
    pad_lon, pad_lat = 0.0034, 0.0020
    xmin, xmax = min(local_lons) - pad_lon, max(local_lons) + pad_lon
    ymin, ymax = min(local_lats) - pad_lat, max(local_lats) + pad_lat

    for od, color, ls in (("casa_agadir", BLUE, "-"), ("agadir_casa", VERM, "--")):
        ids = path_nodes[od]
        xs, ys = [], []
        for nid in ids:
            if nid not in nidx.index:
                continue
            lon, lat = node_xy(nidx, nid)
            if xmin <= lon <= xmax and ymin <= lat <= ymax:
                xs.append(lon)
                ys.append(lat)
            elif xs:
                ax2.plot(xs, ys, color=color, lw=1.6, ls=ls, zorder=2)
                xs, ys = [], []
        if xs:
            ax2.plot(xs, ys, color=color, lw=1.6, ls=ls, zorder=2)
        # travel arrow near the middle of the clipped path
        clip = [(node_xy(nidx, nid)) for nid in ids if nid in nidx.index]
        clip = [(lon, lat) for lon, lat in clip if xmin <= lon <= xmax and ymin <= lat <= ymax]
        if len(clip) >= 4:
            i = len(clip) // 2
            p0, p1 = clip[i - 1], clip[min(i + 1, len(clip) - 1)]
            ax2.add_patch(
                FancyArrowPatch(
                    p0,
                    p1,
                    arrowstyle="-|>",
                    mutation_scale=10,
                    color=color,
                    lw=1.0,
                    zorder=4,
                )
            )

    for xs, ys in edges.values():
        if xs:
            ax2.plot(xs, ys, color="#4C6A7A", lw=1.1, ls="--", zorder=3)

    label_for = {
        "Casablanca --> Agadir": ("Toward Agadir", (-78, 8)),
        "Agadir --> Casablanca": ("Toward Casablanca", (8, -12)),
    }
    inset_rows = []
    for r in beng.itertuples(index=False):
        ax2.plot(r.lon, r.lat, "D", color=VERM, ms=7.5, zorder=6)
        direction = "Casablanca --> Agadir" if "Casablanca --> Agadir" in str(r.official_name) else "Agadir --> Casablanca"
        text, off = label_for[direction]
        ax2.annotate(
            text,
            (r.lon, r.lat),
            textcoords="offset points",
            xytext=(10, 12) if "Agadir" in text else (10, -16),
            fontsize=8,
            color=INK,
            arrowprops={"arrowstyle": "-", "color": INK, "lw": 0.6},
            annotation_clip=False,
        )
        for nid, mk in ((int(float(r.entrance_node_id)), "^"), (int(float(r.exit_node_id)), "v")):
            lon, lat = node_xy(nidx, nid)
            ax2.plot(lon, lat, mk, color=BLUE, ms=5.4, zorder=7, markeredgecolor="white", markeredgewidth=0.4)
            inset_rows.append(
                {
                    "site": r.official_name,
                    "role": "entrance" if mk == "^" else "exit",
                    "osm_node_id": nid,
                    "lon": lon,
                    "lat": lat,
                }
            )

    ax2.set_xlim(xmin, xmax)
    ax2.set_ylim(ymin, ymax)
    ax2.set_xlabel("Longitude (°)")
    ax2.set_ylabel("Latitude (°)")
    local_lat = float(np.mean(list(beng.lat)))
    ax2.set_aspect(1.0 / np.cos(np.deg2rad(local_lat)), adjustable="box")
    ax2.ticklabel_format(useOffset=False, style="plain")
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.3f}"))
    ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.3f}"))
    ax2.text(0.02, 0.98, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", va="top", color=INK)
    add_scale_bar(ax2, length_km=0.2, lat=local_lat)

    handles = [
        Line2D([0], [0], color="#8AA0B2", lw=1.4, label="Directed mission path"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=INK, markeredgecolor=INK, label="City", ms=5),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=GREY, markeredgecolor=GREY, label="Retained site", ms=5),
        Line2D([0], [0], marker="D", color="none", markerfacecolor=VERM, markeredgecolor=VERM, label="Historical addition", ms=6),
        Line2D([0], [0], color=BLUE, lw=1.6, ls="-", label="Casablanca → Agadir"),
        Line2D([0], [0], color=VERM, lw=1.6, ls="--", label="Agadir → Casablanca"),
        Line2D([0], [0], marker="^", color="none", markerfacecolor=BLUE, markeredgecolor=BLUE, label="Entrance node", ms=6),
        Line2D([0], [0], marker="v", color="none", markerfacecolor=BLUE, markeredgecolor=BLUE, label="Exit node", ms=6),
    ]
    ax_leg.legend(handles=handles, frameon=False, loc="center", ncol=4, fontsize=8)
    fig.text(
        0.01,
        0.01,
        "Road geometry: OpenStreetMap contributors. Local processed graph; no live tiles. Sites plotted at inventory coordinates.",
        fontsize=7.5,
        color=INK,
        ha="left",
        va="bottom",
    )

    stem = out / "A01_directional_access"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(corridors).to_csv(plot_data / "A01_directional_access.csv", index=False)
    pd.DataFrame(site_rows).to_csv(plot_data / "A01_sites.csv", index=False)
    pd.DataFrame(city_rows).to_csv(plot_data / "A01_cities.csv", index=False)
    pd.DataFrame(inset_rows).to_csv(plot_data / "A01_benguerir_access.csv", index=False)
    sidecar = {
        "figure": "A01_directional_access",
        "question": "Where do the 14 directed missions and retained charging candidates sit?",
        "answer": "Fourteen directed paths connect the six primary cities; three numbered markers are the historical infrastructure additions.",
        "denominator": "14 directed missions; 9 retained candidates",
        "sources": [
            "data/processed/multiroute/od_anchors.json",
            "data/processed/multiroute/path_alternatives.csv",
            "data/processed/multiroute/road_nodes.csv",
            "data/processed/multiroute/road_edges.csv",
            "results/final_evidence/tables/dataset/D-T04_candidate_inventory.csv",
        ],
        "casablanca_anchor_check": casa_note,
        "manifest_casablanca_anchor": manifest.get("anchors", {}).get("casablanca"),
        "inset_limits": {"xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax},
        "n_access_edges_found": len(edges),
        "export": meta,
        "limitations": "No live tiles. Paths plotted from verified node sequences. HGV access remains uncertified.",
        "rebuild": "python scripts/astra_review/build_a01.py",
        "alt_text": "Map of 14 Moroccan directed missions with retained charging sites and a Benguerir enlargement of both carriageways.",
        "attribution": "© OpenStreetMap contributors",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"export": meta, "casa": casa_note, "edges_found": len(edges), "inset": sidecar["inset_limits"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
