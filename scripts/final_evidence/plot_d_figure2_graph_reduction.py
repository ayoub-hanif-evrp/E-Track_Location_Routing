#!/usr/bin/env python3
"""D-Figure 2 — dataset construction / graph-reduction stages from source table."""
from __future__ import annotations

import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
SRC = FE / "figures/dataset/source_data/D-Fig2_panel_counts.csv"
OUT = FE / "figures/dataset/D-Figure2_graph_reduction.png"


def _first_int(text: str) -> int | None:
    m = re.search(r"([\d,]+)", str(text))
    if not m:
        return None
    return int(m.group(1).replace(",", ""))


def main() -> int:
    if not SRC.is_file():
        print(f"REFUSE: missing {SRC}")
        return 2
    df = pd.read_csv(SRC)
    if "panel" not in df.columns or "counts" not in df.columns:
        print("REFUSE: expected panel,counts columns")
        return 2

    labels = df["panel"].astype(str).tolist()
    texts = df["counts"].astype(str).tolist()
    # Extract a primary magnitude for the bar (nodes/records) when present.
    vals = []
    for t in texts:
        n = _first_int(t)
        vals.append(float(n) if n is not None else 0.0)

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.6), constrained_layout=True)
    fig.patch.set_facecolor("white")

    ax = axes[0]
    bars = ax.barh(range(len(labels)), vals, color="#0072B2", edgecolor="black", linewidth=0.3)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlabel("Primary count (nodes / records)")
    ax.set_title("Graph-reduction magnitudes")
    ax.set_xscale("log")
    for b, v in zip(bars, vals):
        if v > 0:
            ax.text(v * 1.05, b.get_y() + b.get_height() / 2, f"{v:,.0f}", va="center", fontsize=8)

    ax = axes[1]
    ax.axis("off")
    ax.set_title("Stage notes (source table)")
    y = 0.95
    for lab, txt in zip(labels, texts):
        ax.text(0.02, y, lab, fontsize=9, fontweight="bold", va="top", transform=ax.transAxes)
        y -= 0.08
        for line in str(txt).splitlines():
            ax.text(0.06, y, line.strip(), fontsize=8, va="top", transform=ax.transAxes, family="monospace")
            y -= 0.06
        y -= 0.04

    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150)
    fig.savefig(OUT.with_suffix(".pdf"))
    plt.close(fig)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
