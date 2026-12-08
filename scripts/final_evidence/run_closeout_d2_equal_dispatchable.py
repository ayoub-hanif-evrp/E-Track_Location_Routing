#!/usr/bin/env python3
"""Phase D2 — equal effective dispatchable-energy battery control (max 4 cells).

Constructs a discrete equal-dispatchable pair via E_init_discrete - E_min_discrete
on the q=2 grid for volvo_475 @ 80% and volvo_usable600_cf. Solves
casa_marrakech + casa_agadir × 2 packs under I2 (Benguerir+Larache).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.battery_bounds import (  # noqa: E402
    ceil_q,
    declared_init_kwh_from_soc,
    floor_q,
)
from morocco_etruck.energy.vehicle import load_vehicle  # noqa: E402
from historical_runner_policy import CLASS_AUTHORITATIVE_FINGERPRINT, declare_runner  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402
from run_paper_scientific_results_campaign import VEHICLES  # noqa: E402

declare_runner(__file__, classification=CLASS_AUTHORITATIVE_FINGERPRINT)

# Register non-OEM CF pack
VEHICLES["volvo_usable600_cf"] = ROOT / "configs/vehicles/_counterfactual_volvo_usable600.yaml"

OUT = ROOT / "results/final_evidence/experiments/referee_2026_12_07_closeout/phase_d/d2"
TRACES = OUT / "traces"
STEP7_CF = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step7"
    / "STEP7_BATTERY_CF_EQUAL_CONTROLS.csv"
)

INFRA = "I2"
INSTALLED = {"y_benguerir_ca", "y_larache_rt"}
Q = 2
RESERVE = 0.10


def _pack_discrete(*, usable: float, soc: float, q: int = Q) -> dict[str, Any]:
    e_init = declared_init_kwh_from_soc(
        soc, usable, quantum_kwh=q, policy="conservative_floor_q"
    )
    e_min = ceil_q(RESERVE * usable, q)
    e_cap = floor_q(usable, q)
    return {
        "usable_kwh": usable,
        "soc_frac": soc,
        "E_init_discrete": int(e_init),
        "E_min_discrete": int(e_min),
        "E_cap_discrete": int(e_cap),
        "dispatchable_discrete": int(e_init) - int(e_min),
        "nominal_init_kwh": float(soc) * float(usable),
        "nominal_reserve_kwh": float(RESERVE) * float(usable),
        "nominal_dispatchable_kwh": float(soc - RESERVE) * float(usable),
    }


def _equal_dispatchable_design() -> dict[str, Any]:
    """Volvo 80% → discrete disp 332; CF SOC chosen so discrete disp matches."""
    volvo = _pack_discrete(usable=475.0, soc=0.8)
    target = int(volvo["dispatchable_discrete"])  # 380-48=332
    # Analytical equal-nominal: (332.5+60)/600
    nom_soc = (332.5 + 60.0) / 600.0
    # Search grid-representable SOC that yields target discrete dispatchable
    # Prefer floor policy on a declared SOC; do not round upward to force match.
    cf_init_needed = target + ceil_q(RESERVE * 600.0, Q)  # 332+60=392
    # SOC that floors to 392: [392/600, 394/600)
    soc_lo = cf_init_needed / 600.0
    soc_hi = (cf_init_needed + Q) / 600.0
    # Use exact analytic SOC; floor_q(392.5)=392 → disp 332
    cf_soc = nom_soc
    cf = _pack_discrete(usable=600.0, soc=cf_soc)
    equality = "discrete" if cf["dispatchable_discrete"] == target else "nominal_only_mismatch"
    return {
        "quantum_kwh": Q,
        "reserve_frac": RESERVE,
        "volvo_475": volvo,
        "volvo_usable600_cf": cf,
        "target_dispatchable_discrete": target,
        "analytic_cf_soc": nom_soc,
        "cf_soc_used": cf_soc,
        "cf_soc_floor_window": [soc_lo, soc_hi],
        "equality_kind": equality,
        "nominal_vs_discrete": {
            "volvo_nominal_disp": volvo["nominal_dispatchable_kwh"],
            "volvo_discrete_disp": volvo["dispatchable_discrete"],
            "cf_nominal_disp": cf["nominal_dispatchable_kwh"],
            "cf_discrete_disp": cf["dispatchable_discrete"],
            "discrete_equal": cf["dispatchable_discrete"] == target,
            "note": (
                "Equal absolute init 380 kWh (Step7) is NOT equal dispatchable "
                "(332.5 vs 320 nominal). This control equalizes discrete "
                "E_init - E_min on q=2."
            ),
        },
        "step7_reference": str(STEP7_CF.relative_to(ROOT)).replace("\\", "/")
        if STEP7_CF.exists()
        else None,
        "charging_envelope_note": (
            "CCS max charge power held from vehicle YAML; C-rate not retuned; "
            "mass fixed in counterfactual YAML."
        ),
    }


def _save_trace(row: dict[str, Any], stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    tp = TRACES / f"{stem}.json"
    slim = {k: v for k, v in row.items() if "trace" not in k.lower() or k.endswith("_path")}
    for k in ("action_trace_json", "solver_action_trace_json"):
        if k in row:
            slim[k] = row[k]
    tp.write_text(json.dumps(slim, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
    return str(tp.relative_to(ROOT)).replace("\\", "/")


def _solve_cell(*, vehicle_key: str, od_id: str, soc: float, case_id: str) -> dict[str, Any]:
    pack = prepare_mission(
        vehicle_key=vehicle_key,
        od_id=od_id,
        payload=5300.0,
        soc=soc,
        q=Q,
        time_step_min=2,
        apply_taper=True,
        speed_patch=True,
        refrigeration_on=True,
        weather_id="cool",
        soc_min=RESERVE,
        init_energy_policy="conservative_floor_q",
    )
    row = evaluate_prepared(
        pack,
        installed=set(INSTALLED),
        max_seconds=300.0,
        max_expansions=1_000_000,
        include_energy_only=False,
    )
    escalated = False
    status = str(row.get("status") or row.get("solver_status") or "")
    if status in {"LIMIT_REACHED", "UNKNOWN"}:
        row = evaluate_prepared(
            pack,
            installed=set(INSTALLED),
            max_seconds=600.0,
            max_expansions=5_000_000,
            include_energy_only=False,
        )
        escalated = True
    row["escalated"] = escalated
    row["case_id"] = case_id
    row["infra_tag"] = INFRA
    row["family"] = "d2_equal_dispatchable"
    row["non_oem_pack"] = vehicle_key == "volvo_usable600_cf"
    row["dispatchable_discrete"] = int(row["E_truck_init_kwh"]) - int(row["E_truck_min_kwh"])
    stem = f"d2_{vehicle_key}_{od_id}_disp{row['dispatchable_discrete']}"
    row["trace_path"] = _save_trace(row, stem)
    for k in ("action_trace_json", "solver_action_trace_json", "energy_action_trace_json"):
        row.pop(k, None)
    return row


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TRACES.mkdir(parents=True, exist_ok=True)
    design = _equal_dispatchable_design()
    (OUT / "D2_EQUAL_DISPATCHABLE_DESIGN.json").write_text(
        json.dumps(design, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    assert design["equality_kind"] == "discrete", design
    assert design["volvo_475"]["dispatchable_discrete"] == design["volvo_usable600_cf"][
        "dispatchable_discrete"
    ]

    # Verify YAML packs
    v475 = load_vehicle(VEHICLES["volvo_475"])
    v600 = load_vehicle(VEHICLES["volvo_usable600_cf"])
    assert float(v475.usable_kwh) == 475.0
    assert float(v600.usable_kwh) == 600.0

    cells = [
        ("volvo_475", "casa_marrakech", 0.8, "D2-01"),
        ("volvo_usable600_cf", "casa_marrakech", design["cf_soc_used"], "D2-02"),
        ("volvo_475", "casa_agadir", 0.8, "D2-03"),
        ("volvo_usable600_cf", "casa_agadir", design["cf_soc_used"], "D2-04"),
    ]
    assert len(cells) <= 4

    out_path = OUT / "D2_EQUAL_DISPATCHABLE_SOLVES.csv"
    prev = pd.read_csv(out_path) if out_path.exists() else pd.DataFrame()
    done = (
        set(prev["case_id"].astype(str))
        if not prev.empty and "case_id" in prev.columns
        else set()
    )
    rows = prev.to_dict(orient="records") if not prev.empty else []

    for vk, od, soc, cid in cells:
        if cid in done:
            print(f"D2 resume-skip {cid}", flush=True)
            continue
        print(f"D2 solve {cid} {vk} {od} soc={soc}", flush=True)
        row = _solve_cell(vehicle_key=vk, od_id=od, soc=float(soc), case_id=cid)
        print(
            f"  -> E_init={row.get('E_truck_init_kwh')} E_min={row.get('E_truck_min_kwh')} "
            f"disp={row.get('dispatchable_discrete')} status={row.get('status')} "
            f"served={row.get('operationally_served')}",
            flush=True,
        )
        rows = [x for x in rows if str(x.get("case_id")) != cid]
        rows.append(row)
        done.add(cid)
        pd.DataFrame(rows).to_csv(out_path, index=False, lineterminator="\n")

    df = pd.DataFrame(rows)
    # Reference Step7 equal-init / equal-SOC
    ref_note = None
    if STEP7_CF.exists():
        ref = pd.read_csv(STEP7_CF)
        ref.to_csv(OUT / "D2_STEP7_EQUAL_CONTROLS_REFERENCE.csv", index=False, lineterminator="\n")
        ref_note = {
            "n_step7_cells": int(len(ref)),
            "controls": sorted(ref["control"].dropna().unique().tolist())
            if "control" in ref.columns
            else [],
        }

    summary = {
        "n_cells": int(len(df)),
        "infra": INFRA,
        "installed": sorted(INSTALLED),
        "equality_kind": design["equality_kind"],
        "dispatchable_discrete_target": design["target_dispatchable_discrete"],
        "dispatchable_observed": sorted(
            {int(x) for x in df["dispatchable_discrete"].dropna().astype(int).unique()}
        )
        if len(df) and "dispatchable_discrete" in df.columns
        else [],
        "n_served": int(df["operationally_served"].fillna(False).astype(bool).sum())
        if len(df) and "operationally_served" in df.columns
        else 0,
        "step7_reference": ref_note,
        "interpretation": (
            "Any difference is conditional on capacity/headroom/taper/regeneration "
            "dynamics under equal discrete dispatchable energy; not brand superiority "
            "or commercial availability of the 600 kWh CF pack."
        ),
    }
    (OUT / "D2_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
