#!/usr/bin/env python3
"""Closeout R8 — mathematical verification panels from Phase B (B1/B2/B3).

NOT a substitute for Step9 charging taper figure (old R8) or five-minute HOS screen.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PB = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_b"
B1 = PB / "B1_DOMINANCE_SCOPE.md"
B2 = PB / "oracle/B2_BENCHMARK_SUMMARY.json"
B2_REC = PB / "oracle/B2_BENCHMARK_RECORDS.csv"
B3 = PB / "certification/B3_CERTIFICATION_SUMMARY.json"
B4 = PB / "certification/B4_CERTIFICATE_DECISION.json"
FIG_R = ROOT / "results/final_evidence/figures/results"
E2 = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_e/e2"
TAB = E2 / "tables"


def main() -> int:
    for p in (B2, B3):
        if not p.is_file():
            print(f"REFUSE: missing {p}", file=sys.stderr)
            return 2

    FIG_R.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    b2 = json.loads(B2.read_text(encoding="utf-8"))
    b3 = json.loads(B3.read_text(encoding="utf-8"))
    b4 = json.loads(B4.read_text(encoding="utf-8")) if B4.is_file() else {}

    fig, axes = plt.subplots(1, 3, figsize=(12.0, 4.2), constrained_layout=True)
    fig.patch.set_facecolor("white")

    # Panel A — B2 oracle agreement
    ax = axes[0]
    labels = ["agree", "mismatch", "LIMIT"]
    vals = [int(b2.get("n_agree") or 0), int(b2.get("n_mismatch") or 0), int(b2.get("n_limit") or 0)]
    colors = ["#009E73", "#D55E00", "#E69F00"]
    bars = ax.bar(labels, vals, color=colors, edgecolor="black", linewidth=0.4)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.15, str(v), ha="center", fontsize=9)
    ax.set_ylim(0, max(vals + [1]) + max(2, int(0.15 * max(vals + [1]))))
    ax.set_ylabel("Fixture cases")
    bind = b2.get("t13_binding_taper") or {}
    bind_note = ""
    if bind:
        bind_note = (
            f"\nT13 taper {bind.get('t13_arrival')} vs T13b const {bind.get('t13b_arrival')}"
        )
    ax.set_title(
        f"A — Nonlinear oracle (B2)\nn_cases={b2.get('n_cases')}; "
        f"T12 unsafe differs={b2.get('t12_unsafe_differs')}{bind_note}"
    )

    # Panel B — B3 certification gates
    ax = axes[1]
    b3_labels = [
        "keys",
        "station\nauth",
        "cont.\nreplay",
        "disc.\nreplay",
        "HOS\nclocks",
        "verified",
        "opt.\nproven",
    ]
    b3_vals = [
        int(b3.get("n_keys") or 0),
        int(b3.get("n_station_authorization_ok") or 0),
        int(b3.get("n_continuous_replay_ok") or 0),
        int(b3.get("n_discrete_replay_ok_current") or 0),
        int(b3.get("n_hos_audit_ok_current") or 0),
        int(b3.get("n_verified_feasible_witness") or 0),
        int(b3.get("n_optimality_proven_current") or 0),
    ]
    bars = ax.bar(b3_labels, b3_vals, color="#0072B2", edgecolor="black", linewidth=0.4)
    for b, v in zip(bars, b3_vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.5, str(v), ha="center", fontsize=8)
    ax.set_ylim(0, max(b3_vals + [1]) + 8)
    ax.set_ylabel("Count")
    ax.set_title(
        "B — Declared-infra + independent HOS clocks (B3)\n"
        "(no ReplayReport hos_ok default)"
    )
    # Panel C — B1 / B4 scope text as structured bullets
    ax = axes[2]
    ax.axis("off")
    infeas = b3.get("infeasible_review") or {}
    b1_lines = [
        "C — Scope / carryover limits",
        "",
        "B1 production: compare_energy=False",
        "Energy-monotone pruning = diagnostic only",
        "State key: node,t,E_truck,E_trailer,",
        "  can_charge, HOS clocks, stationary",
        "",
        f"B3 infeasible retained: {infeas.get('still_restricted_discrete_infeasible', 'n/a')}"
        f" / {infeas.get('n', 'n/a')}",
        "Not a physical impossibility proof",
        "",
        f"B4 decision: {b4.get('decision') or b4.get('status') or (b4.get('certificate_semantics') or 'see B4 JSON')}",
    ]
    if B1.is_file():
        b1_lines.append("B1_DOMINANCE_SCOPE.md present")
    ax.text(
        0.02,
        0.98,
        "\n".join(str(x) for x in b1_lines),
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=8,
        family="monospace",
    )

    fig.suptitle(
        "R8 — Mathematical verification (Phase B closeout; not old Step9 charging/HOS panels)",
        fontsize=11,
    )

    base = FIG_R / "R-Figure8_mathematical_verification_closeout"
    fig.savefig(base.with_suffix(".png"), dpi=200)
    fig.savefig(base.with_suffix(".pdf"))
    plt.close(fig)

    compact = pd.DataFrame(
        [
            {
                "component": "B2_oracle",
                "n_cases": b2.get("n_cases"),
                "n_agree": b2.get("n_agree"),
                "n_mismatch": b2.get("n_mismatch"),
                "n_limit": b2.get("n_limit"),
                "t12_unsafe_differs": b2.get("t12_unsafe_differs"),
            },
            {
                "component": "B3_certification",
                "n_cases": b3.get("n_keys"),
                "n_agree": b3.get("n_verified_feasible_witness"),
                "n_mismatch": None,
                "n_limit": (b3.get("infeasible_review") or {}).get("still_restricted_discrete_infeasible"),
                "t12_unsafe_differs": None,
            },
        ]
    )
    compact.to_csv(TAB / "E2_R8_math_verification_compact.csv", index=False, lineterminator="\n")
    if B2_REC.is_file():
        pd.read_csv(B2_REC).to_csv(TAB / "E2_R8_b2_benchmark_records.csv", index=False, lineterminator="\n")

    src = FIG_R / "source_data"
    src.mkdir(parents=True, exist_ok=True)
    compact.to_csv(src / "R-Fig8_closeout_math_verification.csv", index=False, lineterminator="\n")

    print(f"WROTE {base.with_suffix('.png').relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
