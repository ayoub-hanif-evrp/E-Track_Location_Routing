#!/usr/bin/env python3
"""D-Figure 4 — directional candidate accessibility from source inventory."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
SRC = FE / "figures/dataset/source_data/D-Fig4_candidates.csv"
OUT = FE / "figures/dataset/D-Figure4_directional_candidates.png"


def main() -> int:
    if not SRC.is_file():
        print(f"REFUSE: missing {SRC}")
        return 2
    df = pd.read_csv(SRC)
    if df.empty:
        print("REFUSE: empty D-Fig4 source")
        return 2

    # Prefer direction × status counts when columns exist.
    dir_col = next((c for c in ("travel_direction", "direction", "dir") if c in df.columns), None)
    status_col = next(
        (c for c in ("location_match_status", "status", "access_status") if c in df.columns),
        None,
    )
    fig, ax = plt.subplots(figsize=(8.5, 4.5), constrained_layout=True)
    fig.patch.set_facecolor("white")
    if dir_col and status_col:
        g = df.groupby([dir_col, status_col]).size().unstack(fill_value=0)
        g.plot(kind="bar", ax=ax, edgecolor="black", linewidth=0.3)
        ax.set_xlabel(dir_col)
        ax.set_ylabel("Candidates")
        ax.legend(title=status_col, fontsize=8)
    elif dir_col:
        vc = df[dir_col].astype(str).value_counts()
        ax.bar(range(len(vc)), vc.values, color="#009E73", edgecolor="black", linewidth=0.3)
        ax.set_xticks(range(len(vc)))
        ax.set_xticklabels(list(vc.index), rotation=30, ha="right", fontsize=8)
        ax.set_ylabel("Candidates")
    else:
        ax.bar([0], [len(df)], color="#0072B2")
        ax.set_xticks([0])
        ax.set_xticklabels(["all"])
        ax.set_ylabel("Candidates")
    ax.set_title("Directional charging-candidate accessibility")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150)
    fig.savefig(OUT.with_suffix(".pdf"))
    plt.close(fig)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
