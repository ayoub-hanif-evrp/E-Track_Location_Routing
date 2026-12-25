#!/usr/bin/env python3
"""S05 historical higher-payload tested-cell matrix."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import INK, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART, FE

OD_LABEL = {
    "casa_agadir": "Casablanca → Agadir",
    "agadir_casa": "Agadir → Casablanca",
    "casa_marrakech": "Casablanca → Marrakech",
    "casa_tangier": "Casablanca → Tangier",
}
INFRA_LABEL = {
    "I0": "no additions",
    "I1": "+ Benguerir toward Agadir",
    "I1_ac": "+ Benguerir toward Casablanca",
    "I2": "+ Larache toward Tangier",
}
VEH_LABEL = {"eactros_600": "eActros", "volvo_475": "Volvo"}
STATUS_CODE = {"served": 2, "limit": 1, "not_served": 0}
# Eight result columns: vehicle × payload × departure SOC.
RESULT_COLS = [
    ("eactros_600", 10000.0, 0.5),
    ("eactros_600", 10000.0, 0.8),
    ("eactros_600", 15000.0, 0.5),
    ("eactros_600", 15000.0, 0.8),
    ("volvo_475", 10000.0, 0.5),
    ("volvo_475", 10000.0, 0.8),
    ("volvo_475", 15000.0, 0.5),
    ("volvo_475", 15000.0, 0.8),
]


def cell_status(row) -> str:
    if str(row.status) == "LIMIT_REACHED":
        return "limit"
    if str(row.operationally_served).lower() in {"true", "1"}:
        return "served"
    return "not_served"


def main() -> int:
    apply_style()
    src = FE / "tables/results/R-T28c_authoritative_payload_envelope.csv"
    df = pd.read_csv(src)
    df["cell_status"] = df.apply(cell_status, axis=1)
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)

    row_keys = (
        df[["od_id", "infra_tag"]]
        .drop_duplicates()
        .sort_values(["od_id", "infra_tag"])
        .itertuples(index=False)
    )
    rows = list(row_keys)
    labels = [f"{OD_LABEL.get(od, od)} · {INFRA_LABEL.get(infra, infra)}" for od, infra in rows]
    grid = []
    plot_rows = []
    for od, infra in rows:
        line = []
        for vehicle, payload, soc in RESULT_COLS:
            hit = df[
                (df.vehicle_key == vehicle)
                & (df.od_id == od)
                & (df.infra_tag == infra)
                & (df.payload_kg == payload)
                & (df.soc_frac == soc)
            ]
            if len(hit) != 1:
                status = "untested"
                code = -1
            else:
                status = hit.iloc[0].cell_status
                code = STATUS_CODE[status]
            line.append(code)
            plot_rows.append(
                {
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "infra_tag": infra,
                    "payload_kg": payload,
                    "soc_frac": soc,
                    "cell_status": status,
                    "geometry_scope": "historical_not_current_physics",
                }
            )
        grid.append(line)

    fig = plt.figure(figsize=mm_figsize(180, 172), layout="constrained")
    gs = fig.add_gridspec(3, 1, height_ratios=[0.08, 1.0, 0.10])
    ax_note = fig.add_subplot(gs[0, 0])
    ax = fig.add_subplot(gs[1, 0])
    ax_key = fig.add_subplot(gs[2, 0])
    ax_note.axis("off")
    ax_key.axis("off")
    ax_note.text(
        0.0,
        0.5,
        "Historical payload envelope — not current corrected-geometry physics",
        ha="left",
        va="center",
        fontsize=9,
        color=INK,
        fontweight="bold",
    )
    cmap = ListedColormap(["#F4F6F7", "#F4C7A8", "#9ECAE1"])
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=2, aspect="auto")
    ax.grid(False)
    text = {0: "×", 1: "?", 2: "S", -1: "N/A"}
    for i, line in enumerate(grid):
        for j, code in enumerate(line):
            ax.text(j, i, text[code], ha="center", va="center", color=INK, fontsize=8)
    ax.set_xticks(range(8))
    ax.set_xticklabels(["50", "80", "50", "80", "50", "80", "50", "80"], fontsize=8)
    ax.set_xlabel("Departure SOC (%)", fontsize=8.5, labelpad=6)
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.set_xlim(-0.55, 7.55)
    ax.axvline(1.5, color="#D0D7DC", lw=0.8)
    ax.axvline(3.5, color="#172B3A", lw=1.1)
    ax.axvline(5.5, color="#D0D7DC", lw=0.8)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    for x, label in ((0.5, "10 t"), (2.5, "15 t"), (4.5, "10 t"), (6.5, "15 t")):
        ax.text(x, -1.55, label, ha="center", va="bottom", fontsize=8.5, color=INK, clip_on=False)
    ax.text(1.5, -2.25, "eActros", ha="center", va="bottom", fontsize=10, color=INK, clip_on=False)
    ax.text(5.5, -2.25, "Volvo", ha="center", va="bottom", fontsize=10, color=INK, clip_on=False)

    ax_key.legend(
        handles=[
            Patch(facecolor="#9ECAE1", edgecolor="none", label="S served"),
            Patch(facecolor="#F4F6F7", edgecolor="none", label="× not served"),
            Patch(facecolor="#F4C7A8", edgecolor="none", label="? historical limit"),
        ],
        frameon=False,
        loc="center",
        ncol=3,
        fontsize=8,
    )
    stem = out / "S05_payload_matrix"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(plot_rows).to_csv(data / "S05_payload_matrix.csv", index=False)
    counts = df.cell_status.value_counts().to_dict()
    sidecar = {
        "figure": "S05_payload_matrix",
        "question": "Which higher-payload cells were tested, and what historical status did they record?",
        "answer": (
            f"The historical envelope contains {len(df)} cells: "
            f"{counts.get('served', 0)} served, {counts.get('not_served', 0)} not served, "
            f"{counts.get('limit', 0)} historical limit."
        ),
        "denominator": f"{len(df)} tested cells; no continuous payload frontier is drawn",
        "source": str(src),
        "geometry_scope": "historical_not_current_physics",
        "limitation": "These are historical payload-envelope records. They are excluded from corrected-physics claims. I1_ac is Benguerir toward Casablanca, not the three-site I3 ladder.",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s05.py",
        "alt_text": "Historical higher-payload matrix with one shared route-label column and eight result columns grouped by vehicle and payload.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"counts": counts, "export": meta, "n_cols": 8}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
