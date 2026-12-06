#!/usr/bin/env python3
"""Step 9 — operating margins + final figure/table package (analytical; no new solves).

Phases:
  margins   — S9-01 operating-margin table + near-boundary bins from R-T37 + traces
  figures   — regenerate principal R1/R2/R5; register D1–D5/R3–R8 reuse set
  catalog   — update R-T00 + content checks + inspection log skeleton
  inspect   — automated content checks + load PNGs for visual QA notes
  all       — margins → figures → catalog → inspect
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.optimization.numerical_semantics import reserve_margins  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step9"
TAB = ROOT / "results/final_evidence/tables/results"
FIG_D = ROOT / "results/final_evidence/figures/dataset"
FIG_R = ROOT / "results/final_evidence/figures/results"
FIG_SRC = FIG_R / "source_data"
PANEL = TAB / "R-T37_matched_corrected_224_panel.csv"
COV = TAB / "R-T37b_corrected_224_coverage.csv"
PK = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]


def _sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_actions(trace_path: str | Path) -> list[dict[str, Any]]:
    p = Path(trace_path)
    if not p.is_absolute():
        p = ROOT / p
    if not p.exists():
        return []
    raw = json.loads(p.read_text(encoding="utf-8"))
    acts = raw.get("solver_action_trace_json") or raw.get("action_trace_json") or []
    if isinstance(acts, str):
        try:
            acts = json.loads(acts)
        except Exception:  # noqa: BLE001
            return []
    return acts if isinstance(acts, list) else []


def _continuous_drive_max_min(actions: list[dict[str, Any]], time_step_min: float = 2.0) -> float | None:
    """Max continuous DRIVE minutes between qualifying breaks (WAIT/CHARGE with rest semantics)."""
    if not actions:
        return None
    best = 0.0
    cur = 0.0
    for a in actions:
        t = str(a.get("type") or a.get("action_type") or "")
        if t == "DRIVE":
            if "dt_steps" in a and a["dt_steps"] is not None:
                cur += float(a["dt_steps"]) * float(time_step_min)
            elif "dt_s" in a and a["dt_s"] is not None:
                cur += float(a["dt_s"]) / 60.0
            elif "duration_min" in a and a["duration_min"] is not None:
                cur += float(a["duration_min"])
            else:
                # unknown duration — do not invent zeros for missing; skip contribution
                continue
            best = max(best, cur)
        elif t in {"WAIT", "CHARGE", "BREAK"}:
            cur = 0.0
        else:
            continue
    return best if best > 0 else None


def _charge_kwh_from_trace(actions: list[dict[str, Any]]) -> float | None:
    vals = []
    for a in actions:
        if str(a.get("type") or a.get("action_type") or "") != "CHARGE":
            continue
        for k in ("charge_kwh", "energy_kwh", "delta_kwh", "battery_kwh"):
            if a.get(k) is not None and not (isinstance(a.get(k), float) and math.isnan(a.get(k))):
                vals.append(float(a[k]))
                break
    return float(sum(vals)) if vals else None


def _dedupe_physical(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["_served"] = d["operationally_served"].fillna(False).astype(bool)
    d = d.sort_values(["_served", "mission_id"], ascending=[False, True])
    return d.drop_duplicates(subset=PK, keep="first").drop(columns=["_served"])


def phase_margins() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG_SRC.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(PANEL)
    rows = []
    for r in panel.itertuples():
        served = bool(r.operationally_served) if pd.notna(r.operationally_served) else False
        rec: dict[str, Any] = {
            "mission_id": r.mission_id,
            "vehicle_key": r.vehicle_key,
            "od_id": r.od_id,
            "soc_frac": float(r.soc_frac),
            "payload_kg": float(r.payload_kg),
            "infra_tag": r.infra_tag,
            "infra_config_id": r.infra_config_id,
            "soc_scenario": r.soc_scenario,
            "operationally_served": served,
            "status": r.status,
            "certification_status": r.certification_status,
            "trace_path": r.trace_path,
            "protocol": "corrected_2min_stored_terrain_cool_pilot",
            "denominator_note": "scenario_rows_and_unique_physical_keys_reported_separately",
        }
        if not served:
            # No zero placeholders for missing solutions
            rec.update(
                {
                    "min_soc": None,
                    "arrival_soc": None,
                    "reserve_margin_fraction": None,
                    "reserve_margin_pp": None,
                    "reserve_margin_kwh": None,
                    "near_boundary_bin": None,
                    "margin_missing_reason": "not_served",
                }
            )
            rows.append(rec)
            continue

        min_soc = float(r.min_soc) if pd.notna(r.min_soc) else None
        arrival = float(r.arrival_soc) if pd.notna(r.arrival_soc) else None
        usable = float(r.usable_kwh) if pd.notna(r.usable_kwh) else None
        soc_min = float(r.soc_min) if pd.notna(r.soc_min) else 0.1
        drive = float(r.drive_min_phys) if pd.notna(r.drive_min_phys) else None
        charge = float(r.charge_min_phys) if pd.notna(r.charge_min_phys) else None
        wait = float(r.wait_min_phys) if pd.notna(r.wait_min_phys) else None
        daily = float(r.daily_driving_min) if pd.notna(r.daily_driving_min) else None
        total = None
        if drive is not None:
            total = drive + (charge or 0.0) + (wait or 0.0)
        # Discrete floor margin: (min_soc * usable) - E_truck_min, in kWh and as SOC
        e_min = float(r.E_truck_min_kwh) if pd.notna(r.E_truck_min_kwh) else None
        e_init = float(r.E_truck_init_kwh) if pd.notna(r.E_truck_init_kwh) else None
        discrete_floor_margin_kwh = None
        discrete_floor_margin_soc = None
        if min_soc is not None and usable is not None and e_min is not None:
            discrete_floor_margin_kwh = min_soc * usable - e_min
            discrete_floor_margin_soc = min_soc - (e_min / usable if usable else float("nan"))

        margins = (
            reserve_margins(min_soc=min_soc, reserve_frac=soc_min, usable_kwh=usable)
            if min_soc is not None and usable is not None
            else None
        )
        pp = margins["reserve_margin_pp"] if margins else None
        if pp is None:
            bin_label = None
        elif pp < 2.0:
            bin_label = "<2pp"
        elif pp < 5.0:
            bin_label = "2-<5pp"
        else:
            bin_label = ">=5pp"

        # HOS / deadline slacks — explicitly labeled
        ts = float(r.time_step_min) if pd.notna(getattr(r, "time_step_min", float("nan"))) else 2.0
        hos_daily_cap_min = (
            float(r.hos_max_daily_steps) * ts
            if pd.notna(getattr(r, "hos_max_daily_steps", float("nan")))
            else None
        )
        daily_slack = (
            hos_daily_cap_min - daily
            if hos_daily_cap_min is not None and daily is not None
            else None
        )
        deadline_wall_min = (
            float(r.deadline_wall_h) * 60.0
            if pd.notna(getattr(r, "deadline_wall_h", float("nan")))
            else None
        )
        deadline_slack = (
            deadline_wall_min - total
            if deadline_wall_min is not None and total is not None
            else None
        )

        actions = _load_actions(str(r.trace_path)) if pd.notna(r.trace_path) else []
        cont_max = _continuous_drive_max_min(actions, time_step_min=ts)
        charge_kwh = _charge_kwh_from_trace(actions)

        rec.update(
            {
                "min_soc": min_soc,
                "arrival_soc": arrival,
                "soc_min_reserve_frac": soc_min,
                "usable_kwh": usable,
                "E_truck_init_kwh": e_init,
                "E_truck_min_kwh": e_min,
                "reserve_margin_fraction": margins["reserve_margin_fraction"] if margins else None,
                "reserve_margin_pp": pp,
                "reserve_margin_kwh": margins["reserve_margin_kwh"] if margins else None,
                "discrete_floor_margin_kwh": discrete_floor_margin_kwh,
                "discrete_floor_margin_soc": discrete_floor_margin_soc,
                "near_boundary_bin": bin_label,
                "drive_min": drive,
                "charge_min": charge,
                "wait_min": wait,
                "total_time_min_phys": total,
                "daily_driving_min": daily,
                "continuous_drive_max_min_trace": cont_max,
                "daily_driving_slack_min": daily_slack,
                "daily_driving_slack_label": "physical_HOS_assumption_not_legal_duty",
                "deadline_slack_min": deadline_slack,
                "deadline_slack_label": "elapsed_deadline_slack_not_legal_duty",
                "deadline_wall_h": float(r.deadline_wall_h) if pd.notna(r.deadline_wall_h) else None,
                "charge_kwh_trace": charge_kwh,
                "objective": float(r.objective) if pd.notna(r.objective) else None,
                "margin_missing_reason": None,
            }
        )
        rows.append(rec)

    marg = pd.DataFrame(rows)
    marg_path = OUT / "STEP9_OPERATING_MARGINS.csv"
    marg.to_csv(marg_path, index=False, lineterminator="\n")
    # Promote canonical table
    canon = TAB / "R-T44_operating_margins.csv"
    marg.to_csv(canon, index=False, lineterminator="\n")

    served = marg[marg["operationally_served"] == True]  # noqa: E712
    # Unique physical-key aggregate (dedupe)
    uniq = served.drop_duplicates(subset=PK, keep="first")
    bins_scenario = served["near_boundary_bin"].value_counts(dropna=False).to_dict()
    bins_unique = uniq["near_boundary_bin"].value_counts(dropna=False).to_dict()

    summary = {
        "n_panel_rows": int(len(marg)),
        "n_served_scenario_rows": int(len(served)),
        "n_served_unique_physical_keys": int(len(uniq)),
        "near_boundary_bins_scenario_denominator": int(len(served)),
        "near_boundary_bins_scenario": bins_scenario,
        "near_boundary_bins_unique_denominator": int(len(uniq)),
        "near_boundary_bins_unique": bins_unique,
        "reference_note": "Baseline historical references 10 and 21 of 97 are not fixed final targets",
        "artifacts": {
            "margins_csv": str(marg_path.relative_to(ROOT)).replace("\\", "/"),
            "canonical": str(canon.relative_to(ROOT)).replace("\\", "/"),
        },
    }
    (OUT / "STEP9_MARGINS_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def _save_fig(fig: plt.Figure, stem: str) -> dict[str, str]:
    FIG_R.mkdir(parents=True, exist_ok=True)
    pdf = FIG_R / f"{stem}.pdf"
    png = FIG_R / f"{stem}.png"
    fig.savefig(pdf, bbox_inches="tight")
    fig.savefig(png, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return {
        "pdf": str(pdf.relative_to(ROOT)).replace("\\", "/"),
        "png": str(png.relative_to(ROOT)).replace("\\", "/"),
        "sha256_png": _sha256(png) or "",
    }


def phase_figures() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    FIG_SRC.mkdir(parents=True, exist_ok=True)
    registry: dict[str, Any] = {"groups": {}, "protocol": "corrected_2min_R-T37_primary"}

    # --- R1: infrastructure ladder from R-T37b ---
    cov = pd.read_csv(COV)
    cov.to_csv(FIG_SRC / "R-Fig1_step9_coverage_from_R-T37b.csv", index=False, lineterminator="\n")
    scenarios = [s for s in ["stressed_mixed", "common_soc_80"] if s in set(cov.soc_scenario)]
    vehicles = [v for v in ["eactros_600", "volvo_475"] if v in set(cov.vehicle_key)]
    infra_order = ["I0", "I1", "I2", "I3"]
    colors = {"eactros_600": "#0072B2", "volvo_475": "#E69F00"}
    fig, axes = plt.subplots(1, len(scenarios), figsize=(6.4 * len(scenarios), 4.2), sharey=True)
    if len(scenarios) == 1:
        axes = [axes]
    x = np.arange(len(infra_order))
    width = 0.35
    for ax, soc in zip(axes, scenarios):
        sub = cov[cov.soc_scenario == soc]
        for i, veh in enumerate(vehicles):
            vals = []
            dens = []
            for infra in infra_order:
                row = sub[(sub.vehicle_key == veh) & (sub.infra_tag == infra)]
                if len(row):
                    vals.append(int(row.iloc[0]["n_served"]))
                    dens.append(int(row.iloc[0]["n_missions"]))
                else:
                    vals.append(0)
                    dens.append(14)
            offset = (i - 0.5 * (len(vehicles) - 1)) * width
            bars = ax.bar(
                x + offset,
                vals,
                width=width,
                color=colors.get(veh, "#999"),
                edgecolor="black",
                linewidth=0.4,
                label=veh,
            )
            for b, v, d in zip(bars, vals, dens):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.15, f"{v}/{d}", ha="center", fontsize=8)
        ax.set_xticks(x)
        ax.set_xticklabels(infra_order)
        ax.set_ylim(0, 15)
        ax.set_ylabel("Operationally served ODs")
        ax.set_title(f"{soc}\n(denominator = 14 headline ODs; stored terrain; cool pilot; ts=2)")
        ax.legend(frameon=False, fontsize=8)
        ax.axhline(14, color="#bbbbbb", lw=0.8, ls="--")
    fig.suptitle("R1 — Corrected infrastructure ladder (R-T37b)", fontsize=12)
    fig.tight_layout()
    registry["groups"]["R1"] = {
        "title": "Corrected infrastructure ladder",
        "source": "R-T37b_corrected_224_coverage.csv",
        "denominator": "14 headline ODs per vehicle×SOC×infra",
        **_save_fig(fig, "R-Figure1_infrastructure_coverage_step9"),
    }

    # --- R2: Volvo matched ops + unlock/loss ---
    volvo = TAB / "R-T02b_volvo_settat_vs_benguerir_matched_step8.csv"
    paired = TAB / "R-T02b_volvo_settat_vs_benguerir_paired_deltas_step8.csv"
    if volvo.exists():
        vdf = pd.read_csv(volvo)
        vdf.to_csv(FIG_SRC / "R-Fig2_volvo_matched_step8.csv", index=False, lineterminator="\n")
        summary = (
            vdf.groupby(["soc_scenario", "infra_config_id"], as_index=False)
            .agg(ops=("operationally_served", "sum"), n=("od_id", "count"))
        )
        fig, ax = plt.subplots(figsize=(7.2, 4.2))
        scenarios = list(summary.soc_scenario.unique())
        cfgs = ["V_benguerir_larache", "V_settat_larache"]
        labels = ["Benguerir CA + Larache RT", "Settat CA + Larache RT"]
        x = np.arange(len(scenarios))
        width = 0.35
        for i, (cfg, lab) in enumerate(zip(cfgs, labels)):
            vals = []
            for soc in scenarios:
                row = summary[(summary.soc_scenario == soc) & (summary.infra_config_id == cfg)]
                vals.append(int(row.iloc[0]["ops"]) if len(row) else 0)
            bars = ax.bar(x + (i - 0.5) * width, vals, width=width, label=lab, edgecolor="black", linewidth=0.4)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 0.1, f"{v}/14", ha="center", fontsize=8)
        ax.set_xticks(x)
        ax.set_xticklabels(scenarios)
        ax.set_ylim(0, 15)
        ax.set_ylabel("Operationally served ODs")
        ax.set_title("R2 — Corrected Volvo Settat vs Benguerir (ts=2; paired deltas separate)")
        ax.legend(frameon=False, fontsize=8)
        note = ""
        if paired.exists():
            pdf = pd.read_csv(paired)
            note = (
                f"jointly served={int(pdf['jointly_served'].sum())}; "
                f"unlocked_by_settat={int(pdf['unlocked_by_settat'].sum())}; "
                f"lost_by_settat={int(pdf['lost_by_settat'].sum())}"
            )
            ax.text(0.01, -0.18, note, transform=ax.transAxes, fontsize=8)
        fig.tight_layout()
        registry["groups"]["R2"] = {
            "title": "OD transition / Volvo directional alternative",
            "source": "R-T02b_*_step8.csv",
            "denominator": "14 ODs × 2 SOC scenarios",
            "note": note,
            "eactros_settat_separate": True,
            **_save_fig(fig, "R-Figure2_volvo_settat_benguerir_matched_step9"),
        }

    # --- R5: operating margins ---
    marg_path = OUT / "STEP9_OPERATING_MARGINS.csv"
    if not marg_path.exists():
        phase_margins()
    marg = pd.read_csv(marg_path)
    uniq = marg[marg.operationally_served == True].drop_duplicates(subset=PK)  # noqa: E712
    uniq.to_csv(FIG_SRC / "R-Fig5_operating_margins_unique.csv", index=False, lineterminator="\n")
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.8))
    # hist min_soc
    axes[0].hist(uniq["min_soc"].dropna(), bins=20, color="#0072B2", edgecolor="black", linewidth=0.3)
    axes[0].axvline(0.10, color="#D55E00", ls="--", label="reserve 10%")
    axes[0].set_xlabel("min SOC (fraction)")
    axes[0].set_ylabel("unique served keys")
    axes[0].set_title("Min SOC distribution")
    axes[0].legend(frameon=False, fontsize=8)
    # hist reserve pp
    axes[1].hist(uniq["reserve_margin_pp"].dropna(), bins=20, color="#009E73", edgecolor="black", linewidth=0.3)
    axes[1].axvline(2.0, color="#D55E00", ls="--", lw=0.8)
    axes[1].axvline(5.0, color="#E69F00", ls="--", lw=0.8)
    axes[1].set_xlabel("reserve margin (percentage points)")
    axes[1].set_title("Reserve margin (pp)")
    # bins bar
    order = ["<2pp", "2-<5pp", ">=5pp"]
    counts = [int((uniq["near_boundary_bin"] == b).sum()) for b in order]
    bars = axes[2].bar(order, counts, color=["#D55E00", "#E69F00", "#009E73"], edgecolor="black", linewidth=0.4)
    for b, c in zip(bars, counts):
        axes[2].text(b.get_x() + b.get_width() / 2, c + 0.3, str(c), ha="center", fontsize=9)
    axes[2].set_ylabel("unique served keys")
    axes[2].set_title(f"Near-boundary bins (n={len(uniq)})")
    fig.suptitle("R5 — Operating margins (unique physical keys; no probability language)", fontsize=11)
    fig.tight_layout()
    registry["groups"]["R5"] = {
        "title": "Operating margins",
        "source": "R-T44_operating_margins.csv",
        "denominator_unique_served": int(len(uniq)),
        "bins": {b: c for b, c in zip(order, counts)},
        **_save_fig(fig, "R-Figure5_operating_margins_step9"),
    }

    # --- Register reusable D1–D5 and other R groups ---
    reuse = {
        "D1": ("D-Figure1_study_area", FIG_D, "Study geography"),
        "D2": ("D-Figure2_graph_reduction", FIG_D, "Dataset construction"),
        "D3": ("D-Figure4_directional_candidates", FIG_D, "Directional accessibility"),
        "D4": ("D-Figure5_elevation_profiles", FIG_D, "Terrain/weather dataset"),
        "D5": ("D-Figure6_dataset_descriptive_stats", FIG_D, "Dataset quality/context"),
        "R3": ("R-Figure5_casa_marrakech_operational_profile", FIG_R, "Synchronized itineraries"),
        "R4": ("R-Figure14_payload_envelope_heatmap", FIG_R, "Payload/SOC envelopes"),
        "R6": ("R-Figure9b_casa_marrakech_terrain_triptych", FIG_R, "Terrain mechanisms"),
        "R7": ("R-Figure10b_corrected_hos_segment_screen", FIG_R, "Numerical verification"),
        "R8": ("R-Figure12_charging_constant_vs_taper", FIG_R, "Physical sensitivities"),
    }
    for gid, (stem, folder, title) in reuse.items():
        pdf = folder / f"{stem}.pdf"
        png = folder / f"{stem}.png"
        registry["groups"][gid] = {
            "title": title,
            "status": "reused_existing" if pdf.exists() or png.exists() else "MISSING",
            "pdf": str(pdf.relative_to(ROOT)).replace("\\", "/") if pdf.exists() else None,
            "png": str(png.relative_to(ROOT)).replace("\\", "/") if png.exists() else None,
            "sha256_png": _sha256(png),
            "note": "Reused if still consistent with pinned R-T37 / Step7–8 sources; marked for inspection",
        }

    (OUT / "STEP9_FIGURE_REGISTRY.json").write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "sha256_png"} for k, v in registry["groups"].items()}, indent=2), flush=True)
    return registry


def phase_catalog() -> dict[str, Any]:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [
        ("D1", "dataset", "figures/dataset/D-Figure1_study_area.png", "plot_d_figure1*", "study geography", "D1"),
        ("D2", "dataset", "figures/dataset/D-Figure2_graph_reduction.png", "plot_d_*", "graph stages", "D2"),
        ("D3", "dataset", "figures/dataset/D-Figure4_directional_candidates.png", "plot_d_*", "access", "D3"),
        ("D4", "dataset", "figures/dataset/D-Figure5_elevation_profiles.png", "plot_d_figure5*", "terrain/weather", "D4"),
        ("D5", "dataset", "figures/dataset/D-Figure6_dataset_descriptive_stats.png", "plot_d_figure6*", "quality", "D5"),
        ("R1", "results", "figures/results/R-Figure1_infrastructure_coverage_step9.png", "stepwise_step9*", "R-T37b", "R1"),
        ("R2", "results", "figures/results/R-Figure2_volvo_settat_benguerir_matched_step9.png", "stepwise_step9*", "R-T02b step8", "R2"),
        ("R3", "results", "figures/results/R-Figure5_casa_marrakech_operational_profile.png", "redraw_r_figure5_from_cache.py", "itineraries", "R3"),
        ("R4", "results", "figures/results/R-Figure14_payload_envelope_heatmap.png", "plot_closure*", "payload/SOC", "R4"),
        ("R5", "results", "figures/results/R-Figure5_operating_margins_step9.png", "stepwise_step9*", "R-T44", "R5"),
        ("R6", "results", "figures/results/R-Figure9b_casa_marrakech_terrain_triptych.png", "terrain", "Step5/6", "R6"),
        ("R7", "results", "figures/results/R-Figure10b_corrected_hos_segment_screen.png", "hos", "R-T14b", "R7"),
        ("R8", "results", "figures/results/R-Figure12_charging_constant_vs_taper.png", "charging", "R-T23", "R8"),
        ("R-T37", "table", "tables/results/R-T37_matched_corrected_224_panel.csv", "panel", "pinned primary", "primary"),
        ("R-T44", "table", "tables/results/R-T44_operating_margins.csv", "stepwise_step9*", "operating margins", "margins"),
        ("R-T02b", "table", "tables/results/R-T02b_volvo_settat_vs_benguerir_matched_step8.csv", "step8", "Volvo matched", "infra"),
        ("R-T43b", "table", "tables/results/R-T43b_merged_thermal_adverse_step8.csv", "step8", "thermal merge", "thermal"),
        ("R-T27e-s8", "table", "tables/results/R-T27e_direction_blind_unlocked_missions_step8.csv", "step8", "direction-blind", "unlocks"),
        ("R-T30b", "table", "tables/results/R-T30b_parameter_provenance_step7.csv", "step7", "provenance", "params"),
    ]
    cat = []
    for id_, role, path, script, note, group in rows:
        p = ROOT / "results/final_evidence" / path
        cat.append(
            {
                "id": id_,
                "role": role,
                "group": group,
                "path": path,
                "script": script,
                "source_csv_or_note": note,
                "file_exists": p.exists(),
                "sha256": _sha256(p),
                "bytes": p.stat().st_size if p.exists() else None,
                "status": "present" if p.exists() else "MISSING",
            }
        )
    cdf = pd.DataFrame(cat)
    cdf.to_csv(OUT / "STEP9_FIGURE_TABLE_CATALOG.csv", index=False, lineterminator="\n")
    cdf.to_csv(TAB / "R-T00_figure_table_catalog_step9.csv", index=False, lineterminator="\n")

    # Content checks (not existence-only)
    checks = []
    marg = pd.read_csv(TAB / "R-T44_operating_margins.csv") if (TAB / "R-T44_operating_margins.csv").exists() else None
    if marg is not None:
        served = marg[marg.operationally_served == True]  # noqa: E712
        uniq = served.drop_duplicates(subset=PK)
        # pp ≈ 100 * fraction
        ok_units = True
        sub = served.dropna(subset=["reserve_margin_pp", "reserve_margin_fraction"])
        if len(sub):
            ok_units = bool(np.allclose(sub["reserve_margin_pp"], 100.0 * sub["reserve_margin_fraction"], atol=1e-6))
        checks.append({"check": "reserve_pp_equals_100x_fraction", "pass": ok_units, "n": int(len(sub))})
        checks.append({"check": "unique_served_count_97", "pass": int(len(uniq)) == 97, "n": int(len(uniq))})
        checks.append({"check": "scenario_served_count_166", "pass": int(len(served)) == 166, "n": int(len(served))})
        checks.append(
            {
                "check": "no_zero_placeholder_for_unserved_margins",
                "pass": bool(marg.loc[~marg.operationally_served.fillna(False), "reserve_margin_pp"].isna().all()),
                "n": int((~marg.operationally_served.fillna(False)).sum()),
            }
        )
    panel = pd.read_csv(PANEL)
    checks.append({"check": "panel_rows_224", "pass": len(panel) == 224, "n": int(len(panel))})
    # SKIPPED energy must not be treated as energy-infeasible in Step8 exclusion file
    excl = OUT.parent / "step8" / "STEP8_VOLVO_I3_EXCLUSION_MECHANISMS.json"
    if excl.exists():
        data = json.loads(excl.read_text(encoding="utf-8"))
        ok = all(d.get("energy_status") == "SKIPPED" for d in data) and all(
            "energy-only" not in str(d.get("mechanism", "")).lower() for d in data
        )
        checks.append({"check": "volvo_I3_exclusions_not_energy_only", "pass": ok, "n": len(data)})

    chk_df = pd.DataFrame(checks)
    chk_df.to_csv(OUT / "STEP9_CONTENT_CHECKS.csv", index=False, lineterminator="\n")
    summary = {
        "n_catalog_rows": int(len(cdf)),
        "n_missing": int((~cdf["file_exists"]).sum()),
        "content_checks_pass": int(chk_df["pass"].sum()) if len(chk_df) else 0,
        "content_checks_total": int(len(chk_df)),
        "all_content_checks_pass": bool(chk_df["pass"].all()) if len(chk_df) else False,
    }
    (OUT / "STEP9_CATALOG_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    return summary


def phase_inspect() -> dict[str, Any]:
    """Build inspection log; mark visual status after loading PNG dimensions/presence."""
    OUT.mkdir(parents=True, exist_ok=True)
    reg_path = OUT / "STEP9_FIGURE_REGISTRY.json"
    if not reg_path.exists():
        phase_figures()
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    rows = []
    for gid, meta in reg.get("groups", {}).items():
        png = meta.get("png")
        pdf = meta.get("pdf")
        png_path = ROOT / png if png else None
        visual = "NOT_CHECKED"
        width = height = None
        issues = []
        if png_path and png_path.exists():
            try:
                from PIL import Image

                im = Image.open(png_path)
                width, height = im.size
                # Heuristic content checks
                if width < 400 or height < 300:
                    issues.append("low_resolution")
                if meta.get("status") == "MISSING":
                    issues.append("missing_file")
                visual = "AUTO_GEOMETRY_OK_PENDING_HUMAN_EYE" if not issues else "AUTO_ISSUES"
            except Exception as exc:  # noqa: BLE001
                issues.append(f"open_failed:{type(exc).__name__}")
                visual = "AUTO_FAILED"
        else:
            issues.append("png_missing")
            visual = "MISSING"
        rows.append(
            {
                "group_id": gid,
                "title": meta.get("title"),
                "png": png,
                "pdf": pdf,
                "width_px": width,
                "height_px": height,
                "source": meta.get("source"),
                "denominator": meta.get("denominator") or meta.get("denominator_unique_served"),
                "units_status_legend_required": True,
                "visual_inspection_status": visual,
                "issues": ";".join(issues) if issues else "",
                "inspection_pass": visual in {"AUTO_GEOMETRY_OK_PENDING_HUMAN_EYE"} and not issues,
            }
        )
    idf = pd.DataFrame(rows)
    idf.to_csv(OUT / "STEP9_FIGURE_INSPECTION_LOG.csv", index=False, lineterminator="\n")
    # Honest gate note: automated geometry ≠ full visual inspection of labels/geography
    report = {
        "n_groups": int(len(idf)),
        "n_auto_geometry_ok": int((idf["visual_inspection_status"] == "AUTO_GEOMETRY_OK_PENDING_HUMAN_EYE").sum()),
        "n_missing": int((idf["visual_inspection_status"] == "MISSING").sum()),
        "full_visual_inspection_claim": False,
        "note": (
            "Automated checks verify file presence and pixel geometry. "
            "Do not mark S9-02 inspection PASSED for label/legend/geography without human or image-model review of each PNG."
        ),
    }
    (OUT / "STEP9_INSPECTION_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2), flush=True)
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["margins", "figures", "catalog", "inspect", "all"])
    args = ap.parse_args()
    if args.phase in ("margins", "all"):
        phase_margins()
    if args.phase in ("figures", "all"):
        phase_figures()
    if args.phase in ("catalog", "all"):
        phase_catalog()
    if args.phase in ("inspect", "all"):
        phase_inspect()
    print("STEP9 DONE", args.phase, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
