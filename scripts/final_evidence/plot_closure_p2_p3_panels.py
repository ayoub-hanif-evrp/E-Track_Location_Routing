#!/usr/bin/env python3
"""Generate direction-blind coverage and payload-envelope heatmap panels."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
TAB = FE / "tables/results"
FIG = FE / "figures/results"


def _plot_direction_blind() -> None:
    path = TAB / "R-T27_direction_blind_missions.csv"
    if not path.exists():
        print("skip R-Fig13: missing", path)
        return
    df = pd.read_csv(path)
    if df.empty:
        return
    g = (
        df.groupby(["vehicle_key", "infra_tag", "access_model"])["operationally_served"]
        .mean()
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = []
    vals = []
    for _, r in g.iterrows():
        labels.append(f"{r.vehicle_key}|{r.infra_tag}|{r.access_model}")
        vals.append(float(r.operationally_served))
    ax.barh(range(len(labels)), vals, color="#2c6e49")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_xlim(0, 1.05)
    ax.set_xlabel("Share operationally served")
    ax.set_title("Direction-aware vs direction-blind coverage (ts=2 corrected)")
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    out = FIG / "R-Figure13_direction_blind_coverage.png"
    fig.savefig(out, dpi=150)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("wrote", out)


def _plot_payload_envelope() -> None:
    # Prefer authoritative merged table (LIMIT replacements from approved successors).
    auth = TAB / "R-T28c_authoritative_payload_envelope.csv"
    hist = TAB / "R-T28_payload_envelope.csv"
    path = auth if auth.exists() else hist
    if not path.exists():
        print("skip R-Fig14: missing", path)
        return
    df = pd.read_csv(path)
    if df.empty:
        return
    # Heatmap: OD × (vehicle,payload,soc) served under corridor install
    if "infra_tag" in df.columns:
        sub = df[df["infra_tag"].astype(str) != "I0"].copy()
    else:
        sub = df.copy()
    if sub.empty:
        sub = df.copy()
    sub["col"] = (
        sub["vehicle_key"].astype(str)
        + "|p"
        + (sub["payload_kg"] / 1000).astype(int).astype(str)
        + "t|s"
        + (sub["soc_frac"] * 100).astype(int).astype(str)
    )
    # Status codes: 1=served, 0=infeasible, 0.5=LIMIT/unresolved (never equate LIMIT with INF)
    def _code(r):
        served = r.get("operationally_served")
        if served is True or str(served).lower() in {"true", "1"}:
            return 1.0
        st = str(r.get("status") or "")
        if st == "LIMIT_REACHED":
            return 0.5
        return 0.0

    sub = sub.copy()
    sub["status_code"] = sub.apply(_code, axis=1)
    pivot = sub.pivot_table(
        index="od_id",
        columns="col",
        values="status_code",
        aggfunc="max",
    ).fillna(-0.1)
    fig, ax = plt.subplots(figsize=(max(8, 0.45 * pivot.shape[1] + 3), 3.8))
    im = ax.imshow(pivot.to_numpy(dtype=float), aspect="auto", cmap="RdYlGn", vmin=0, vmax=1)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(list(pivot.index), fontsize=8)
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(list(pivot.columns), rotation=90, fontsize=7)
    src_label = "authoritative merged" if path == auth else "historical R-T28"
    ax.set_title(
        f"Payload envelope — corridor install ({src_label}; 1=served, 0.5=LIMIT, 0=infeasible)"
    )
    fig.colorbar(im, ax=ax, fraction=0.03)
    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    out = FIG / "R-Figure14_payload_envelope_heatmap.png"
    fig.savefig(out, dpi=150)
    fig.savefig(out.with_suffix(".pdf"))
    plt.close(fig)
    print("wrote", out, "from", path.name)


def main() -> int:
    _plot_direction_blind()
    _plot_payload_envelope()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
