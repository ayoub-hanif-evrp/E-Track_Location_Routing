#!/usr/bin/env python3
"""A05 terrain × speed coverage and Agadir wheel-power diagnostic."""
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

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.figure_style import BLUE, GREEN, GREY, INK, VERM, apply_style, mm_figsize, save_asset, write_sidecar
from astra_review.paths import ART, RUN, family_table, primary_panel_csv

LABELS = {
    ("stored", "peak"): "Stored, peak-adaptive",
    ("stored", "prescribed"): "Stored, prescribed",
    ("glo30_ma30", "peak"): "MA30, peak-adaptive",
    ("glo30_ma30", "prescribed"): "MA30, prescribed",
    ("glo30_ma90", "peak"): "MA90, peak-adaptive",
    ("glo30_ma90", "prescribed"): "MA90, prescribed",
}
PROFILE_STYLE = {
    "stored": (BLUE, "Stored", "-"),
    "glo30_ma30": (VERM, "MA30", "--"),
    "glo30_ma90": (GREEN, "MA90", ":"),
}


def main() -> int:
    apply_style()
    panel_path = family_table("terrain", "terrain_speed_panel.csv")
    summary_path = family_table("terrain", "terrain_speed_summary.json")
    panel = pd.read_csv(panel_path)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    current_terrain = (RUN / "phase3" / "terrain" / "terrain_speed_panel.csv").is_file()
    primary = pd.read_csv(primary_panel_csv())
    out = ART / "phase4" / "figures"
    data = ART / "phase4" / "plot_data"
    out.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=mm_figsize(180, 113), layout="constrained")
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 0.95])
    ax = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    rows = []
    order = list(LABELS)
    complete_slices = 0
    for i, (terrain, speed) in enumerate(order):
        grp = panel[(panel.terrain == terrain) & (panel.speed == speed)]
        full = len(grp) >= 136 and set(grp.infra_tag) >= {"I0", "I3"}
        if not full:
            ax.text(4.0, i, "incomplete", va="center", ha="left", fontsize=7.5, color=GREY)
            rows.append(
                {
                    "terrain": terrain,
                    "speed": speed,
                    "I0_F": None,
                    "I3_F": None,
                    "U": int((grp.disposition == "U").sum()) if len(grp) else None,
                    "delta": None,
                    "N": 34,
                    "scope": "incomplete",
                    "n_keys": int(len(grp)),
                }
            )
            continue
        complete_slices += 1
        if terrain == "stored" and speed == "peak":
            i0_cases = primary[primary.infra_tag == "I0"]
            i3_cases = primary[primary.infra_tag == "I3"]
            scope = "verified primary stored peak"
        else:
            i0_cases = grp[grp.infra_tag == "I0"]
            i3_cases = grp[grp.infra_tag == "I3"]
            scope = "corrected-geometry terrain campaign" if current_terrain else "previous-geometry terrain campaign"
        i0 = int((i0_cases.disposition == "F").sum())
        i3 = int((i3_cases.disposition == "F").sum())
        u0 = int((i0_cases.disposition == "U").sum())
        u3 = int((i3_cases.disposition == "U").sum())
        u = int((i0_cases.disposition == "U").sum()) + int((i3_cases.disposition == "U").sum())
        ax.plot([i0, i3], [i, i], color="#C5CED4", lw=1.0)
        # Separate coincident I0/I3 markers so a zero gain remains visible.
        y0 = i - 0.12 if i0 == i3 else i
        y3 = i + 0.12 if i0 == i3 else i
        ax.plot(i0, y0, "o", color=GREY, ms=6)
        ax.plot(i3, y3, "s", color=BLUE, ms=6)
        if u0:
            ax.plot([i0, i0 + u0], [i, i], color=GREY, lw=4, alpha=0.35, solid_capstyle="butt")
        if u3:
            ax.plot([i3, i3 + u3], [i, i], color=BLUE, lw=4, alpha=0.35, solid_capstyle="butt")
        ax.text(33.6, i, f"Δ {i3 - i0}; U {u}", va="center", ha="right", fontsize=7.5, color=INK)
        rows.append(
            {
                "terrain": terrain,
                "speed": speed,
                "I0_F": i0,
                "I3_F": i3,
                "U": u,
                "delta": i3 - i0,
                "N": 34,
                "scope": scope,
                "n_keys": int(len(grp)),
            }
        )
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(
        [
            LABELS[k]
            if current_terrain or k == ("stored", "peak")
            else f"{LABELS[k]} (previous geometry)"
            for k in order
        ],
        fontsize=7.5,
    )
    ax.set_xlim(0, 34)
    ax.set_xlabel("Missions out of 34")
    ax.invert_yaxis()
    ax.text(0.02, 1.02, "a", transform=ax.transAxes, fontsize=11, fontweight="bold", color=INK)
    ax.legend(
        handles=[
            plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=GREY, label="No additions", ms=6),
            plt.Line2D([0], [0], marker="s", color="none", markerfacecolor=BLUE, label="Three additions", ms=6),
        ],
        frameon=False,
        loc="upper left",
        fontsize=7.5,
    )

    power_path = family_table("terrain", "agadir_wheel_power.csv")
    power_summary = {}
    if power_path.is_file():
        power = pd.read_csv(power_path)
        cap = None
        for terrain, (color, label, ls) in PROFILE_STYLE.items():
            sub = power[power.terrain == terrain].sort_values("chainage_m")
            if sub.empty:
                continue
            ax2.plot(sub.chainage_m / 1000.0, sub.P_wheel_kw, color=color, lw=0.9, ls=ls, label=label)
            cap = float(sub.peak_cap_kw.iloc[0])
        if cap is not None:
            ax2.axhline(cap, color=INK, ls="--", lw=0.8)
            ax2.text(0.98, cap, f"peak cap {cap:.0f} kW", transform=ax2.get_yaxis_transform(), ha="right", va="bottom", fontsize=7.5)
        summary_path = family_table("terrain", "agadir_wheel_power_summary.json")
        if summary_path.is_file():
            power_summary = json.loads(summary_path.read_text(encoding="utf-8"))
            for terrain, rec in (power_summary.get("profiles") or {}).items():
                fail = rec.get("first_fail")
                if fail:
                    ax2.axvline(float(fail["chainage_m"]) / 1000.0, color=PROFILE_STYLE[terrain][0], ls=":", lw=0.7)
        ax2.set_xlabel("Chainage (km)")
        ax2.set_ylabel("Requested wheel power (kW)")
        ax2.legend(frameon=False, loc="upper right", fontsize=8)
    else:
        ax2.text(0.5, 0.5, "Three-profile wheel-power traces not yet extracted", ha="center", va="center", transform=ax2.transAxes, fontsize=8)
        ax2.set_axis_off()
    ax2.text(0.02, 1.02, "b", transform=ax2.transAxes, fontsize=11, fontweight="bold", color=INK)
    stem = out / "A05_terrain_speed"
    meta = save_asset(fig, stem, width_mm=180)
    plt.close(fig)
    pd.DataFrame(rows).to_csv(data / "A05_terrain_speed.csv", index=False)
    stored = next((r for r in rows if r["terrain"] == "stored" and r["speed"] == "peak"), {})
    sidecar = {
        "figure": "A05_terrain_speed",
        "question": "How stable are I0 and I3 counts across terrain and speed treatments?",
        "answer": (
            f"Stored peak-adaptive retains {stored.get('I0_F')}/34 to {stored.get('I3_F')}/34. "
            + "; ".join(
                f"{LABELS[(r['terrain'], r['speed'])]} {r['I0_F']}/34 to {r['I3_F']}/34"
                for r in rows
                if r.get("I0_F") is not None and not (r["terrain"] == "stored" and r["speed"] == "peak")
            )
            + (
                ". All six slices use corrected-geometry tables."
                if current_terrain
                else ". Stored peak uses the verified corrected-geometry primary panel. The other five slices are previous-geometry campaign counts and are not yet recomputed under astra_atan2_horizontal."
            )
            + f" {complete_slices}/6 slices have a complete 136-key panel."
        ),
        "rows": rows,
        "summary": summary,
        "power_summary": power_summary,
        "arc_id": "de460fd517a844be",
        "chainage_origin": "start of documented Agadir profile",
        "export": meta,
        "limitations": (
            "Decision arc 4cdd8ccfa29a6839 has no DEM profile file; panel b uses de460fd517a844be "
            "on the Agadir-to-Casablanca eActros mission. MA30/MA90 traces continue after the first peak-power violation for diagnosis only. "
            "Coverage counts come from the corrected-geometry terrain campaign."
            if current_terrain
            else "Coverage counts currently come from the previous-geometry terrain campaign and are not yet recomputed under astra_atan2_horizontal."
        ),
        "rebuild": "python scripts/astra_review/build_a05.py",
        "alt_text": "Terrain and speed coverage with requested wheel power on the documented Agadir profile.",
    }
    write_sidecar(stem, sidecar)
    print(json.dumps({"rows": rows, "export": meta}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
