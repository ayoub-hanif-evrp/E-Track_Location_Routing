#!/usr/bin/env python3
"""S07 paired gains and losses for one-change model ablations."""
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
import numpy as np
import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART

LABELS = {
    "cooling_off": "Cooling off",
    "prescribed_speed": "Prescribed speed",
    "taper_off": "Taper off",
    "hos_off": "HOS off",
}
CATS = [
    ("both", BLUE, "Both served"),
    ("full_only", VERM, "Full only"),
    ("alt_only", "#009E73", "Alternative only"),
    ("neither", GREY, "Neither served"),
    ("unresolved", "#C5CED4", "Unresolved"),
]


def main() -> int:
    apply_style()
    pairs = pd.read_csv(ART / "phase3" / "ablation" / "ablation_pairs.csv")
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    contrasts = [c for c in LABELS if c in set(pairs.contrast)]
    fig = plt.figure(figsize=mm_figsize(180, 118), layout="constrained")
    fig.suptitle("Previous geometry — not current corrected-geometry physics", fontsize=9, color=INK)
    gs = fig.add_gridspec(1, 2, width_ratios=[0.95, 1.15])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    x = np.arange(len(contrasts))
    bottom = np.zeros(len(contrasts))
    count_rows = []
    for cat, color, label in CATS:
        vals = []
        for contrast in contrasts:
            n = int(((pairs.contrast == contrast) & (pairs.category == cat)).sum())
            vals.append(n)
            count_rows.append({"contrast": contrast, "category": cat, "n": n, "N": int((pairs.contrast == contrast).sum())})
        if sum(vals) == 0:
            continue
        ax.bar(x, vals, bottom=bottom, color=color, width=0.72, label=label)
        bottom += np.array(vals)
    ax.set_xticks(x)
    ax.set_xticklabels(["Cooling\noff", "Prescribed\nspeed", "Taper\noff", "HOS\noff"][: len(contrasts)], fontsize=7.5)
    ax.set_ylabel("Transition missions out of 7")
    ax.set_ylim(0, 8.8)
    ax.legend(frameon=False, fontsize=7.5, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
    ax.text(0.02, 1.02, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)

    meta_rows = pd.read_csv(ART / "phase3" / "ablation" / "ablation_transitions.csv")
    label_map = {}
    veh = {"eactros_600": "eActros", "volvo_475": "Volvo"}
    od = {
        "casa_agadir": "Casablanca → Agadir",
        "casa_marrakech": "Casablanca → Marrakech",
        "casa_tangier": "Casablanca → Tangier",
        "rabat_tangier": "Rabat → Tangier",
        "agadir_casa": "Agadir → Casablanca",
    }
    for rec in meta_rows.drop_duplicates("pair_id").itertuples():
        label_map[rec.pair_id] = f"{veh[rec.vehicle_key]} {od[rec.od_id]} {int(float(rec.soc_frac) * 100)}%"
    pair_ids = sorted(pairs.pair_id.unique())
    ymap = {pid: i for i, pid in enumerate(pair_ids)}
    for rec in pairs.itertuples():
        if rec.contrast not in LABELS:
            continue
        xpos = contrasts.index(rec.contrast)
        color = dict((c, col) for c, col, _ in CATS)[rec.category]
        ax2.plot(xpos, ymap[rec.pair_id], "o", color=color, ms=7)
        ax2.text(
            xpos,
            ymap[rec.pair_id],
            rec.alt_disposition,
            ha="center",
            va="center",
            fontsize=7.5,
            color="white" if rec.category in {"both", "full_only", "alt_only"} else INK,
        )
    ax2.set_xticks(range(len(contrasts)))
    ax2.set_xticklabels(["Cooling\noff", "Prescribed\nspeed", "Taper\noff", "HOS\noff"][: len(contrasts)], fontsize=7.5)
    ax2.set_yticks(range(len(pair_ids)))
    ax2.set_yticklabels([label_map[pid] for pid in pair_ids], fontsize=7.5)
    ax2.set_xlim(-0.5, len(contrasts) - 0.5)
    ax2.set_ylim(-0.6, len(pair_ids) - 0.4)
    ax2.invert_yaxis()
    ax2.set_ylabel("Transition")
    ax2.text(0.02, 1.02, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)

    n_loss = int((pairs.category == "full_only").sum())
    n_unres = int((pairs.category == "unresolved").sum())
    n_gain = int((pairs.category == "alt_only").sum())
    stem = out / "S07_ablation_gains"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(count_rows).to_csv(data / "S07_ablation_gains.csv", index=False)
    sidecar = {
        "figure": "S07_ablation_gains",
        "question": "Which one-change model alternatives keep, lose or leave unresolved the seven transition missions?",
        "answer": (
            f"{n_loss} full-model successes become infeasible, {n_gain} alternatives gain service, "
            f"and {n_unres} comparisons remain unresolved."
        ),
        "denominator": "7 transition missions per contrast",
        "export": meta,
        "rebuild": "python scripts/astra_review/build_s07.py",
        "alt_text": "Paired ablation categories and alternative dispositions for seven transition missions.",
        "geometry_scope": "previous_geometry_not_current_physics",
        "limitations": "Unresolved searches are not counted as coverage losses. Direction-blind topology is non-executable. Ablation tables are from the previous-geometry campaign, excluded from corrected-physics claims, and have not been recomputed under astra_atan2_horizontal.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"answer": sidecar["answer"], "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
