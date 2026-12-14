"""Shared matplotlib style and 600 dpi export."""
from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

mpl.use("Agg")

# Journal-oriented widths (inches at 600 dpi: 90 mm ≈ 3.54 in → ~2126 px; 180 mm ≈ 7.09 in → ~4252 px)
COL_SINGLE_IN = 3.54
COL_DOUBLE_IN = 7.09
DPI = 600

PAL = {
    "eactros": "#0072B2",
    "volvo": "#D55E00",
    "blue": "#0072B2",
    "orange": "#D55E00",
    "green": "#009E73",
    "vermillion": "#D55E00",
    "grey": "#999999",
    "cyan": "#56B4E9",
    "purple": "#CC79A7",
    "served": "#009E73",
    "infeasible": "#E69F00",
    "muted": "#E69F00",
    "limit": "#999999",
    "land": "#f7f7f7",
    "water": "#ddeef8",
}

STATUS_MARKERS = {
    "served": ("o", PAL["served"]),
    "infeasible": ("x", PAL["infeasible"]),
    "limit": ("^", PAL["limit"]),
    "not_evaluated": ("s", "none"),
}


def veh_label(vehicle_key: str) -> str:
    vk = str(vehicle_key)
    if "eactros" in vk:
        return "eActros"
    if "volvo" in vk:
        return "Volvo"
    return vk.replace("_", " ")


def infra_col_label(vehicle_key: str, infra: str) -> str:
    return f"{veh_label(vehicle_key)}\n{infra}"


def soc_scenario_title(soc_scenario: str) -> str:
    if soc_scenario == "common_soc_80":
        return "common 80% SOC"
    if soc_scenario == "stressed_mixed":
        return "mixed stressed policy"
    return soc_scenario.replace("_", " ")


def apply_rc() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "Helvetica"],
            "font.size": 9,
            "axes.labelsize": 9,
            "axes.titlesize": 9,
            "legend.fontsize": 7,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "savefig.dpi": DPI,
        }
    )


def panel_label(ax, label: str) -> None:
    ax.text(
        -0.12 if ax.get_label() != "right" else 1.02,
        1.05,
        label,
        transform=ax.transAxes,
        fontsize=10,
        fontweight="bold",
        va="top",
        ha="left",
    )


def save_figure(fig: plt.Figure, path: Path, *, width_mm: float = 180) -> dict:
    """Save PNG only at native resolution; return provenance metadata."""
    apply_rc()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    w_in = width_mm / 25.4
    h_in = fig.get_figheight() / fig.get_figwidth() * w_in
    fig.set_size_inches(w_in, h_in)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    import PIL.Image  # noqa: PLC0415

    with PIL.Image.open(path) as im:
        px = im.size
    return {
        "path": str(path),
        "dpi": DPI,
        "width_mm": width_mm,
        "pixels": f"{px[0]}x{px[1]}",
    }