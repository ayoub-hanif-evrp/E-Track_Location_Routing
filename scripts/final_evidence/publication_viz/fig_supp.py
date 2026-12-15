"""Supplementary figures S01–S04."""
from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from shapely.geometry import box

from .access_geom import benguerir_ca_ac_rows, candidate_access_geoms, to_plot_gdf
from .geo import CRS_MOROCCO, add_north_arrow, add_scale_bar_km, attribution, _edge_gdf_cached
from .io_utils import load_road_nodes
from .paths import DEM_PROFILE_CASA_AGADIR, DEM_PROFILE_RABAT_FES, DT03, DT04, OUJDA_ODS, R28C
from .style import COL_DOUBLE_IN, PAL, panel_label, save_figure, veh_label


def fig_s01(out: Path) -> dict:
    inv = pd.read_csv(DT03).copy()
    inv["excluded"] = inv["od_id"].astype(str).isin(OUJDA_ODS)
    inv = pd.concat(
        [inv[~inv.excluded].sort_values("length_m_shortest"), inv[inv.excluded].sort_values("length_m_shortest")],
        ignore_index=True,
    )
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 4.8))
    y = np.arange(len(inv))
    short = inv["length_m_shortest"].astype(float) / 1000.0
    long = inv["length_m_longest"].astype(float) / 1000.0
    for i, r in inv.iterrows():
        c = PAL["grey"] if r["excluded"] else "#1f4e79"
        ax.plot([short.iloc[i], long.iloc[i]], [i, i], color=c, lw=2.0)
        ax.plot(short.iloc[i], i, "o", color=PAL["green"], ms=5)
        ax.plot(long.iloc[i], i, "s", color=PAL["orange"], ms=4.5)
    ax.set_yticks(y)
    ax.set_yticklabels(inv["od_id"].astype(str).str.replace("_", " → "), fontsize=6.5)
    ax.set_xlabel("Route length (km)")
    ax.axhline(len(inv[~inv.excluded]) - 0.5, color="#ccc", ls="--", lw=0.8)
    ax.legend(
        handles=[
            Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["green"], markersize=6, label="Shortest"),
            Line2D([0], [0], marker="s", color="w", markerfacecolor=PAL["orange"], markersize=6, label="Longest alternative"),
        ],
        frameon=False,
        fontsize=7,
    )
    panel_label(ax, "(a)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_s02(out: Path) -> dict:
    """Elevation profiles for critical corridors + grade histogram (DEM, not pavement)."""
    fig, axes = plt.subplots(1, 3, figsize=(COL_DOUBLE_IN, 3.2), gridspec_kw={"width_ratios": [1.15, 1.15, 1]})
    profiles = [
        (DEM_PROFILE_CASA_AGADIR, "Casablanca → Agadir", axes[0], "(a)"),
        (DEM_PROFILE_RABAT_FES, "Rabat → Fès", axes[1], "(b)"),
    ]
    all_grades: list[np.ndarray] = []
    for path, title, ax, lab in profiles:
        if path.exists():
            p = pd.read_csv(path)
            ax.fill_between(p["distance_km"], p["elevation_m"], color="#cfe2f3")
            ax.plot(p["distance_km"], p["elevation_m"], color="#1f4e79", lw=1.0)
            ax.set_xlabel("Distance (km)")
            ax.set_ylabel("Elevation (m)")
            ax.set_title(title, fontsize=7.5)
            d = p["distance_m"].astype(float).to_numpy()
            z = p["elevation_m"].astype(float).to_numpy()
            all_grades.append(100.0 * np.diff(z) / np.maximum(np.diff(d), 1.0))
        panel_label(ax, lab)
    if all_grades:
        grades = np.concatenate(all_grades)
        axes[2].hist(grades, bins=45, color="#56B4E9", edgecolor="white", linewidth=0.3)
        axes[2].set_xlabel("Segment grade (%)")
        axes[2].set_ylabel("Count")
        axes[2].set_title("Combined grade histogram", fontsize=7.5)
    panel_label(axes[2], "(c)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def fig_s04(out: Path) -> dict:
    """Benguerir CA & AC access topology at readable local scale (ex-F01 insets)."""
    cand = pd.read_csv(DT04)
    nodes = load_road_nodes()
    ca, ac = benguerir_ca_ac_rows(cand)
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.8))

    def _panel(ax, row, title, color, lab: str) -> None:
        if row is None or pd.isna(row.get("lon")):
            ax.set_axis_off()
            return
        lon, lat = float(row.lon), float(row.lat)
        pad = 0.014
        bbox = box(lon - pad, lat - pad * 1.2, lon + pad, lat + pad * 1.2)
        clip = gpd.GeoDataFrame(geometry=[bbox], crs="EPSG:4326").to_crs(CRS_MOROCCO)
        ax.set_facecolor("#e8f2f8")
        mw = _edge_gdf_cached("motorway", 1).to_crs(CRS_MOROCCO)
        clipped = gpd.clip(mw, clip)
        if clipped is not None and len(clipped) and not clipped.empty:
            clipped.plot(ax=ax, color="#ffffff", linewidth=4.0, zorder=2)
            clipped.plot(ax=ax, color="#1f4e79", linewidth=2.2, zorder=3)
        try:
            links = _edge_gdf_cached("motorway_link", 1).to_crs(CRS_MOROCCO)
            clipped_l = gpd.clip(links, clip)
            if clipped_l is not None and len(clipped_l) and not clipped_l.empty:
                clipped_l.plot(ax=ax, color="#6b8799", linewidth=1.2, zorder=3)
        except Exception:  # noqa: BLE001
            pass
        geoms = candidate_access_geoms(row, nodes)
        if geoms["entrance"] is not None:
            eg = to_plot_gdf(geoms["entrance"])
            if len(eg) and not eg.empty:
                eg.plot(ax=ax, color="#E69F00", linewidth=3.4, zorder=5)
        if geoms["exit"] is not None:
            xg = to_plot_gdf(geoms["exit"])
            if len(xg) and not xg.empty:
                xg.plot(ax=ax, color="#56B4E9", linewidth=3.0, linestyle="--", zorder=5)
        if geoms["site"] is not None:
            sg = to_plot_gdf(geoms["site"])
            if len(sg) and not sg.empty:
                sg.plot(ax=ax, color=color, marker="^", markersize=110, zorder=7, edgecolor="white", linewidth=0.7)
        xmin, ymin, xmax, ymax = clip.total_bounds
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(title, fontsize=8)
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_edgecolor("#888")
            spine.set_linewidth(0.7)
        add_scale_bar_km(ax, 0.5)
        add_north_arrow(ax, x_frac=0.9, y_frac=0.15)
        panel_label(ax, lab)

    _panel(axes[0], ca, "Benguerir CA — Casa→Agadir carriageway", "#D55E00", "(a)")
    _panel(axes[1], ac, "Benguerir AC — Agadir→Casa carriageway", "#0072B2", "(b)")
    handles = [
        Line2D([0], [0], color="#1f4e79", lw=2.2, label="Motorway"),
        Line2D([0], [0], color="#E69F00", lw=2.5, label="Entrance edges (D-T04)"),
        Line2D([0], [0], color="#56B4E9", lw=2.2, ls="--", label="Exit edges (D-T04)"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor="#D55E00", markersize=8, label="Facility marker"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=6.5, bbox_to_anchor=(0.5, -0.02))
    attribution(axes[0], "Topological access ≠ verified HGV legality")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    return save_figure(fig, out, width_mm=180)


def fig_s03(out: Path) -> dict:
    """Categorical payload–SOC–infra tested matrix from R-T28c (64 cells)."""
    df = pd.read_csv(R28C)
    # normalize status
    status_col = next((c for c in df.columns if "status" in c.lower() or "result" in c.lower()), None)
    if status_col is None:
        status_col = df.columns[-1]
    color = {
        "OPTIMAL": PAL["served"],
        "INFEASIBLE": PAL["infeasible"],
        "LIMIT_REACHED": PAL["limit"],
        "LIMIT": PAL["limit"],
    }
    # facet by OD if present
    od_col = "od_id" if "od_id" in df.columns else None
    veh_col = "vehicle_key" if "vehicle_key" in df.columns else None
    soc_col = "soc_frac" if "soc_frac" in df.columns else None
    pay_col = "payload_kg" if "payload_kg" in df.columns else None
    infra_col = "infra_tag" if "infra_tag" in df.columns else None
    status_col = "status" if "status" in df.columns else status_col

    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 4.8))
    if od_col and veh_col and soc_col and pay_col and infra_col:
        df = df.copy()
        raw_soc = pd.to_numeric(df[soc_col], errors="coerce")
        soc_pct = raw_soc * 100.0
        pay = pd.to_numeric(df[pay_col], errors="coerce")

        def _soc_txt(v: float) -> str:
            if pd.isna(v):
                return "—"
            return f"{int(round(float(v)))}%"

        # Rows: vehicle · OD · SOC; columns: payload × infra (compact categorical)
        df["_row"] = (
            df[veh_col].map(lambda v: veh_label(str(v)))
            + " · "
            + df[od_col].astype(str).str.replace("_", "→", regex=False)
            + " · "
            + soc_pct.map(_soc_txt)
        )
        df["_col"] = (
            pay.map(lambda v: "—" if pd.isna(v) else f"{int(round(float(v) / 1000))}t")
            + " · "
            + df[infra_col].astype(str)
        )
        rows = list(dict.fromkeys(df["_row"]))
        cols = sorted(df["_col"].unique().tolist())
        for i, lab in enumerate(rows):
            sub = df[df["_row"] == lab]
            for _, r in sub.iterrows():
                j = cols.index(str(r["_col"]))
                st = str(r[status_col]).upper()
                if "OPT" in st:
                    mk, c = "o", color["OPTIMAL"]
                elif "INFEAS" in st:
                    mk, c = "x", color["INFEASIBLE"]
                elif "LIMIT" in st:
                    mk, c = "^", color["LIMIT"]
                else:
                    mk, c = "D", "#999999"
                ax.scatter(j, i, c=c, s=48, marker=mk, zorder=3)
        ax.set_xticks(range(len(cols)))
        ax.set_xticklabels(cols, fontsize=6, rotation=35, ha="right")
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels(rows, fontsize=5.5)
        ax.set_title(f"R-T28c tested conditions (n={len(df)}; no interpolated frontier)", fontsize=8)
        ax.set_xlim(-0.5, max(len(cols) - 0.5, 0.5))
        ax.set_ylim(-0.5, max(len(rows) - 0.5, 0.5))
    else:
        ax.text(0.5, 0.5, "R-T28c schema unexpected; see RESULTS_TABLES", ha="center")
        ax.set_axis_off()
    handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=PAL["served"], markersize=7, label="OPTIMAL"),
        Line2D([0], [0], marker="x", color=PAL["infeasible"], markersize=7, label="INFEASIBLE"),
        Line2D([0], [0], marker="^", color="w", markerfacecolor=PAL["limit"], markersize=7, label="LIMIT"),
        Line2D([0], [0], marker="D", color="w", markerfacecolor="#999999", markersize=6, label="Other"),
    ]
    ax.legend(handles=handles, loc="upper right", fontsize=6, frameon=False)
    panel_label(ax, "(a)")
    fig.tight_layout()
    return save_figure(fig, out, width_mm=180)


def render_supp(fig_dir: Path) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    return {
        "S01_od_characterization.png": fig_s01(fig_dir / "S01_od_characterization.png"),
        "S02_environmental_characterization.png": fig_s02(fig_dir / "S02_environmental_characterization.png"),
        "S03_payload_soc_matrix.png": fig_s03(fig_dir / "S03_payload_soc_matrix.png"),
        "S04_benguerir_access_topology.png": fig_s04(fig_dir / "S04_benguerir_access_topology.png"),
    }
