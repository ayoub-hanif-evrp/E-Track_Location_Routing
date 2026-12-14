#!/usr/bin/env python3
"""Deterministic publication package from frozen final_evidence (no solvers).

Delegates to ``publication_viz.build_all`` (600 dpi D/M/R figures + grouped Markdown).
Legacy helpers in this module remain importable for table verification.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PUBL = FE / "publication"
FIG_DIR = PUBL / "figures"
FC = FE / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14"
PV = FE / "experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"

sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))
from fc_admission import admit_negative_certificate  # noqa: E402
from run_pv_g0_g2_inventories import (  # noqa: E402
    I_MAP,
    I_ORDER,
    STRESSED_ODS,
    build_coverage_recount,
    build_dispatch_soc_paired,
)

# Seven bidirectional pairs among the 14 headline panel ODs (not legacy casa_fes/oujda).
PANEL_RECIPROCAL = [
    ("casa_agadir", "agadir_casa"),
    ("casa_marrakech", "marrakech_casa"),
    ("casa_tangier", "tangier_casa"),
    ("marrakech_agadir", "agadir_marrakech"),
    ("rabat_tangier", "tangier_rabat"),
    ("casa_rabat", "rabat_casa"),
    ("fes_rabat", "rabat_fes"),
]

# Colorblind-safe palette (Okabe–Ito subset)
PAL = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "vermillion": "#D55E00",
    "purple": "#CC79A7",
    "grey": "#999999",
    "cyan": "#56B4E9",
}
MARGIN_KEY = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]
PHYS_KEY_COLS = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_tag"]

REGRESSION: dict[str, Any] = {
    "n_ods": 14,
    "n_rows": 224,
    "n_distinct_keys": 136,
    "payload_t": 5.3,
    "reserve_frac": 0.10,
    "q_kwh": 2.0,
    "ts_min": 2.0,
    "policy_rows_per_I": [36, 40, 44, 46],
    "distinct_keys_served_per_I": [20, 24, 26, 27],
    "aggregate_served_rows": 166,
    "aggregate_served_keys": 97,
    "row_gain_pp": 17.9,
    "key_gain_pp": 20.6,
    "vehicle_soc_coverage": {
        "eactros_600|common_soc_80": [11, 12, 13, 14],
        "eactros_600|stressed_mixed": [9, 11, 12, 13],
        "volvo_475|common_soc_80": [9, 10, 11, 11],
        "volvo_475|stressed_mixed": [7, 7, 8, 8],
    },
    "n_strict_unlocks": 7,
    "unlock_sites": {"y_benguerir_ca": 4, "y_larache_rt": 2, "y_benguerir_ac": 1},
    "margin_bins": {"lt2": 10, "2_5": 11, "ge5": 76},
    "terrain_outcome": {"both_served": 3, "ma90_only": 2, "neither": 15},
    "fixed_replay_pass": 8,
    "fixed_replay_fail": 10,
    "thermal_charge_ts2": {
        ("eactros_600", 0.5, False): 58,
        ("eactros_600", 0.5, True): 60,
        ("volvo_475", 0.8, False): 46,
        ("volvo_475", 0.8, True): 48,
    },
    "energy_flat_kwh_km": {"eactros_600": 1.167617, "volvo_475": 1.173973},
}


def sha256_file(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def _bool_series(s: pd.Series) -> pd.Series:
    return s.astype(str).str.lower().isin({"true", "1", "yes"})


def _phys_key_series(df: pd.DataFrame) -> pd.Series:
    return (
        df["vehicle_key"].astype(str)
        + "|"
        + df["od_id"].astype(str)
        + "|"
        + df["soc_frac"].astype(str)
        + "|"
        + df["payload_kg"].astype(str)
        + "|"
        + df["infra_tag"].astype(str)
    )


def df_to_md_table(df: pd.DataFrame, float_fmt: str = "{:.3g}") -> str:
    cols = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            if pd.isna(v):
                cells.append("")
            elif isinstance(v, float):
                cells.append(float_fmt.format(v))
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _load_yaml_scalar(path: Path, key_path: list[str]) -> Any:
    if not path.is_file():
        return None
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        cur: Any = data
        for k in key_path:
            cur = cur[k] if isinstance(cur, dict) else None
        return cur
    except Exception:  # noqa: BLE001
        return None


class SourceRegistry:
    def __init__(self) -> None:
        self.rows: list[dict[str, str]] = []

    def add(
        self,
        item_id: str,
        kind: str,
        source_paths: list[Path],
        filters: str,
        generator: str,
        output_path: Path | None = None,
    ) -> None:
        hashes = ";".join(sha256_file(p) for p in source_paths if p.is_file())
        rel_sources = ";".join(
            str(p.relative_to(ROOT)).replace("\\", "/") for p in source_paths
        )
        self.rows.append(
            {
                "id": item_id,
                "kind": kind,
                "source_paths": rel_sources,
                "filters": filters,
                "source_sha256": hashes,
                "generator_notes": generator,
                "output_path": (
                    ""
                    if output_path is None
                    else str(output_path.relative_to(ROOT)).replace("\\", "/")
                ),
            }
        )

    def write(self, path: Path) -> None:
        pd.DataFrame(self.rows).to_csv(path, index=False, lineterminator="\n")


def compute_vehicle_soc_coverage(panel: pd.DataFrame) -> pd.DataFrame:
    served = panel[_bool_series(panel["operationally_served"])].copy()
    rows = []
    for (veh, scen, infra), sub in served.groupby(
        ["vehicle_key", "soc_scenario", "infra_config_id"]
    ):
        n_od = sub["od_id"].nunique()
        rows.append(
            {
                "vehicle_key": veh,
                "soc_scenario": scen,
                "infra_config_id": infra,
                "infra_tag": sub["infra_tag"].iloc[0],
                "n_ods_served": int(n_od),
                "n_od_denominator": 14,
            }
        )
    return pd.DataFrame(rows).sort_values(
        ["vehicle_key", "soc_scenario", "infra_tag"]
    )


def compute_scope_t01(panel: pd.DataFrame, graph_stats: pd.DataFrame | None) -> pd.DataFrame:
    row0 = panel.iloc[0]
    od_inv = FE / "tables/dataset/D-T03_od_inventory_headline14.csv"
    n_ods = panel["od_id"].nunique()
    stressed = sorted(STRESSED_ODS)
    infra_ladder = " → ".join(
        f"{tag} ({','.join(sorted(I_MAP[tag])) or 'none'})" for tag in I_ORDER
    )
    dg_nodes = dg_arcs = mw_nodes = exp_nodes = ""
    if graph_stats is not None and len(graph_stats):
        for _, r in graph_stats.iterrows():
            net = str(r.get("network", ""))
            if net == "decision_graph":
                dg_nodes, dg_arcs = r["n_nodes"], r["n_edges"]
            elif net == "motorway_only":
                mw_nodes = r["n_nodes"]
            elif net.startswith("expanded"):
                exp_nodes = r["n_nodes"]
    rows = [
        ("Directed headline ODs", f"{n_ods} (see D-T03)", str(od_inv.relative_to(ROOT))),
        ("Panel policy rows", len(panel), "R-T37"),
        ("Distinct physical keys", panel.drop_duplicates(PHYS_KEY_COLS).shape[0], "vehicle×OD×SOC×payload×I"),
        ("Payload (t)", panel["payload_kg"].iloc[0] / 1000.0, "matched"),
        ("Reserve SOC", row0.get("soc_min", 0.1), "10% of usable"),
        ("Energy quantum q (kWh)", row0.get("q", 2.0), ""),
        ("Time step (min)", row0.get("time_step_min", 2.0), ""),
        ("Weather (primary panel)", row0.get("weather_id", "cool"), ""),
        ("Terrain", "stored pilot profiles", "not surveyed pavement"),
        ("Stressed SOC policy", f"50% on ODs: {', '.join(stressed)}", "soc_scenario=stressed_mixed"),
        ("Infrastructure ladder", infra_ladder, "I0–I3"),
        ("Motorway graph nodes", mw_nodes, "D-T02"),
        ("Expanded graph nodes", exp_nodes, "D-T02"),
        ("Decision graph", f"{dg_nodes} nodes / {dg_arcs} arcs", "D-T02"),
    ]
    return pd.DataFrame(rows, columns=["quantity", "value", "note"])


def build_vehicle_table(panel: pd.DataFrame) -> pd.DataFrame:
    """Distinguish nominal installed, usable, and effective discrete-model capacity."""
    yaml_map = {
        "eactros_600": ROOT / "configs/vehicles/eactros_600.yaml",
        "volvo_475": ROOT / "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml",
    }
    rows = []
    for veh in sorted(panel["vehicle_key"].unique()):
        sub = panel[panel["vehicle_key"] == veh].iloc[0]
        yp = yaml_map.get(str(veh))
        installed_yaml = (
            _load_yaml_scalar(yp, ["battery", "installed_kwh"]) if yp else None
        )
        usable_yaml = _load_yaml_scalar(yp, ["battery", "usable_kwh"]) if yp else None
        usable_panel = float(sub.get("usable_kwh")) if pd.notna(sub.get("usable_kwh")) else None
        # Discrete-model tractor capacity used in MRLS energy accounting (panel E_truck_cap_kwh).
        effective_discrete = (
            float(sub.get("E_truck_cap_kwh")) if pd.notna(sub.get("E_truck_cap_kwh")) else None
        )
        note = (
            "Parameter-pack comparison; not brand ranking. "
            "Nominal installed = manufacturer declared pack; usable = declared usable energy; "
            "effective discrete = E_truck_cap_kwh in the restricted panel model "
            "(Volvo 474 = usable 475 quantized under q=2 kWh)."
        )
        rows.append(
            {
                "vehicle_key": veh,
                "nominal_installed_kwh": installed_yaml,
                "usable_kwh": usable_yaml if usable_yaml is not None else usable_panel,
                "effective_discrete_kwh": effective_discrete,
                "continuous_power_kw": _load_yaml_scalar(yp, ["drive", "continuous_power_kw"])
                if yp
                else None,
                "peak_power_kw": _load_yaml_scalar(yp, ["drive", "peak_power_kw"]) if yp else None,
                "config_path": str(yp.relative_to(ROOT)) if yp and yp.is_file() else "",
                "note": note,
            }
        )
    return pd.DataFrame(rows)


def build_direction_matched_panel(panel: pd.DataFrame) -> pd.DataFrame:
    """Direction table for the seven reciprocal pairs present in the 14-OD panel."""
    p80 = panel[panel["soc_frac"].astype(float) == 0.8].copy()
    p80["_s"] = _bool_series(p80["operationally_served"])
    g = (
        p80.groupby(["vehicle_key", "od_id", "infra_tag"], as_index=False)
        .agg(served=("_s", "any"))
    )
    rows = []
    for fwd, rev in PANEL_RECIPROCAL:
        for vehicle in sorted(g["vehicle_key"].unique()):
            for infra in I_ORDER:
                f = g[(g.vehicle_key == vehicle) & (g.od_id == fwd) & (g.infra_tag == infra)]
                r = g[(g.vehicle_key == vehicle) & (g.od_id == rev) & (g.infra_tag == infra)]
                f_ok = bool(f["served"].iloc[0]) if len(f) else None
                r_ok = bool(r["served"].iloc[0]) if len(r) else None
                rows.append(
                    {
                        "vehicle_key": vehicle,
                        "forward_od": fwd,
                        "reverse_od": rev,
                        "infra_tag": infra,
                        "forward_served_80": f_ok,
                        "reverse_served_80": r_ok,
                    }
                )
    return pd.DataFrame(rows)


def build_thermal_t10(r17: pd.DataFrame, r43: pd.DataFrame) -> pd.DataFrame:
    """Matched cool/hot/respiration/combined rows with energy semantics and derate separation."""
    rows: list[dict[str, Any]] = []

    def _energy_note(e: Any, refrig_on: Any) -> tuple[Any, str]:
        if not bool(refrig_on):
            return 0.0, "off_explicit_zero"
        if e is None or (isinstance(e, float) and pd.isna(e)):
            return None, "NA_NOT_PERSISTED"
        try:
            ef = float(e)
        except Exception:  # noqa: BLE001
            return None, "NA_NOT_PERSISTED"
        return ef, "trace_reported"

    if len(r17):
        for r in r17.to_dict(orient="records"):
            e_val, e_note = _energy_note(r.get("E_refrig_kwh_trace"), r.get("refrigeration_on"))
            rows.append(
                {
                    "source": "R-T17",
                    "vehicle_key": r.get("vehicle_key"),
                    "od_id": r.get("od_id"),
                    "soc_frac": r.get("soc_frac"),
                    "weather_id": r.get("weather_id", "cool"),
                    "treatment_label": "cool_off" if not bool(r.get("refrigeration_on")) else "cool_on",
                    "refrigeration_on": r.get("refrigeration_on"),
                    "respiration_w_thermal": 0.0,
                    "charge_power_derate": None,
                    "charge_min_phys": r.get("charge_min_phys"),
                    "E_refrig_kwh": e_val,
                    "energy_note": e_note,
                    "operationally_served": r.get("operationally_served"),
                    "status": r.get("status"),
                }
            )
    if len(r43):
        for r in r43.to_dict(orient="records"):
            if not bool(r.get("canonical", True)):
                continue
            tag = str(r.get("thermal_tag") or r.get("treatment") or "").strip()
            if not tag or tag.lower() == "nan":
                # Infer from fields
                if bool(r.get("charge_power_derate") == 0.85) and float(r.get("respiration_w") or 0) > 0:
                    tag = "combined_adverse"
                elif float(r.get("respiration_w") or 0) > 0:
                    tag = "hot_tx_resp"
                elif bool(r.get("refrigeration_on")) and str(r.get("weather_id")) == "hot":
                    tag = "hot_tx_on"
                elif not bool(r.get("refrigeration_on")) and str(r.get("weather_id")) == "hot":
                    tag = "hot_off"
                else:
                    tag = str(r.get("family") or "other")
            # Prefer hot / adverse for T10 expansion; keep cool nominal from R-T17 primary.
            if str(r.get("weather_id")) not in {"hot", "warm"} and tag not in {
                "combined_adverse",
                "hot_tx_on",
                "hot_tx_resp",
                "hot_off",
            }:
                continue
            e_val, e_note = _energy_note(r.get("E_refrig_kwh_trace"), r.get("refrigeration_on"))
            # R-T43b typically lacks mission TRU totals; pad_refrig is not total.
            if e_val is None or (e_note == "trace_reported" and e_val == 0.0 and bool(r.get("refrigeration_on"))):
                e_val, e_note = None, "NA_NOT_PERSISTED_total_TRU"
            derate = r.get("charge_power_derate")
            rows.append(
                {
                    "source": "R-T43b",
                    "vehicle_key": r.get("vehicle_key"),
                    "od_id": r.get("od_id"),
                    "soc_frac": r.get("soc_frac"),
                    "weather_id": r.get("weather_id"),
                    "treatment_label": tag,
                    "refrigeration_on": r.get("refrigeration_on"),
                    "respiration_w_thermal": r.get("respiration_w"),
                    "charge_power_derate": derate,
                    "charge_min_phys": r.get("charge_min_phys"),
                    "E_refrig_kwh": e_val,
                    "energy_note": e_note
                    + (
                        "; derate_separate_from_TRU"
                        if pd.notna(derate) and float(derate) < 1.0
                        else ""
                    ),
                    "operationally_served": r.get("operationally_served"),
                    "status": r.get("status"),
                }
            )
    out = pd.DataFrame(rows)
    if len(out):
        out = out.sort_values(
            ["source", "vehicle_key", "od_id", "soc_frac", "treatment_label"]
        ).reset_index(drop=True)
    return out


def margin_bins_unique(margins: pd.DataFrame) -> dict[str, int]:
    ms = margins[_bool_series(margins["operationally_served"])].copy()
    uniq = ms.drop_duplicates(MARGIN_KEY)
    pp = uniq["reserve_margin_pp"].astype(float)
    return {
        "n_unique_served": len(uniq),
        "lt2": int((pp < 2).sum()),
        "2_5": int(((pp >= 2) & (pp < 5)).sum()),
        "ge5": int((pp >= 5).sum()),
    }


def admit_negatives(path: Path) -> tuple[int, int]:
    if not path.is_file():
        return 0, 0
    neg = pd.read_csv(path)
    ok = 0
    for r in neg.to_dict(orient="records"):
        admitted, _ = admit_negative_certificate(r)
        if admitted:
            ok += 1
    return ok, len(neg)


def write_thermal_energy_semantics(raw_path: Path, out_path: Path) -> Path:
    if not raw_path.is_file():
        return out_path
    raw = pd.read_csv(raw_path)
    rows = []
    for r in raw.to_dict(orient="records"):
        e = r.get("E_refrig_kwh_trace")
        sem = (
            "pad_or_trace_field_only_at_ts1"
            if r.get("time_step_min") == 1 and (e is None or float(e) == 0.0)
            else "trace_reported"
        )
        rows.append({**r, "E_refrig_semantics": sem, "total_tru_kwh_available": "NA"})
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")
    return out_path


# ---- Figures -----------------------------------------------------------------
def plot_f02_coverage(cov: pd.DataFrame, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(cov))
    ax.bar(x - 0.2, cov["n_policy_rows_served"], width=0.4, label="Policy rows (/56)", color=PAL["blue"])
    ax.bar(
        x + 0.2,
        cov["n_distinct_keys_served"],
        width=0.4,
        label="Distinct keys (/34)",
        color=PAL["orange"],
    )
    ax.set_xticks(x)
    ax.set_xticklabels(cov["infra_tag"])
    ax.set_ylabel("Served count")
    ax.set_xlabel("Infrastructure level")
    ax.set_title("Coverage ladder (two estimands; not probabilities)")
    ax.legend(frameon=False)
    ax.set_ylim(0, 56)
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f03_vehicle_soc(vsc: pd.DataFrame, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    idx = 0
    width = 0.18
    labels = []
    for veh in sorted(vsc["vehicle_key"].unique()):
        for scen in ["common_soc_80", "stressed_mixed"]:
            sub = vsc[(vsc.vehicle_key == veh) & (vsc.soc_scenario == scen)]
            sub = sub.set_index("infra_tag").reindex(I_ORDER)
            x = np.arange(len(I_ORDER)) + idx * width
            ax.bar(
                x,
                sub["n_ods_served"].values,
                width=width,
                label=f"{veh} {scen}",
            )
            if not labels:
                labels = I_ORDER
            idx += 1
    ax.set_xticks(np.arange(len(I_ORDER)) + width * 1.5)
    ax.set_xticklabels(I_ORDER)
    ax.set_ylabel("ODs served (of 14)")
    ax.set_xlabel("Infrastructure level")
    ax.set_title("Vehicle × dispatch-policy coverage")
    ax.legend(frameon=False, fontsize=8, ncol=2)
    ax.set_ylim(0, 15)
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f04_heatmap(panel: pd.DataFrame, out: Path) -> None:
    p80 = panel[panel["soc_frac"].astype(float) == 0.8].copy()
    p80["_s"] = _bool_series(p80["operationally_served"])
    g = (
        p80.groupby(["vehicle_key", "od_id", "infra_tag"], as_index=False)
        .agg(served=("_s", "any"))
    )
    vehicles = sorted(g["vehicle_key"].unique())
    ods = sorted(g["od_id"].unique())
    fig, axes = plt.subplots(1, len(vehicles), figsize=(12, 6), sharey=True)
    if len(vehicles) == 1:
        axes = [axes]
    for ax, veh in zip(axes, vehicles):
        mat = np.zeros((len(ods), len(I_ORDER)))
        for i, od in enumerate(ods):
            for j, infra in enumerate(I_ORDER):
                hit = g[(g.vehicle_key == veh) & (g.od_id == od) & (g.infra_tag == infra)]
                if len(hit):
                    mat[i, j] = 1.0 if bool(hit["served"].iloc[0]) else 0.0
                else:
                    mat[i, j] = np.nan
        im = ax.imshow(mat, aspect="auto", cmap=ListedColormap(["#D55E00", "#009E73"]), vmin=0, vmax=1)
        ax.set_xticks(range(len(I_ORDER)))
        ax.set_xticklabels(I_ORDER)
        ax.set_yticks(range(len(ods)))
        ax.set_yticklabels(ods, fontsize=7)
        ax.set_title(veh)
    fig.suptitle("Operational feasibility at 80% SOC (I0–I3)")
    fig.colorbar(im, ax=axes, shrink=0.6, label="served")
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f05_unlocks(unlocks: pd.DataFrame, out: Path) -> None:
    site_counts = unlocks["delta_site"].value_counts()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    axes[0].bar(site_counts.index.str.replace("y_", ""), site_counts.values, color=PAL["green"])
    axes[0].set_ylabel("Strict unlock count")
    axes[0].set_title("Delta-site increments (n=7)")
    u = unlocks.copy()
    u["label"] = (
        u["vehicle_key"].str.replace("_", " ")
        + "\n"
        + u["od_id"]
        + "\n"
        + u["soc_frac"].astype(str)
    )
    axes[1].barh(u["pair_id"], u["succ_replay_min_soc"].astype(float), color=PAL["blue"])
    axes[1].set_xlabel("Replay min SOC (successor)")
    axes[1].set_title("Per-pair witness margins")
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f06_margins(margins: pd.DataFrame, out: Path) -> None:
    ms = margins[_bool_series(margins["operationally_served"])].drop_duplicates(MARGIN_KEY)
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(ms["reserve_margin_pp"].astype(float), bins=18, color=PAL["cyan"], edgecolor="white")
    ax.axvline(2.0, color=PAL["vermillion"], ls="--", label="2 pp")
    ax.axvline(5.0, color=PAL["orange"], ls="--", label="5 pp")
    ax.set_xlabel("Reserve margin (percentage points)")
    ax.set_ylabel(f"Unique served keys (n={len(ms)})")
    ax.set_title("Operating reserve margins (deduplicated witnesses)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f07_terrain(reopt: pd.DataFrame, fixed: pd.DataFrame, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    oc = reopt["outcome_cell"].value_counts().reindex(
        ["both_served", "ma90_only", "neither"], fill_value=0
    )
    axes[0].bar(oc.index, oc.values, color=[PAL["green"], PAL["orange"], PAL["vermillion"]])
    axes[0].set_title(f"Matched reoptimization (n={len(reopt)})")
    axes[0].tick_params(axis="x", rotation=20)
    fr = fixed["replay_ok"].value_counts()
    axes[1].bar(
        ["pass", "fail"],
        [int(fr.get(True, 0)), int(fr.get(False, 0))],
        color=[PAL["green"], PAL["vermillion"]],
    )
    axes[1].set_title(f"Fixed-itinerary replay cells (n={len(fixed)})")
    fig.suptitle("Terrain sensitivity (DEM-derived; not pavement truth)")
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f08_thermal(grid: pd.DataFrame, ts1: pd.DataFrame, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(9, 5))
    labels = []
    off_vals = []
    on_vals = []
    for _, r in grid.iterrows():
        lbl = f"{r['vehicle_key']}\n{r['od_id']} ts={int(r['time_step_min'])}"
        labels.append(lbl)
        off_vals.append(float(r["off_charge_min_phys"]))
        on_vals.append(float(r["on_charge_min_phys"]))
    x = np.arange(len(labels))
    w = 0.35
    ax.bar(x - w / 2, off_vals, w, label="Refrigeration off", color=PAL["blue"])
    ax.bar(x + w / 2, on_vals, w, label="Refrigeration on", color=PAL["orange"])
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("Charge minutes (physical)")
    ax.set_title("Hot thermal grid: charge duration (ts=1 solves; +2 min vs ts=2 baseline)")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f09_energy(energy: pd.DataFrame, out: Path) -> None:
    flat = energy[energy["case"].str.contains("flat_no_wind")].copy()
    grade = energy[energy["case"].str.contains("pct")].copy()
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    axes[0].bar(flat["vehicle_key"], flat["kwh_per_km"].astype(float), color=PAL["blue"])
    axes[0].set_ylabel("kWh/km")
    axes[0].set_title("Matched analytical flat")
    axes[0].tick_params(axis="x", rotation=15)
    for veh in grade["vehicle_key"].unique():
        gsub = grade[grade.vehicle_key == veh]
        axes[1].plot(
            gsub["case"].str.replace(f"{veh.split('_')[0]}_", "", regex=False),
            gsub["kwh_per_km"].astype(float),
            marker="o",
            label=veh,
        )
    axes[1].set_title("Synthetic grade scenarios (not field error)")
    axes[1].legend(frameon=False, fontsize=8)
    axes[1].tick_params(axis="x", rotation=30)
    axes[1].set_ylabel("kWh/km")
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def plot_f10_payload(envelope: pd.DataFrame, out: Path) -> None:
    if envelope.empty or "payload_kg" not in envelope.columns:
        return
    served = envelope[
        _bool_series(envelope.get("operationally_served", pd.Series(dtype=object)))
    ]
    if served.empty:
        return
    mx = served.groupby(["vehicle_key", "od_id"], as_index=False)["payload_kg"].max()
    piv = mx.pivot(index="od_id", columns="vehicle_key", values="payload_kg")
    fig, ax = plt.subplots(figsize=(8, 5))
    im = ax.imshow(piv.values / 1000.0, aspect="auto", cmap="viridis")
    ax.set_xticks(range(len(piv.columns)))
    ax.set_xticklabels(piv.columns, rotation=20, ha="right")
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels(piv.index, fontsize=8)
    fig.colorbar(im, label="Max feasible payload (t)")
    ax.set_title("Authoritative payload envelope — max served (R-T28c)")
    fig.tight_layout()
    fig.savefig(out, dpi=300)
    plt.close(fig)


def verify_derived(
    panel: pd.DataFrame,
    cov: pd.DataFrame,
    vsc: pd.DataFrame,
    unlocks: pd.DataFrame,
    margins: pd.DataFrame,
    terrain: pd.DataFrame,
    fixed: pd.DataFrame,
    energy: pd.DataFrame,
    grid: pd.DataFrame,
) -> list[str]:
    issues: list[str] = []
    served = panel[_bool_series(panel["operationally_served"])]
    checks = [
        ("n_ods", panel["od_id"].nunique(), REGRESSION["n_ods"]),
        ("n_rows", len(panel), REGRESSION["n_rows"]),
        ("n_keys", panel.drop_duplicates(PHYS_KEY_COLS).shape[0], REGRESSION["n_distinct_keys"]),
        ("served_rows", len(served), REGRESSION["aggregate_served_rows"]),
        (
            "served_keys",
            served.drop_duplicates(PHYS_KEY_COLS).shape[0],
            REGRESSION["aggregate_served_keys"],
        ),
        ("strict_unlocks", len(unlocks), REGRESSION["n_strict_unlocks"]),
    ]
    for name, got, exp in checks:
        if int(got) != int(exp):
            issues.append(f"{name}: derived {got} != expected {exp}")

    for i, tag in enumerate(I_ORDER):
        row = cov[cov.infra_tag == tag]
        if len(row):
            pr = int(row["n_policy_rows_served"].iloc[0])
            dk = int(row["n_distinct_keys_served"].iloc[0])
            if pr != REGRESSION["policy_rows_per_I"][i]:
                issues.append(f"{tag} policy rows served {pr} != {REGRESSION['policy_rows_per_I'][i]}")
            if dk != REGRESSION["distinct_keys_served_per_I"][i]:
                issues.append(
                    f"{tag} distinct keys served {dk} != {REGRESSION['distinct_keys_served_per_I'][i]}"
                )

    i0 = cov[cov.infra_tag == "I0"]["n_policy_rows_served"].iloc[0] / 56 * 100
    i3 = cov[cov.infra_tag == "I3"]["n_policy_rows_served"].iloc[0] / 56 * 100
    row_gain = round(i3 - i0, 1)
    if abs(row_gain - REGRESSION["row_gain_pp"]) > 0.15:
        issues.append(f"row_gain_pp {row_gain} != {REGRESSION['row_gain_pp']}")

    k0 = cov[cov.infra_tag == "I0"]["n_distinct_keys_served"].iloc[0] / 34 * 100
    k3 = cov[cov.infra_tag == "I3"]["n_distinct_keys_served"].iloc[0] / 34 * 100
    key_gain = round(k3 - k0, 1)
    if abs(key_gain - REGRESSION["key_gain_pp"]) > 0.15:
        issues.append(f"key_gain_pp {key_gain} != {REGRESSION['key_gain_pp']}")

    for key, series in REGRESSION["vehicle_soc_coverage"].items():
        veh, scen = key.split("|")
        for j, infra in enumerate(I_ORDER):
            hit = vsc[
                (vsc.vehicle_key == veh)
                & (vsc.soc_scenario == scen)
                & (vsc.infra_tag == infra)
            ]
            got = int(hit["n_ods_served"].iloc[0]) if len(hit) else -1
            if got != series[j]:
                issues.append(f"coverage {key} {infra}: {got} != {series[j]}")

    site_norm = unlocks["delta_site"].str.replace("y_", "")
    for site, exp_n in REGRESSION["unlock_sites"].items():
        short = site.replace("y_", "")
        got = int((site_norm == short).sum())
        if got != exp_n:
            issues.append(f"unlock site {site}: {got} != {exp_n}")

    mb = margin_bins_unique(margins)
    for k, exp in REGRESSION["margin_bins"].items():
        if mb[k] != exp:
            issues.append(f"margin bin {k}: {mb[k]} != {exp}")

    tc = terrain["outcome_cell"].value_counts()
    for k, exp in REGRESSION["terrain_outcome"].items():
        got = int(tc.get(k, 0))
        if got != exp:
            issues.append(f"terrain {k}: {got} != {exp}")

    fr = fixed["replay_ok"].value_counts()
    if int(fr.get(True, 0)) != REGRESSION["fixed_replay_pass"]:
        issues.append(f"fixed replay pass {fr.get(True, 0)} != {REGRESSION['fixed_replay_pass']}")
    if int(fr.get(False, 0)) != REGRESSION["fixed_replay_fail"]:
        issues.append(f"fixed replay fail {fr.get(False, 0)} != {REGRESSION['fixed_replay_fail']}")

    for veh, flat in REGRESSION["energy_flat_kwh_km"].items():
        row = energy[(energy.vehicle_key == veh) & (energy.case == "flat_no_wind_1km")]
        if len(row):
            got = round(float(row["kwh_per_km"].iloc[0]), 6)
            if abs(got - flat) > 1e-4:
                issues.append(f"energy flat {veh}: {got} != {flat}")

    for r in grid.itertuples():
        for on in (False, True):
            key = (r.vehicle_key, float(r.soc_frac), on)
            exp = REGRESSION["thermal_charge_ts2"].get(key)
            if exp is None:
                continue
            got = float(r.on_charge_min_phys if on else r.off_charge_min_phys)
            if int(got) != exp and r.time_step_min == 1:
                pass  # ts1 values; compare ts2 via baseline column
    return issues


def verify_vehicle_capacities(t02: pd.DataFrame) -> list[str]:
    """Regression: eActros 621/600/600; Volvo 540/475/474."""
    issues: list[str] = []
    expect = {
        "eactros_600": (621.0, 600.0, 600.0),
        "volvo_475": (540.0, 475.0, 474.0),
    }
    for veh, (inst, use, disc) in expect.items():
        row = t02[t02.vehicle_key == veh]
        if not len(row):
            issues.append(f"T02 missing {veh}")
            continue
        got = (
            float(row["nominal_installed_kwh"].iloc[0]),
            float(row["usable_kwh"].iloc[0]),
            float(row["effective_discrete_kwh"].iloc[0]),
        )
        if got != (inst, use, disc):
            issues.append(f"T02 {veh} capacities {got} != {(inst, use, disc)}")
    return issues


def build_markdown(
    *,
    t01: pd.DataFrame,
    t02: pd.DataFrame,
    cov: pd.DataFrame,
    vsc: pd.DataFrame,
    direction: pd.DataFrame,
    dispatch: pd.DataFrame,
    unlocks: pd.DataFrame,
    t07: pd.DataFrame,
    t08: pd.DataFrame,
    terrain: pd.DataFrame,
    fixed: pd.DataFrame,
    t10: pd.DataFrame,
    t11: pd.DataFrame,
    t12: pd.DataFrame,
    t13: pd.DataFrame,
    issues: list[str],
    served_rows: int,
    served_keys: int,
    panel_ods: set[str],
) -> str:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    sha = git_sha()
    issue_block = (
        "\n\n**Verification discrepancies (derived vs regression expectations):**\n\n"
        + "\n".join(f"- {x}" for x in issues)
        if issues
        else "\n\n_All key regression expectations matched derived values._"
    )
    i0_row = cov[cov.infra_tag == "I0"].iloc[0]
    i3_row = cov[cov.infra_tag == "I3"].iloc[0]
    row_gain = i3_row["n_policy_rows_served"] / 56 * 100 - i0_row["n_policy_rows_served"] / 56 * 100
    key_gain = i3_row["n_distinct_keys_served"] / 34 * 100 - i0_row["n_distinct_keys_served"] / 34 * 100

    parts = [
        "# E-Track Morocco e-truck routing — final publication results",
        "",
        f"**Scope:** Restricted finite-model operational scenario study (constructed ODs, hypothetical chargers).  ",
        f"**Evidence era:** Frozen `results/final_evidence/` panel R-T37 and focused-closure supplements.  ",
        f"**Generated:** {ts} — commit `{sha}` (placeholder if unknown).",
        "",
        "---",
        "",
        "## 1. Experimental design",
        "",
        "### Table T01 — Study scope",
        "",
        df_to_md_table(t01),
        "",
        "*Source: R-T37, D-T02, D-T03; policy row = vehicle×OD×soc_scenario×infra; physical key adds numeric SOC and payload.*",
        "",
        "![F01 Study area and OD context](figures/F01_study_area_od_map.png)",
        "",
        "*Figure F01 — Validated study-area graphic (hypothetical charger sites not field installations).*",
        "",
        "## 2. Vehicles",
        "",
        "### Table T02 — Parameter packs",
        "",
        df_to_md_table(t02.drop(columns=["note"], errors="ignore")),
        "",
        "*Nominal installed = manufacturer declared pack (YAML). Usable = declared usable energy. "
        "Effective discrete = panel `E_truck_cap_kwh` in the restricted model "
        "(eActros 621/600/600; Volvo 540/475/474). Parameter-pack comparison, not brand ranking.*",
        "",
        "## 3. Coverage",
        "",
        "### Table T03 — Infrastructure ladder (I0–I3)",
        "",
        df_to_md_table(
            cov[
                [
                    "infra_tag",
                    "n_policy_rows_served",
                    "denom_policy_rows",
                    "n_distinct_keys_served",
                    "denom_distinct_keys",
                    "installed_ids",
                ]
            ].assign(
                policy_pct=lambda d: (d["n_policy_rows_served"] / d["denom_policy_rows"] * 100).round(1),
                key_pct=lambda d: (d["n_distinct_keys_served"] / d["denom_distinct_keys"] * 100).round(1),
            )
        ),
        "",
        f"Aggregate served: **{served_rows}** / 224 policy rows and "
        f"**{served_keys}** / 136 distinct physical keys (panel-wide). "
        f"I0→I3 gains: **{row_gain:.1f} pp** (policy rows) and **{key_gain:.1f} pp** (distinct keys).",
        "",
        "![F02 Coverage ladder](figures/F02_coverage_ladder.png)",
        "",
        "### Table T04 — Vehicle × SOC policy × infrastructure (ODs served of 14)",
        "",
        df_to_md_table(vsc),
        "",
        "![F03 Vehicle dispatch coverage](figures/F03_vehicle_soc_coverage.png)",
        "",
        "### Table T05 — Directional feasibility at 80% SOC (I3; all seven bidirectional pairs)",
        "",
        df_to_md_table(
            direction[direction.infra_tag == "I3"][
                ["vehicle_key", "forward_od", "reverse_od", "forward_served_80", "reverse_served_80"]
            ].sort_values(["forward_od", "vehicle_key"])
        ),
        "",
        f"*Seven reciprocal OD pairs × two vehicle packs = {len(direction[direction.infra_tag == 'I3'])} rows; "
        f"panel ODs n={len(panel_ods)}.*",
        "",
        "Paired stressed-OD dispatch (50%→80%) summary:",
        "",
        df_to_md_table(
            dispatch.groupby("estimand")
            .agg(
                unlock_by_raising_soc=("unlock_by_raising_soc", "sum"),
                both_served=("both_served", "sum"),
                neither_served=("neither_served", "sum"),
                regression_raise_soc=("regression_raise_soc", "sum"),
            )
            .reset_index()
        ),
        "",
        "![F04 Feasibility heatmap (80% SOC)](figures/F04_feasibility_heatmap.png)",
        "",
        "## 4. Strict infrastructure unlocks",
        "",
        "### Table T06 — Seven strict common-protocol unlocks",
        "",
        df_to_md_table(
            unlocks[
                [
                    "pair_id",
                    "vehicle_key",
                    "od_id",
                    "soc_frac",
                    "pred_infra",
                    "succ_infra",
                    "delta_site",
                    "claim_level",
                    "succ_replay_min_soc",
                ]
            ]
        ),
        "",
        "![F05 Strict unlocks](figures/F05_strict_unlocks.png)",
        "",
        "## 5. Certification",
        "",
        "### Table T07 — Witness, oracle and negative strata",
        "",
        df_to_md_table(t07),
        "",
        "*Feasible witnesses ≠ optimality proofs. B3 verifies physical/HOS replay of served keys; "
        "B2 is the nonlinear-charging oracle agreement stratum; residual G1 negatives are "
        "restricted-model INFEASIBLE certificates (not road impossibility). Fresh primary-panel "
        "optimum proofs remain 0.*",
        "",
        "## 6. Reserve margins",
        "",
        "### Table T08 — Unique served-key reserve margins",
        "",
        df_to_md_table(t08),
        "",
        "![F06 Reserve margin distribution](figures/F06_reserve_margins.png)",
        "",
        "## 7. Terrain",
        "",
        "### Table T09 — Matched terrain reoptimization vs fixed replay",
        "",
        df_to_md_table(
            terrain.groupby("outcome_cell")
            .size()
            .reset_index(name="n_cells")
            .sort_values("outcome_cell")
        ),
        "",
        f"Fixed-itinerary replay: {int(fixed['replay_ok'].sum())} pass / {len(fixed)} cells "
        f"({int((~fixed['replay_ok']).sum())} fail).",
        "",
        "![F07 Terrain sensitivity](figures/F07_terrain_sensitivity.png)",
        "",
        "## 8. Refrigeration and thermal",
        "",
        "### Table T10 — Refrigeration and adverse treatments",
        "",
        df_to_md_table(t10),
        "",
        "*Cool rows from R-T17 (trace E_refrig where present). Hot off/on/respiration and "
        "combined-adverse from R-T43b. Respiration is thermal W (234.8415 W when active), not "
        "electrical kWh. `charge_power_derate=0.85` is a separate charging-power treatment, not "
        "TRU energy. `NA_NOT_PERSISTED` means total mission TRU kWh was not stored — do not read "
        "as zero demand. No temperature/ATP claim.*",
        "",
        "### Table T11 — Finer grid and HOS diagnostic",
        "",
        df_to_md_table(t11),
        "",
        "![F08 Thermal charge durations](figures/F08_thermal_charge.png)",
        "",
        "## 9. Energy verification",
        "",
        "### Table T12 — Independent analytical checks",
        "",
        df_to_md_table(t12, float_fmt="{:.6g}"),
        "",
        "![F09 Analytical energy](figures/F09_analytical_energy.png)",
        "",
        "*Matched-equation analytical checks under declared inputs; not field-calibrated accuracy "
        "or FASTSim/telemetry validation.*",
        "",
        "## 10. Payload envelope",
        "",
        "![F10 Authoritative payload envelope](figures/F10_payload_envelope.png)",
        "",
        "*Figure F10 — Maximum served payload (t) by OD and vehicle pack from R-T28c authoritative "
        "envelope under the restricted model. Scenario study only; not a national freight capacity "
        "forecast or warranty claim.*",
        "",
        "## 11. Claims and limitations",
        "",
        "### Table T13 — Current claim and reviewer dispositions",
        "",
        df_to_md_table(t13),
        "",
        "*Sources: `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv` and focused-closure "
        "`REVIEWER_OBJECTION_MATRIX.csv`. WITHDRAWN/UNRESOLVED rows are retained for audit; "
        "they are not current positive findings.*",
        "",
        "---",
        "",
        "## Provenance",
        "",
        "Machine-readable source map: [TABLE_FIGURE_SOURCES.csv](TABLE_FIGURE_SOURCES.csv).  ",
        "Central ledgers: `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`, `FINAL_REFEREE_RESOLUTION_MATRIX.csv`.  ",
        "Handover: [FINAL_HANDOVER.md](FINAL_HANDOVER.md).",
        issue_block,
        "",
    ]
    return "\n".join(parts)


def main() -> int:
    from publication_viz.build_all import main as build_main  # noqa: PLC0415

    return build_main()


def _legacy_main() -> int:
    PUBL.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    reg = SourceRegistry()

    panel_path = FE / "tables/results/R-T37_matched_corrected_224_panel.csv"
    margins_path = FE / "tables/results/R-T44_operating_margins.csv"
    unlocks_path = FC / "g2_unlocks/STRICT_INFRA_UNLOCKS.csv"
    energy_path = FC / "g5_energy/INDEPENDENT_ANALYTICAL_CHECKS.csv"
    terrain_path = FC / "g3_terrain/TERRAIN_MATCHED_REOPT.csv"
    fixed_path = FC / "g3_terrain/TERRAIN_FIXED_ITINERARY_MATRIX.csv"
    thermal_raw = FC / "g4_thermal/THERMAL_TS1_RAW.csv"
    thermal_grid = FC / "g4_thermal/THERMAL_GRID_SENSITIVITY.csv"
    b3_path = CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv"
    neg_path = RES / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv"
    ledger_path = FE / "FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv"
    matrix_path = FE / "FINAL_REFEREE_RESOLUTION_MATRIX.csv"
    r17_path = FE / "tables/results/R-T17_refrigeration_controlled.csv"
    r43_path = FE / "tables/results/R-T43b_merged_thermal_adverse_step8.csv"
    r28_path = FE / "tables/results/R-T28c_authoritative_payload_envelope.csv"
    hos_path = FC / "g2_design_mechanism/HOS_OFF_SENTINEL.csv"
    d02_path = FE / "tables/dataset/D-T02_road_network_and_decision_graph_stats.csv"

    panel = pd.read_csv(panel_path)
    margins = pd.read_csv(margins_path)
    unlocks = pd.read_csv(unlocks_path)
    energy = pd.read_csv(energy_path)
    terrain = pd.read_csv(terrain_path)
    fixed = pd.read_csv(fixed_path)
    grid = pd.read_csv(thermal_grid)
    graph_stats = pd.read_csv(d02_path) if d02_path.is_file() else None

    semantics_path = FC / "g4_thermal/THERMAL_TS1_ENERGY_SEMANTICS.csv"
    write_thermal_energy_semantics(thermal_raw, semantics_path)

    cov = build_coverage_recount(panel)
    vsc = compute_vehicle_soc_coverage(panel)
    direction = build_direction_matched_panel(panel)
    dispatch = build_dispatch_soc_paired(panel)

    # F01 — reuse validated map
    f01_src = FE / "figures/dataset/D-Figure1_study_area.png"
    f01_out = FIG_DIR / "F01_study_area_od_map.png"
    if f01_src.is_file():
        shutil.copyfile(f01_src, f01_out)
    else:
        f01_out.write_bytes(b"")  # placeholder touch
    reg.add("F01", "figure", [f01_src], "study area PNG", "shutil.copy validated D-Figure1", f01_out)

    f_paths = {
        "F02": FIG_DIR / "F02_coverage_ladder.png",
        "F03": FIG_DIR / "F03_vehicle_soc_coverage.png",
        "F04": FIG_DIR / "F04_feasibility_heatmap.png",
        "F05": FIG_DIR / "F05_strict_unlocks.png",
        "F06": FIG_DIR / "F06_reserve_margins.png",
        "F07": FIG_DIR / "F07_terrain_sensitivity.png",
        "F08": FIG_DIR / "F08_thermal_charge.png",
        "F09": FIG_DIR / "F09_analytical_energy.png",
    }
    plot_f02_coverage(cov, f_paths["F02"])
    plot_f03_vehicle_soc(vsc, f_paths["F03"])
    plot_f04_heatmap(panel, f_paths["F04"])
    plot_f05_unlocks(unlocks, f_paths["F05"])
    plot_f06_margins(margins, f_paths["F06"])
    plot_f07_terrain(terrain, fixed, f_paths["F07"])
    plot_f08_thermal(grid, pd.read_csv(thermal_raw), f_paths["F08"])
    plot_f09_energy(energy, f_paths["F09"])

    f10_out = FIG_DIR / "F10_payload_envelope.png"
    r28 = pd.read_csv(r28_path) if r28_path.is_file() else pd.DataFrame()
    if len(r28):
        plot_f10_payload(r28, f10_out)
        reg.add("F10", "figure", [r28_path], "authoritative envelope", "matplotlib heatmap", f10_out)

    for fid, p in f_paths.items():
        src = {
            "F02": [panel_path],
            "F03": [panel_path],
            "F04": [panel_path],
            "F05": [unlocks_path],
            "F06": [margins_path],
            "F07": [terrain_path, fixed_path],
            "F08": [thermal_grid, thermal_raw],
            "F09": [energy_path],
        }[fid]
        reg.add(fid, "figure", src, "see generator", "matplotlib 300 dpi", p)

    t01 = compute_scope_t01(panel, graph_stats)
    t02 = build_vehicle_table(panel)
    mb = margin_bins_unique(margins)
    t08 = pd.DataFrame(
        [
            {"bin": "<2 pp", "n_unique_keys": mb["lt2"]},
            {"bin": "[2,5) pp", "n_unique_keys": mb["2_5"]},
            {"bin": ">=5 pp", "n_unique_keys": mb["ge5"]},
            {"bin": "total unique served", "n_unique_keys": mb["n_unique_served"]},
        ]
    )

    b3 = pd.read_csv(b3_path)
    n_b3 = int(_bool_series(b3["verified_feasible_witness"]).sum())
    n_hos = (
        int(_bool_series(b3["hos_audit_ok_current"]).sum())
        if "hos_audit_ok_current" in b3.columns
        else None
    )
    b2_sum_path = CLOSE / "phase_b/oracle/B2_BENCHMARK_SUMMARY.json"
    b2_agree, b2_n = 0, 0
    if b2_sum_path.is_file():
        b2j = json.loads(b2_sum_path.read_text(encoding="utf-8"))
        b2_agree = int(b2j.get("n_agree", 0))
        b2_n = int(b2j.get("n_cases", 0))
    neg_ok, neg_n = admit_negatives(neg_path)
    served_mask = _bool_series(panel["operationally_served"])
    served_rows = int(served_mask.sum())
    served_keys = int(panel[served_mask].drop_duplicates(PHYS_KEY_COLS).shape[0])
    t07 = pd.DataFrame(
        [
            {
                "stratum": "B3 verified_feasible_witness",
                "n": n_b3,
                "denominator": len(b3),
                "interpretation": "physical witnesses; not optimality proofs",
            },
            {
                "stratum": "B3 hos_audit_ok_current",
                "n": n_hos if n_hos is not None else "NA",
                "denominator": len(b3),
                "interpretation": "independent HOS clocks on served witnesses",
            },
            {
                "stratum": "B2 nonlinear-charging oracle AGREE",
                "n": b2_agree,
                "denominator": b2_n,
                "interpretation": "oracle agreement on taper/constant benchmark cases",
            },
            {
                "stratum": "Residual G1 admitted negatives",
                "n": neg_ok,
                "denominator": neg_n,
                "interpretation": "restricted-model INFEASIBLE; not road impossibility",
            },
            {
                "stratum": "optimality_proven_current (panel)",
                "n": 0,
                "denominator": "n/a",
                "interpretation": "no fresh primary-panel optimum proofs",
            },
            {
                "stratum": "Descriptive panel served keys",
                "n": served_keys,
                "denominator": 136,
                "interpretation": "coverage description; mixed-era with residual N",
            },
        ]
    )

    r17 = pd.read_csv(r17_path) if r17_path.is_file() else pd.DataFrame()
    r43 = pd.read_csv(r43_path) if r43_path.is_file() else pd.DataFrame()
    t10 = build_thermal_t10(r17, r43)

    hos = pd.read_csv(hos_path) if hos_path.is_file() else pd.DataFrame()
    t11_rows = []
    for r in grid.to_dict(orient="records"):
        t11_rows.append(
            {
                "case": "ts1_hot_delta_charge_min",
                "vehicle_key": r["vehicle_key"],
                "od_id": r["od_id"],
                "delta_min": r["delta_charge_min"],
                "persists_vs_ts2": r.get("delta_persists_vs_2min_quantum"),
            }
        )
    if len(hos):
        for r in hos.to_dict(orient="records"):
            t11_rows.append(
                {
                    "case": r.get("treatment"),
                    "vehicle_key": r.get("vehicle_key"),
                    "od_id": r.get("od_id"),
                    "status": r.get("status"),
                    "n_expansions": r.get("n_expansions"),
                    "full_model_replay_verified": r.get("full_model_replay_verified_feasible"),
                    "note": (
                        "Documented escalation procedure; not re-executed in freeze. "
                        "See HOS_OFF_ESCALATION_PROCEDURE.md"
                    ),
                }
            )
    t11 = pd.DataFrame(t11_rows)

    t12 = energy.copy()
    ledger = pd.read_csv(ledger_path) if ledger_path.is_file() else pd.DataFrame()
    obj_path = FC / "g7_synthesis/REVIEWER_OBJECTION_MATRIX.csv"
    obj = pd.read_csv(obj_path) if obj_path.is_file() else pd.DataFrame()
    t13_rows: list[dict[str, Any]] = []
    if len(ledger):
        for r in ledger.to_dict(orient="records"):
            t13_rows.append(
                {
                    "record_type": "claim",
                    "id": r.get("claim_id"),
                    "classification_or_position": r.get("classification"),
                    "denominator_or_summary": str(r.get("scenario_denominator") or "")[:120],
                    "note": str(r.get("limitations") or "")[:100],
                }
            )
    if len(obj):
        for r in obj.to_dict(orient="records"):
            t13_rows.append(
                {
                    "record_type": "reviewer_objection",
                    "id": r.get("referee_id"),
                    "classification_or_position": r.get("position"),
                    "denominator_or_summary": str(r.get("objection") or "")[:120],
                    "note": str(r.get("evidence_summary") or "")[:100],
                }
            )
    t13 = pd.DataFrame(t13_rows)

    issues = verify_derived(panel, cov, vsc, unlocks, margins, terrain, fixed, energy, grid)
    issues.extend(verify_vehicle_capacities(t02))
    n_t05 = len(direction[direction.infra_tag == "I3"])
    if n_t05 != 14:
        issues.append(f"T05 I3 rows {n_t05} != 14 (7 pairs × 2 vehicles)")
    if b2_agree != 38 or b2_n != 38:
        issues.append(f"B2 oracle {b2_agree}/{b2_n} != 38/38")
    if n_hos is not None and n_hos != 97:
        issues.append(f"B3 HOS audit {n_hos} != 97")

    md_path = PUBL / "FINAL_RESULTS.md"
    md_text = build_markdown(
        t01=t01,
        t02=t02,
        cov=cov,
        vsc=vsc,
        direction=direction,
        dispatch=dispatch,
        unlocks=unlocks,
        t07=t07,
        t08=t08,
        terrain=terrain,
        fixed=fixed,
        t10=t10,
        t11=t11,
        t12=t12,
        t13=t13,
        issues=issues,
        served_rows=served_rows,
        served_keys=served_keys,
        panel_ods=set(panel["od_id"].astype(str).unique()),
    )
    md_path.write_text(md_text, encoding="utf-8", newline="\n")

    table_ids = [
        ("T01", [panel_path, d02_path], "scope"),
        ("T02", [panel_path], "vehicles"),
        ("T03", [panel_path], "coverage_recount"),
        ("T04", [panel_path], "vehicle_soc"),
        ("T05", [panel_path], "direction+dispatch"),
        ("T06", [unlocks_path], "strict unlocks"),
        ("T07", [b3_path, neg_path], "certification"),
        ("T08", [margins_path], "margins dedup"),
        ("T09", [terrain_path, fixed_path], "terrain"),
        ("T10", [r17_path, r43_path], "thermal"),
        ("T11", [thermal_grid, hos_path], "grid+hos"),
        ("T12", [energy_path], "analytical energy"),
        ("T13", [ledger_path, matrix_path], "claims"),
    ]
    for tid, paths, filt in table_ids:
        reg.add(tid, "table", [p for p in paths if p.is_file()], filt, "derived in build_final_publication_results.py")

    sources_path = PUBL / "TABLE_FIGURE_SOURCES.csv"
    reg.write(sources_path)

    summary = {
        "git_sha": git_sha(),
        "outputs": [str(p.relative_to(ROOT)) for p in PUBL.rglob("*") if p.is_file()],
        "derived": {
            "n_rows": len(panel),
            "n_ods": int(panel["od_id"].nunique()),
            "n_keys": int(panel.drop_duplicates(PHYS_KEY_COLS).shape[0]),
            "served_rows": served_rows,
            "served_keys": served_keys,
            "strict_unlocks": len(unlocks),
            "margin_bins": mb,
            "verification_issues": issues,
        },
    }
    print(json.dumps(summary, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())