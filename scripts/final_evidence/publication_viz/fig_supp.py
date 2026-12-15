"""Supplementary figures S01–S03."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from .paths import DT03, FE, OUJDA_ODS, R28C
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
    prof = FE / "figures/dataset/source_data/D-Fig5_casa_agadir_shortest_profile.csv"
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 3.2), gridspec_kw={"width_ratios": [1.35, 1]})
    if prof.exists():
        p = pd.read_csv(prof)
        axes[0].fill_between(p["distance_km"], p["elevation_m"], color="#cfe2f3")
        axes[0].plot(p["distance_km"], p["elevation_m"], color="#1f4e79", lw=1.0)
        axes[0].set_xlabel("Distance (km)")
        axes[0].set_ylabel("Elevation (m)")
        d = p["distance_m"].astype(float).to_numpy()
        z = p["elevation_m"].astype(float).to_numpy()
        grades = 100.0 * np.diff(z) / np.maximum(np.diff(d), 1.0)
        axes[1].hist(grades, bins=45, color="#56B4E9", edgecolor="white", linewidth=0.3)
        axes[1].set_xlabel("Segment grade (%)")
        axes[1].set_ylabel("Count")
    panel_label(axes[0], "(a)")
    panel_label(axes[1], "(b)")
    fig.tight_layout()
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
    }
