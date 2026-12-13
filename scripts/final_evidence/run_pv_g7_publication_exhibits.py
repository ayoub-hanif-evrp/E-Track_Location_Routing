#!/usr/bin/env python3
"""PV G7 — manuscript-ready tables/figures from authoritative + PV inventories.

Does not edit paper/. Writes figures under PV/figures and tables under PV/tables.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
FIG = PV / "figures"
TAB = PV / "tables"
G2 = PV / "g2_design_mechanism"
G1 = PV / "g1_identity_negative"


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def plot_coverage_ladder(cov: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    x = range(len(cov))
    ax.plot(list(x), cov["n_policy_rows_served"], "o-", label="Policy rows served /56")
    ax.plot(list(x), cov["n_distinct_keys_served"], "s--", label="Distinct keys served /34")
    ax.set_xticks(list(x))
    ax.set_xticklabels(cov["infra_tag"].tolist())
    ax.set_ylim(0, 56)
    ax.set_ylabel("Served count")
    ax.set_xlabel("Infrastructure configuration")
    ax.set_title("Infrastructure feasibility ladder (historical panel; two estimands)")
    ax.legend(frameon=False)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "PV_Fig_infra_ladder.png", dpi=300)
    fig.savefig(FIG / "PV_Fig_infra_ladder.pdf")
    plt.close(fig)
    cov.to_csv(FIG / "source_data" / "PV_Fig_infra_ladder.csv", index=False, lineterminator="\n")


def plot_direction_asymmetry(direction: pd.DataFrame) -> None:
    d = direction[direction["infra_tag"] == "I3"].copy()
    if d.empty:
        return
    fig, ax = plt.subplots(figsize=(8.0, 4.5))
    labels = []
    fwd = []
    rev = []
    for r in d.itertuples(index=False):
        labels.append(f"{r.vehicle_key[:1]}:{r.forward_od[:12]}")
        fwd.append(1 if r.forward_served_80 else 0)
        rev.append(1 if r.reverse_served_80 else 0)
    import numpy as np

    idx = np.arange(len(labels))
    w = 0.35
    ax.bar(idx - w / 2, fwd, w, label="Forward 80% served")
    ax.bar(idx + w / 2, rev, w, label="Reverse 80% served")
    ax.set_xticks(idx)
    ax.set_xticklabels(labels, rotation=60, ha="right", fontsize=7)
    ax.set_ylim(0, 1.2)
    ax.set_ylabel("Binary served (I3, 80% SOC)")
    ax.set_title("Matched directional coverage at 80% SOC (I3)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "PV_Fig_direction_matched_I3.png", dpi=300)
    fig.savefig(FIG / "PV_Fig_direction_matched_I3.pdf")
    plt.close(fig)
    d.to_csv(FIG / "source_data" / "PV_Fig_direction_matched_I3.csv", index=False, lineterminator="\n")


def plot_dispatch_pairs(dispatch: pd.DataFrame) -> None:
    if dispatch.empty:
        return
    fig, ax = plt.subplots(figsize=(7.0, 4.0))
    counts = {
        "unlock_by_raising_SOC": int(dispatch["unlock_by_raising_soc"].sum()),
        "both_served": int(dispatch["both_served"].sum()),
        "neither": int(dispatch["neither_served"].sum()),
        "regression": int(dispatch["regression_raise_soc"].sum()),
    }
    ax.bar(list(counts.keys()), list(counts.values()), color="#4C78A8")
    ax.set_ylabel("Paired stressed-OD cells")
    ax.set_title("Within-OD 50%→80% paired outcomes (stressed ODs only)")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "PV_Fig_dispatch_soc_paired.png", dpi=300)
    fig.savefig(FIG / "PV_Fig_dispatch_soc_paired.pdf")
    plt.close(fig)
    dispatch.to_csv(FIG / "source_data" / "PV_Fig_dispatch_soc_paired.csv", index=False, lineterminator="\n")


def plot_margin_hist() -> None:
    m = pd.read_csv(FE / "tables/results/R-T44_operating_margins.csv")
    if "operationally_served" in m.columns:
        srv = m[m["operationally_served"].astype(str).str.lower().eq("true")]
    else:
        srv = m
    col = "reserve_margin_pp" if "reserve_margin_pp" in srv.columns else None
    if col is None:
        return
    # unique keys if possible
    key_cols = [c for c in ["vehicle_key", "od_id", "soc_frac", "infra_tag"] if c in srv.columns]
    if key_cols:
        srv = srv.drop_duplicates(key_cols)
    fig, ax = plt.subplots(figsize=(7.0, 4.0))
    ax.hist(srv[col].astype(float), bins=20, color="#72B7B2", edgecolor="white")
    ax.axvline(2.0, color="#E45756", ls="--", label="2 pp")
    ax.axvline(5.0, color="#F58518", ls="--", label="5 pp")
    ax.set_xlabel("Reserve margin (percentage points)")
    ax.set_ylabel("Served keys")
    ax.set_title("Operating reserve margins (served keys)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIG / "PV_Fig_reserve_margins.png", dpi=300)
    fig.savefig(FIG / "PV_Fig_reserve_margins.pdf")
    plt.close(fig)
    srv[key_cols + [col]].to_csv(
        FIG / "source_data" / "PV_Fig_reserve_margins.csv", index=False, lineterminator="\n"
    )


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    (FIG / "source_data").mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    cov = pd.read_csv(G2 / "COVERAGE_RECOUNT.csv")
    direction = pd.read_csv(G2 / "DIRECTION_MATCHED_SOC.csv")
    dispatch = pd.read_csv(G2 / "DISPATCH_SOC_PAIRED.csv")
    plot_coverage_ladder(cov)
    plot_direction_asymmetry(direction)
    plot_dispatch_pairs(dispatch)
    plot_margin_hist()

    catalog = pd.DataFrame(
        [
            {
                "id": "PV_Fig_infra_ladder",
                "path": "figures/PV_Fig_infra_ladder.png",
                "denominator": "56 policy rows and 34 keys per I",
                "evidence_level": "historical_panel_recount",
            },
            {
                "id": "PV_Fig_direction_matched_I3",
                "path": "figures/PV_Fig_direction_matched_I3.png",
                "denominator": "reciprocal pairs at 80% SOC, I3",
                "evidence_level": "matched_directional_historical",
            },
            {
                "id": "PV_Fig_dispatch_soc_paired",
                "path": "figures/PV_Fig_dispatch_soc_paired.png",
                "denominator": "stressed OD within-OD pairs",
                "evidence_level": "paired_dispatch_historical",
            },
            {
                "id": "PV_Fig_reserve_margins",
                "path": "figures/PV_Fig_reserve_margins.png",
                "denominator": "served keys (deduped)",
                "evidence_level": "R-T44 margins",
            },
        ]
    )
    (PV / "g7_synthesis").mkdir(parents=True, exist_ok=True)
    catalog.to_csv(PV / "g7_synthesis" / "TABLE_FIGURE_CATALOG.csv", index=False, lineterminator="\n")
    meta = {"git_sha": _git_sha(), "n_figures": int(len(catalog))}
    (PV / "g7_synthesis" / "FIGURE_BUILD_META.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
