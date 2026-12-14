"""Methodology figures M01–M02."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle

from .paths import I_ORDER, STRESSED_ODS
from .style import COL_DOUBLE_IN, COL_SINGLE_IN, PAL, panel_label, save_figure


def fig_m01(out: Path) -> dict:
    fig, axes = plt.subplots(1, 2, figsize=(COL_DOUBLE_IN, 2.6), gridspec_kw={"width_ratios": [1.2, 1]})
    ax = axes[0]
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis("off")
    parts = [
        (1, 4.5, "CCS charge"),
        (3, 4.5, "Tractor battery"),
        (5, 5.5, "Propulsion"),
        (5, 4.5, "Auxiliaries"),
        (5, 3.5, "Refrigeration"),
        (7, 4.5, "Regen"),
    ]
    for x, y, t in parts:
        ax.add_patch(FancyBboxPatch((x - 0.6, y - 0.35), 1.2, 0.7, boxstyle="round", fc="#eef6fc", ec="#0072B2"))
        ax.text(x, y, t, ha="center", va="center", fontsize=6)
    ax.annotate("", xy=(2.4, 4.5), xytext=(1.6, 4.5), arrowprops=dict(arrowstyle="->"))
    ax.annotate("", xy=(4.4, 4.5), xytext=(3.6, 4.5), arrowprops=dict(arrowstyle="->"))
    ax.annotate("", xy=(6.4, 4.5), xytext=(5.6, 5.5), arrowprops=dict(arrowstyle="->", connectionstyle="arc3"))
    panel_label(ax, "(a)")

    ax2 = axes[1]
    packs = ["eActros\n621/600/600", "Volvo\n540/475/474"]
    ax2.barh([1, 0], [600, 475], color=[PAL["eactros"], PAL["volvo"]], height=0.5)
    ax2.set_yticks([0, 1])
    ax2.set_yticklabels(packs, fontsize=7)
    ax2.set_xlabel("Usable / effective kWh")
    panel_label(ax2, "(b)")
    return save_figure(fig, out, width_mm=180)


def fig_m02(out: Path) -> dict:
    fig, ax = plt.subplots(figsize=(COL_DOUBLE_IN, 3.0))
    ax.axis("off")
    ax.text(0.5, 0.85, "14 directed ODs × 2 vehicle packs × 2 dispatch SOC policies × 4 infra = 224 rows",
            ha="center", transform=ax.transAxes, fontsize=9)
    ax.text(0.5, 0.72, "136 distinct physical keys (88 repeats from stressed 50% on 3 ODs)",
            ha="center", transform=ax.transAxes, fontsize=8, color="#444")
    y = 0.55
    for tag in I_ORDER:
        ax.add_patch(FancyBboxPatch((0.15 + I_ORDER.index(tag) * 0.18, y), 0.14, 0.12,
                                    boxstyle="round", fc="#eef6fc", ec="#0072B2", transform=ax.transAxes))
        ax.text(0.22 + I_ORDER.index(tag) * 0.18, y + 0.06, tag, transform=ax.transAxes, fontsize=8, ha="center")
    ax.text(0.5, 0.38, f"Stressed ODs (50% SOC): {', '.join(sorted(STRESSED_ODS))}",
            ha="center", transform=ax.transAxes, fontsize=7)
    panel_label(ax, "(a)")
    return save_figure(fig, out, width_mm=180)


def render_all(fig_dir: Path) -> dict[str, dict]:
    fig_dir.mkdir(parents=True, exist_ok=True)
    return {
        "M01_vehicle_energy_architecture.png": fig_m01(fig_dir / "M01_vehicle_energy_architecture.png"),
        "M02_experimental_design.png": fig_m02(fig_dir / "M02_experimental_design.png"),
    }