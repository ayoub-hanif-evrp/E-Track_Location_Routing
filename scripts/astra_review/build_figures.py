#!/usr/bin/env python3
"""Build ASTRA release figures from validated tables. No solver calls."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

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
from astra_review.paths import ART, balanced_panel_csv, primary_panel_csv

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
    panel = pd.read_csv(primary_panel_csv())
    tags = ["I0", "I1", "I2", "I3"]
    names = [INFRA_NAMES[t] for t in tags]
    fig = plt.figure(figsize=mm_figsize(180, 94), layout="constrained")
    gs = fig.add_gridspec(2, 3, height_ratios=[0.22, 1.0], width_ratios=[1.15, 1.35, 1.05])
    key_ax = fig.add_subplot(gs[0, :])
    key_ax.axis("off")
    ax_lab = fig.add_subplot(gs[1, 0])
    ax = fig.add_subplot(gs[1, 1])
    ax2 = fig.add_subplot(gs[1, 2])
    y = np.arange(4)
    counts = []
    pair_rows = []
    for i, tag in enumerate(tags):
        grp = panel[panel.infra_tag == tag]
        cases = grp.drop_duplicates(["vehicle_key", "od_id", "soc_frac"])
        n = int(cases.shape[0])
        if n != 34:
            raise SystemExit(f"A02 expected 34 primary cases at {tag}, found {n}")
        f = int((cases.disposition == "F").sum())
        u = int((cases.disposition == "U").sum())
        counts.append({"infra": tag, "F": f, "U": u, "N": n, "pct": 100.0 * f / n})
        ax.barh(i, n, color="#E6EBEF", height=0.62, zorder=2)
        ax.barh(i, f, color=BLUE, height=0.62, zorder=3)
        if u:
            ax.barh(i, u, left=f, color="none", edgecolor=INK, hatch="///", height=0.62, zorder=4)
        label = f"{f}/{n} ({100.0 * f / n:.1f}%)"
        if f >= 10:
            ax.text(0.45, i, label, va="center", ha="left", fontsize=8.5, color="white", zorder=5)
        else:
            ax.text(f + 0.35, i, label, va="center", ha="left", fontsize=8.5, color=INK, zorder=5)
        n50 = n80 = u50 = u80 = 0
        for veh, od in LOW:
            for soc, bucket in ((0.5, "50"), (0.8, "80")):
                hit = panel[
                    (panel.vehicle_key == veh)
                    & (panel.od_id == od)
                    & (np.isclose(panel.soc_frac.astype(float), soc))
                    & (panel.infra_tag == tag)
                ]
                if len(hit) != 1:
                    raise SystemExit(f"A02 missing or duplicate six-case row {veh}|{od}|{soc}|{tag}")
                disp = str(hit.iloc[0].disposition)
                if bucket == "50":
                    n50 += int(disp == "F")
                    u50 += int(disp == "U")
                else:
                    n80 += int(disp == "F")
                    u80 += int(disp == "U")
        pair_rows.append(
            {
                "infra": tag,
                "served_50": n50,
                "served_80": n80,
                "U_50": u50,
                "U_80": u80,
                "N": 6,
                "delta_pp_80_minus_50": 100.0 * (n80 - n50) / 6.0,
            }
        )
        ax2.plot([n50, n80], [i, i], color="#C5CED4", lw=1.2, zorder=2)
        ax2.plot(n50, i, marker="s", color=VERM, ms=7, linestyle="none", zorder=3)
        ax2.plot(n80, i, marker="o", color=BLUE, ms=7, linestyle="none", zorder=3)
        if n50 == n80:
            ax2.text(n50, i - 0.28, str(n50), ha="center", va="top", fontsize=8, color=INK)
        else:
            ax2.text(n50 - 0.28, i, str(n50), ha="right", va="center", fontsize=8, color=INK)
            ax2.text(n80 + 0.28, i, str(n80), ha="left", va="center", fontsize=8, color=INK)
    ax_lab.set_xlim(0, 1)
    ax_lab.set_ylim(3.5, -0.5)
    ax_lab.axis("off")
    key_ax.text(0.00, 0.78, "Charging sites", fontsize=10, color=INK, ha="left", va="center")
    key_ax.text(0.00, 0.28, "Each row adds to the one above", fontsize=7.5, color="#5C6B73", ha="left", va="center")
    key_ax.text(0.36, 0.78, "a   Primary coverage", fontsize=10, color=INK, ha="left", va="center")
    key_ax.text(0.36, 0.28, "34 truck, route and charge combinations", fontsize=7.5, color="#5C6B73", ha="left", va="center")
    key_ax.text(0.74, 0.78, "b   Matched departures", fontsize=10, color=INK, ha="left", va="center")
    for i, name in enumerate(names):
        ax_lab.text(0.0, i, name, va="center", ha="left", fontsize=8.5, color=INK)
    ax.set_yticks([])
    ax.set_xlim(0, 34)
    ax.set_xticks([0, 10, 20, 30, 34])
    ax.set_xlabel("Cases served")
    ax.set_ylim(3.5, -0.5)
    ax2.set_yticks([])
    ax2.set_xlim(-0.7, 6.7)
    ax2.set_xticks([0, 1, 2, 3, 4, 5, 6])
    ax2.set_xlabel("Cases served out of 6")
    ax2.set_ylim(3.7, -0.55)
    handles = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=VERM, label="50% SOC", ms=6),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=BLUE, label="80% SOC", ms=6),
    ]
    key_ax.legend(handles=handles, frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.28), ncol=2, fontsize=8)
    n50_i0 = pair_rows[0]["served_50"]
    n50_i3 = pair_rows[3]["served_50"]
    n80_i0 = pair_rows[0]["served_80"]
    n80_i3 = pair_rows[3]["served_80"]
    pd.DataFrame(pair_rows).to_csv(data_dir / "A02_six_case_counts.csv", index=False)
    stem = fig_dir / "A02_coverage_dispatch"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(counts).to_csv(data_dir / "A02_coverage_dispatch.csv", index=False)
    pd.DataFrame(pair_rows).to_csv(data_dir / "A02_six_case.csv", index=False)
    sidecar = {
        "figure": "A02_coverage_dispatch",
        "question": "How much primary coverage remains after correction, and which matched low-charge cases respond to depot SOC versus sites?",
        "answer": (
            f"I0–I3 serve {counts[0]['F']}, {counts[1]['F']}, {counts[2]['F']} and {counts[3]['F']} of 34. "
            f"On the six matched cases, 50% departure is {n50_i0}/6 to {n50_i3}/6 and 80% is {n80_i0}/6 to {n80_i3}/6."
        ),
        "denominator": "34 primary cases; 6 matched low-charge truck–direction cases",
        "counts": counts,
        "six_case": pair_rows,
        "export": meta,
        "rebuild": "python scripts/astra_review/build_figures.py",
        "alt_text": "Shared site labels, primary coverage bars out of 34, and paired 50 and 80 percent departure dots out of 6.",
    }
    write_sidecar(stem, sidecar)
    return sidecar


def build_a03() -> dict:
    apply_style()
    fig_dir, data_dir = _out()
    panel = pd.read_csv(primary_panel_csv())
    balanced_path = balanced_panel_csv()
    unverified_balanced = False
    if balanced_path is not None:
        balanced = pd.read_csv(balanced_path)
        keys = ["vehicle_key", "od_id", "soc_frac", "infra_tag"]
        overlap = panel.merge(balanced, on=keys, suffixes=("_p", "_b"))
        if len(overlap) and not (overlap.disposition_p == overlap.disposition_b).all():
            raise SystemExit("A03 primary and balanced dispositions disagree on common keys")
        panel = pd.concat([panel, balanced], ignore_index=True)
        if panel.duplicated(keys).any():
            panel = panel.drop_duplicates(keys, keep="first")
    else:
        unverified_balanced = True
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
                if unverified_balanced:
                    code, nested = "N/A", True
                    row_codes.append(code)
                    cell_rows.append({"od_id": od, "vehicle_key": veh, "soc_frac": soc, "code": code, "nested": nested})
                    continue
                raise SystemExit(f"A03 missing expected row {veh}|{od}|{soc}")
            if len(sub) != 4:
                raise SystemExit(f"A03 expected four infrastructure rows for {veh}|{od}|{soc}, found {len(sub)}")
            else:
                code, nested = first_served(sub)
                if not nested:
                    nesting_fail = True
                    code = "/".join(str(sub[sub.infra_tag == t].disposition.iloc[0]) for t in ["I0", "I1", "I2", "I3"])
            row_codes.append(code)
            cell_rows.append({"od_id": od, "vehicle_key": veh, "soc_frac": soc, "code": code, "nested": nested})
        matrix.append(row_codes)

    fig = plt.figure(figsize=mm_figsize(180, 148), layout="constrained")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 0.16])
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
        "I0: no additions.   I1: + Benguerir toward Agadir.   I2: + Larache toward Tangier.\n"
        "I3: + Benguerir toward Casablanca.   ×: never served.   ?: unresolved first service.\n"
        + (
            "N/A: 50% cell not in the verified primary panel."
            if unverified_balanced
            else "All 14 directions are shown at 50% and 80% from the balanced 224-key design."
        )
    )
    if n_na and not unverified_balanced:
        raise SystemExit("A03 has N/A cells after the balanced extension")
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
            + (
                " N/A marks 50% cells whose balanced-extension rows have not been recomputed under corrected geometry."
                if n_na
                else " All 50% cells use the verified balanced extension."
            )
        ),
        "denominator": "14 directions × 2 trucks × 80% and 50%; N/A cells are unverified under the current geometry",
        "limitation": (
            "Previous-geometry balanced rows are not plotted. Common keys must agree with the verified primary panel."
            if unverified_balanced
            else "Balanced extension rows come from the versioned corrected-geometry run."
        ),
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
