"""Publication style for ASTRA figures. Apply before creating artists."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from PIL import Image, ImageOps

INK = "#172B3A"
BLUE = "#0072B2"
VERM = "#D55E00"
GREEN = "#009E73"
GREY = "#7A8790"
GRID = "#E6EBEF"
DPI = 600
W180_IN = 180.0 / 25.4


def apply_style() -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Arial", "DejaVu Sans", "Helvetica"],
            "font.size": 9,
            "axes.labelsize": 9.5,
            "axes.titlesize": 10,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "axes.edgecolor": INK,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
        }
    )


def mm_figsize(width_mm: float, height_mm: float) -> tuple[float, float]:
    return width_mm / 25.4, height_mm / 25.4


def save_asset(fig: plt.Figure, stem: Path, *, width_mm: float) -> dict:
    stem.parent.mkdir(parents=True, exist_ok=True)
    png = stem.with_suffix(".png")
    pdf = stem.with_suffix(".pdf")
    svg = stem.with_suffix(".svg")
    fig.savefig(png, dpi=DPI)
    fig.savefig(pdf)
    fig.savefig(svg)
    preview = stem.parent / f"{stem.name}_preview1600.png"
    im = Image.open(png)
    w, h = im.size
    nh = int(round(h * 1600 / w))
    im.resize((1600, nh), Image.Resampling.LANCZOS).save(preview)
    gray = stem.parent / f"{stem.name}_gray_preview.png"
    ImageOps.grayscale(im.convert("RGB")).convert("RGB").save(gray)
    expected = int(round(width_mm / 25.4 * DPI))
    return {
        "png": str(png),
        "pdf": str(pdf),
        "svg": str(svg),
        "preview": str(preview),
        "width_px": w,
        "height_px": h,
        "expected_width_px": expected,
        "width_ok": abs(w - expected) <= 2,
    }


def write_sidecar(stem: Path, payload: dict) -> None:
    stem.with_suffix(".json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
