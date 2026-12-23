#!/usr/bin/env python3
"""Build ASTRA release figures from validated tables. No solver calls."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART

OD_LABEL = {
    "casa_agadir": "Casablanca → Agadir",
    "agadir_casa": "Agadir → Casablanca",
    "casa_marrakech": "Casablanca → Marrakech",
    "marrakech_casa": "Marrakech → Casablanca",
    "marrakech_agadir": "Marrakech → Agadir",
    "agadir_marrakech": "Agadir → Marrakech",
    "casa_rabat": "Casablanca → Rabat",
    "rabat_casa": "Rabat → Casablanca",
    "casa_tangier": "Casablanca → Tangier",
    "tangier_casa": "Tangier → Casablanca",
    "rabat_tangier": "Rabat → Tangier",
    "tangier_rabat": "Tangier → Rabat",
    "rabat_fes": "Rabat → Fès",
    "fes_rabat": "Fès → Rabat",
}
PAIRS = [
    ("casa_agadir", "agadir_casa"),
    ("casa_marrakech", "marrakech_casa"),
    ("marrakech_agadir", "agadir_marrakech"),
    ("casa_rabat", "rabat_casa"),
    ("casa_tangier", "tangier_casa"),
    ("rabat_tangier", "tangier_rabat"),
    ("rabat_fes", "fes_rabat"),
]
LOW = [
    ("eactros_600", "casa_agadir"),
    ("eactros_600", "casa_marrakech"),
    ("eactros_600", "marrakech_agadir"),
    ("volvo_475", "casa_agadir"),
    ("volvo_475", "casa_marrakech"),
    ("volvo_475", "marrakech_agadir"),
]
INFRA_NAMES = {
    "I0": "No additions",
    "I1": "+ Benguerir toward Agadir",
    "I2": "+ Larache toward Tangier",
    "I3": "+ Benguerir toward Casablanca",
}
VEH = {"eactros_600": "eActros", "volvo_475": "Volvo"}


def _out() -> tuple[Path, Path]:
    fig = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    fig.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    return fig, data


def first_served(rows: pd.DataFrame) -> tuple[str, bool]:
    order = ["I0", "I1", "I2", "I3"]
    disp = {r.infra_tag: r.disposition for r in rows.itertuples()}
    nested = True
    seen_f = False
    for tag in order:
        d = disp.get(tag)
        if d == "F":
            seen_f = True
        elif seen_f and d != "F":
            nested = False
        elif d == "U" and not seen_f:
            return "?", nested
    if not nested:
        return "nesting_fail", False
    for tag in order:
        if disp.get(tag) == "F":
            return tag, True
        if disp.get(tag) == "U":
            return "?", True
    return "×", True


def build_a02() -> dict:
    apply_style()
    fig_dir, data_dir = _out()
    panel = pd.read_csv(ART / "phase2" / "panel_results.csv")
    dep = pd.read_csv(ART / "phase3" / "departure" / "six_case_interventions.csv")
    rows = []
    fig = plt.figure(figsize=mm_figsize(180, 94), layout="constrained")
    gs = fig.add_gridspec(1, 2, width_ratios=[0.92, 1.08])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    y = np.arange(4)
    counts = []
    for i, tag in enumerate(["I0", "I1", "I2", "I3"]):
        grp = panel[panel.infra_tag == tag]
        f = int((grp.disposition == "F").sum())
        u = int((grp.disposition == "U").sum())
        n = 34
        counts.append({"infra": tag, "F": f, "U": u, "N": n, "pct": 100.0 * f / n})
        ax.barh(i, f, color=BLUE, height=0.62, zorder=3)
        if u:
            ax.barh(i, u, left=f, color="none", edgecolor=INK, hatch="///", height=0.62, zorder=3)
        ax.text(f + 0.4, i, f"{f}/34 ({100.0 * f / n:.1f}%)", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(y)
    ax.set_yticklabels([INFRA_NAMES[t] for t in ["I0", "I1", "I2", "I3"]])
    ax.set_xlim(0, 34)
    ax.set_xlabel("Verified missions out of 34")
    ax.invert_yaxis()
    ax.text(0.02, 1.02, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)

    # Four aligned pairs: I0–I3, each with 50% and 80% counts out of the same six cases.
    pair_rows = []
    x = np.arange(4)
    for i, tag in enumerate(["I0", "I1", "I2", "I3"]):
        n50 = n80 = 0
        for veh, od in LOW:
            for soc, bucket in ((0.5, "50"), (0.8, "80")):
                hit = panel[
                    (panel.vehicle_key == veh)
                    & (panel.od_id == od)
                    & (panel.soc_frac == soc)
                    & (panel.infra_tag == tag)
                    & (panel.disposition == "F")
                ]
                if bucket == "50":
                    n50 += int(len(hit) == 1)
                else:
                    n80 += int(len(hit) == 1)
        pair_rows.append({"infra": tag, "served_50": n50, "served_80": n80, "N": 6})
        ax2.plot([i - 0.12, i + 0.12], [n50, n80], color="#C5CED4", lw=1.0, zorder=2)
        ax2.plot(i - 0.12, n50, marker="s", color=VERM, ms=7, linestyle="none", zorder=3)
        ax2.plot(i + 0.12, n80, marker="o", color=BLUE, ms=7, linestyle="none", zorder=3)
        ax2.text(i - 0.12, n50 - 0.28 if n50 >= 5.5 else n50 + 0.22, str(n50), ha="center", va="top" if n50 >= 5.5 else "bottom", fontsize=8, color=INK)
        ax2.text(i + 0.12, n80 - 0.28 if n80 >= 5.5 else n80 + 0.22, str(n80), ha="center", va="top" if n80 >= 5.5 else "bottom", fontsize=8, color=INK)
        rows.append(pair_rows[-1])
    ax2.set_xticks(x)
    ax2.set_xticklabels(["No additions", "+ Benguerir\ntoward Agadir", "+ Larache\ntoward Tangier", "+ Benguerir\ntoward Casablanca"], fontsize=7.5)
    ax2.set_ylim(-0.35, 6.55)
    ax2.set_yticks([0, 1, 2, 3, 4, 5, 6])
    ax2.set_ylabel("Served cases out of 6")
    ax2.tick_params(axis="x", pad=2)
    plt.setp(ax2.get_xticklabels(), rotation=18, ha="right")
    ax2.text(0.02, 1.02, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    handles = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=VERM, label="50% departure", ms=6),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, label="80% departure", ms=6),
    ]
    ax2.legend(handles=handles, frameon=False, loc="lower right", fontsize=8)
    n50_i0 = pair_rows[0]["served_50"]
    n50_i3 = pair_rows[3]["served_50"]
    n80_i0 = pair_rows[0]["served_80"]
    n80_i3 = pair_rows[3]["served_80"]
    pd.DataFrame(pair_rows).to_csv(data_dir / "A02_six_case_counts.csv", index=False)
    stem = fig_dir / "A02_coverage_dispatch"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(counts).to_csv(data_dir / "A02_coverage_dispatch.csv", index=False)
    dep.to_csv(data_dir / "A02_six_case.csv", index=False)
    sidecar = {
        "figure": "A02_coverage_dispatch",
        "question": "How much primary coverage remains after correction, and which matched low-charge cases respond to depot SOC versus sites?",
        "answer": (
            f"I0–I3 serve {counts[0]['F']}, {counts[1]['F']}, {counts[2]['F']} and {counts[3]['F']} of 34. "
            f"On the six matched cases, 50% departure is {n50_i0}/6 to {n50_i3}/6 and 80% is {n80_i0}/6 to {n80_i3}/6."
        ),
        "denominator": "34 primary cases; 6 matched low-charge truck–direction cases",
        "counts": counts,
        "six_case": {"I0_50": n50_i0, "I3_50": n50_i3, "I0_80": n80_i0, "I3_80": n80_i3},
        "export": meta,
        "rebuild": "python scripts/astra_review/build_figures.py",
        "alt_text": "Coverage bars for four infrastructure portfolios and paired 50 and 80 percent departure counts for the same six matched cases.",
    }
    write_sidecar(stem, sidecar)
    return sidecar


def build_a03() -> dict:
    apply_style()
    fig_dir, data_dir = _out()
    panel = pd.read_csv(ART / "phase2" / "panel_results.csv")
    balanced_path = ART / "phase3" / "departure_balanced" / "balanced_panel.csv"
    if balanced_path.is_file():
        balanced = pd.read_csv(balanced_path)
        panel = pd.concat([panel, balanced], ignore_index=True)
        panel = panel.drop_duplicates(["vehicle_key", "od_id", "soc_frac", "infra_tag"], keep="last")
    labels = []
    matrix = []
    nesting_fail = False
    for a, b in PAIRS:
        labels.extend([OD_LABEL[a], OD_LABEL[b]])
    cols = [
        ("eactros_600", 0.8),
        ("eactros_600", 0.5),
        ("volvo_475", 0.8),
        ("volvo_475", 0.5),
    ]
    cell_rows = []
    for od in [x for pair in PAIRS for x in pair]:
        row_codes = []
        for veh, soc in cols:
            sub = panel[(panel.vehicle_key == veh) & (panel.od_id == od) & (panel.soc_frac == soc)]
            if sub.empty:
                code = "N/A"
                nested = True
            else:
                code, nested = first_served(sub)
                if not nested:
                    nesting_fail = True
                    code = "/".join(str(sub[sub.infra_tag == t].disposition.iloc[0]) for t in ["I0", "I1", "I2", "I3"])
            row_codes.append(code)
            cell_rows.append({"od_id": od, "vehicle_key": veh, "soc_frac": soc, "code": code, "nested": nested})
        matrix.append(row_codes)

    fig = plt.figure(figsize=mm_figsize(180, 142), layout="constrained")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.12])
    ax = fig.add_subplot(gs[0, 0])
    ax_key = fig.add_subplot(gs[1, 0])
    ax_key.axis("off")
    shade = {"I0": "#D6E6F2", "I1": "#9ECAE1", "I2": "#4292C6", "I3": "#08519C", "×": "#F0F0F0", "?": "#FDD0A2", "N/A": "#FFFFFF"}
    for i, row in enumerate(matrix):
        for j, code in enumerate(row):
            color = shade.get(code, "#FFFFFF")
            ax.add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=color, edgecolor="white", lw=1.2))
            txt_color = "white" if code in {"I2", "I3"} else INK
            ax.text(j, i, code, ha="center", va="center", fontsize=9, color=txt_color, fontweight="bold")
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.set_xticks(range(4))
    ax.set_xticklabels(["eActros\n80%", "eActros\n50%", "Volvo\n80%", "Volvo\n50%"])
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    ax.grid(False)
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    n_na = sum(1 for row in cell_rows if row["code"] == "N/A")
    key = (
        "I0: no additions.  I1: + Benguerir toward Agadir.  I2: + Larache toward Tangier.\n"
        "I3: + Benguerir toward Casablanca."
    )
    if n_na:
        key += "  N/A: 50% not evaluated."
    ax_key.text(
        0.0,
        0.5,
        key,
        fontsize=7.5,
        color=INK,
        va="center",
    )
    stem = fig_dir / "A03_mission_matrix"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(cell_rows).to_csv(data_dir / "A03_mission_matrix.csv", index=False)
    sidecar = {
        "figure": "A03_mission_matrix",
        "question": "At which infrastructure step does each primary mission first become feasible?",
        "answer": (
            "Cells show the first serving portfolio, × if never served, and ? if unresolved."
            + (" N/A marks unevaluated 50% cells." if n_na else " All 50% cells use the balanced extension.")
        ),
        "denominator": "14 directions × 2 trucks × 80% and 50% when the balanced extension is present; otherwise 50% only on the three mixed-policy directions",
        "nesting_fail": nesting_fail,
        "export": meta,
        "rebuild": "python scripts/astra_review/build_figures.py",
        "alt_text": "Mission matrix of first-served infrastructure codes for fourteen directions.",
    }
    write_sidecar(stem, sidecar)
    return sidecar


def main() -> int:
    import runpy

    a01 = runpy.run_path(str(Path(__file__).with_name("build_a01.py")), run_name="build_a01")
    a01["main"]()
    reports = {"A02": build_a02(), "A03": build_a03()}
    reserve = ART / "phase3" / "reserve" / "reserve_flexibility.csv"
    if reserve.is_file():
        reports["A04"] = "pending_builder"
    print(json.dumps({k: (v.get("figure") if isinstance(v, dict) else v) for k, v in reports.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
