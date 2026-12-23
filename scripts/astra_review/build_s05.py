#!/usr/bin/env python3
"""S05 historical higher-payload tested-cell matrix."""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import ListedColormap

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
        df[["vehicle_key", "od_id", "infra_tag"]]
        .drop_duplicates()
        .sort_values(["vehicle_key", "od_id", "infra_tag"])
        .itertuples(index=False)
    )
    rows = list(row_keys)
    cols = [(10000.0, 0.5), (10000.0, 0.8), (15000.0, 0.5), (15000.0, 0.8)]
    grid = []
    labels = []
    plot_rows = []
    for veh, od, infra in rows:
        labels.append(f"{VEH_LABEL[veh]} {OD_LABEL[od]} · {INFRA_LABEL[infra]}")
        line = []
        for payload, soc in cols:
            hit = df[
                (df.vehicle_key == veh)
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
                    "vehicle_key": veh,
                    "od_id": od,
                    "infra_tag": infra,
                    "payload_kg": payload,
                    "soc_frac": soc,
                    "cell_status": status,
                }
            )
        grid.append(line)

    fig = plt.figure(figsize=mm_figsize(180, 150), layout="constrained")
    ax = fig.add_subplot(111)
    cmap = ListedColormap(["#F4F6F7", "#F4C7A8", "#9ECAE1"])
    ax.imshow(grid, cmap=cmap, vmin=0, vmax=2, aspect="auto")
    text = {0: "×", 1: "?", 2: "S", -1: "N/A"}
    for i, line in enumerate(grid):
        for j, code in enumerate(line):
            ax.text(j, i, text[code], ha="center", va="center", color=INK, fontsize=8)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["10 t, 50%", "10 t, 80%", "15 t, 50%", "15 t, 80%"])
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.set_xlabel("Tested payload and departure. S served, × not served, ? historical limit.")
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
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
        "limitation": "These are historical payload-envelope records. Primary 5,300 kg physics were retained, so the matrix is an audit of the saved study rather than a new payload campaign. I1_ac is Benguerir toward Casablanca, not the three-site I3 ladder.",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s05.py",
        "alt_text": "Historical higher-payload tested-cell matrix with served, not served and limit marks.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"counts": counts, "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
