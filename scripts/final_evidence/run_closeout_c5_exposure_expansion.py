#!/usr/bin/env python3
"""Phase C5 — 136-key exposure screen + execute 12 expansion reopt cells."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_c/c5"
STEP6 = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step6"
INV = STEP6 / "STEP6_MATCHED_PANEL_INVENTORY.csv"
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
FAIL_ARCS = {
    "4cdd8ccfa29a6839",
    "de460fd517a844be",
    "f3860037def5a311",
}


def _load_actions(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    d = json.loads(path.read_text(encoding="utf-8"))
    acts = d.get("solver_action_trace_json") or d.get("action_trace_json") or []
    if isinstance(acts, str):
        try:
            acts = json.loads(acts)
        except Exception:  # noqa: BLE001
            return []
    return list(acts) if isinstance(acts, list) else []


def _drive_arcs(actions: list[dict[str, Any]]) -> set[str]:
    out = set()
    for a in actions:
        if a.get("type") == "DRIVE" or a.get("action_type") == "DRIVE":
            if a.get("arc_id"):
                out.add(str(a["arc_id"]))
    return out


def phase_screen() -> pd.DataFrame:
    panel = pd.read_csv(PANEL)
    # 136 infra-tagged keys: unique vehicle/od/soc/infra_tag
    key_cols = ["vehicle_key", "od_id", "soc_frac", "infra_tag"]
    for c in key_cols:
        if c not in panel.columns:
            raise SystemExit(f"panel missing {c}")
    panel["soc_frac"] = panel["soc_frac"].astype(float)
    keys = panel.drop_duplicates(key_cols).copy()
    rows = []
    for r in keys.itertuples():
        subset = panel[
            (panel["vehicle_key"] == r.vehicle_key)
            & (panel["od_id"] == r.od_id)
            & (panel["soc_frac"] == float(r.soc_frac))
            & (panel["infra_tag"].astype(str) == str(r.infra_tag))
        ]
        served = False
        exposed = False
        hit_arcs: set[str] = set()
        trace = None
        if "operationally_served" in subset.columns:
            served_rows = subset[subset["operationally_served"].fillna(False).astype(bool)]
        else:
            served_rows = subset[subset.get("status") == "OPTIMAL"] if "status" in subset.columns else subset.iloc[0:0]
        if not served_rows.empty:
            served = True
            tp = served_rows.iloc[0].get("trace_path")
            if tp and not (isinstance(tp, float) and math.isnan(tp)):
                trace = str(tp)
                arcs = _drive_arcs(_load_actions(Path(trace)))
                hit_arcs = arcs & FAIL_ARCS
                exposed = bool(hit_arcs)
        # Also flag OD-level exposure for Agadir corridor even without served trace
        od_exposed = str(r.od_id) in {
            "casa_agadir",
            "agadir_casa",
            "marrakech_agadir",
            "agadir_marrakech",
        }
        rows.append(
            {
                "vehicle_key": r.vehicle_key,
                "od_id": r.od_id,
                "soc_frac": float(r.soc_frac),
                "infra_tag": r.infra_tag,
                "n_panel_rows": int(len(subset)),
                "operationally_served": served,
                "trace_path": trace,
                "exposed_failing_arcs": ",".join(sorted(hit_arcs)),
                "exposed_via_trace": exposed,
                "od_on_agadir_corridor": od_exposed,
                "material_for_terrain_claims": bool(exposed or od_exposed),
            }
        )
    df = pd.DataFrame(rows)
    assert len(df) == 136, len(df)
    df.to_csv(OUT / "C5_EXPOSURE_SCREEN.csv", index=False, lineterminator="\n")
    return df


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    traces = OUT / "traces"
    traces.mkdir(parents=True, exist_ok=True)
    screen = phase_screen()

    decision = {
        "decision": "execute_12_expansion_cells",
        "rationale": (
            "Expansion ODs marrakech_agadir/agadir_marrakech were triggered by Step-5 "
            "failing-arc exposure and are material to Agadir corridor terrain interpretation "
            "and primary robustness claims."
        ),
        "budget": {
            "max_stored_profile_evals": 20,
            "max_expansion_cells": 12,
            "max_adaptive_external_reopts": 12,
            "standard_time_s": 300,
            "standard_expansions": 1_000_000,
            "escalation_time_s": 600,
            "escalation_expansions": 5_000_000,
        },
        "n_infra_tagged_keys_screened": int(len(screen)),
        "n_exposed_via_trace": int(screen["exposed_via_trace"].sum()),
        "n_od_on_agadir_corridor": int(screen["od_on_agadir_corridor"].sum()),
    }
    (OUT / "C5_EXPANSION_DECISION.json").write_text(
        json.dumps(decision, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
    import stepwise_step6_matched_terrain_and_reserve as s6  # noqa: E402

    inv = pd.read_csv(INV)
    exp = inv[inv["phase"] == "expansion_triggered_reopt"].copy()
    assert len(exp) == 12, len(exp)
    out_path = OUT / "C5_EXPANSION_REOPT.csv"
    prev = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame()
    done = (
        set(prev["inventory_id"].astype(str))
        if not prev.empty and "inventory_id" in prev.columns
        else set()
    )
    rows = prev.to_dict(orient="records") if not prev.empty else []

    for r in exp.itertuples():
        iid = str(r.inventory_id)
        if iid in done:
            print(f"C5 resume-skip {iid}", flush=True)
            continue
        print(f"C5 expanding {iid}", flush=True)
        installed = s6._installed_set(getattr(r, "installed", ""))
        pack = prepare_mission(
            vehicle_key=str(r.vehicle_key),
            od_id=str(r.od_id),
            payload=5300.0,
            soc=float(r.soc_frac),
            q=2,
            time_step_min=2,
            apply_taper=True,
            speed_patch=True,
            refrigeration_on=True,
            weather_id="cool",
            soc_min=0.1,
            terrain_profile_version=str(r.terrain_profile_version),
            weather_points_mode="pilot",
        )
        row = evaluate_prepared(
            pack,
            installed=installed,
            max_seconds=300.0,
            max_expansions=1_000_000,
            include_energy_only=False,
        )
        row["inventory_id"] = iid
        row["phase"] = "expansion_triggered_reopt"
        row["vehicle_key"] = r.vehicle_key
        row["od_id"] = r.od_id
        row["soc_frac"] = float(r.soc_frac)
        row["installed"] = getattr(r, "installed", "")
        row["terrain_profile_version"] = r.terrain_profile_version
        installed_label = (
            str(r.installed) if pd.notna(r.installed) and str(r.installed).strip() else "none"
        )
        stem = (
            f"c5_{r.vehicle_key}_{r.od_id}_s{int(round(100 * float(r.soc_frac)))}"
            f"_{r.terrain_profile_version}_{installed_label.replace(',', '-')}"
        )
        # Drop bulky traces from CSV; keep path if s6 helper available
        try:
            row["trace_path"] = s6._save_trace(row, stem)
        except Exception:  # noqa: BLE001
            tp = traces / f"{stem}.json"
            slim = {k: v for k, v in row.items() if "trace" not in k.lower() or k.endswith("_path")}
            tp.write_text(json.dumps(slim, indent=2, default=str) + "\n", encoding="utf-8")
            row["trace_path"] = str(tp.relative_to(ROOT)).replace("\\", "/")
        for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
            row.pop(k, None)
        print(
            f"  -> solver={row.get('solver_status')} served={row.get('operationally_served')} "
            f"cert={row.get('certification_status')}",
            flush=True,
        )
        rows.append(row)
        done.add(iid)
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")

    exp_df = pd.DataFrame(rows)
    summary = {
        "n_screen_keys": int(len(screen)),
        "n_expansion_cells_inventoried": 12,
        "n_expansion_cells_executed": int(len(exp_df)),
        "n_expansion_served": int(exp_df["operationally_served"].fillna(False).astype(bool).sum())
        if "operationally_served" in exp_df.columns
        else None,
        "decision": decision,
    }
    (OUT / "C5_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
