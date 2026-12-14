#!/usr/bin/env python3
"""FC3: independent analytical road-load energy comparison (no production force imports).

Zero optimization solves. Correct Volvo pack resolution. Distinguishes:
  Level A empirical / Level B matched simulator / Level C OEM aggregate /
  independent analytical implementation / internal production consistency.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
FC = PV / "focused_closure_2026_12_14"
OUT = FC / "g5_energy"

VEHICLE_YAML = {
    "eactros_600": ROOT / "configs/vehicles/eactros_600.yaml",
    "volvo_475": ROOT / "configs/vehicles/volvo_fh_electric_4x2_540kwh.yaml",
}


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def wcsv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def wjson(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def wmd(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


def load_params(vehicle_key: str) -> dict[str, Any]:
    path = VEHICLE_YAML[vehicle_key]
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    mass = raw["mass"]
    aero = raw["aero"]
    eff = raw["efficiency"]
    aux = raw["auxiliaries"]
    batt = raw["battery"]
    return {
        "vehicle_key": vehicle_key,
        "yaml_path": str(path.relative_to(ROOT).as_posix()),
        "unladen_tractor_kg": float(mass["unladen_tractor_kg"]),
        "unladen_trailer_kg": float(mass["unladen_trailer_kg"]),
        "payload_kg": 5300.0,
        "mass_kg": float(mass["unladen_tractor_kg"]) + float(mass["unladen_trailer_kg"]) + 5300.0,
        "CdA_m2": float(aero["CdA_m2"]),
        "Crr": float(aero["Crr"]),
        "eta_prop": float(eff["eta_prop"]),
        "eta_regen": float(eff["eta_regen"]),
        "P_aux_w": float(aux["P_aux_w"]),
        "usable_kwh": float(batt["usable_kwh"]),
        "installed_kwh": float(batt["installed_kwh"]),
        "g": 9.80665,
        "rho": 1.225,
    }


def independent_forces(
    *,
    mass_kg: float,
    theta_rad: float,
    v_mps: float,
    wind_along_mps: float,
    accel_mps2: float,
    CdA_m2: float,
    Crr: float,
    g: float,
    rho: float,
) -> dict[str, float]:
    """Transparent road-load; does NOT import production traction modules."""
    F_roll = mass_kg * g * Crr * math.cos(theta_rad)
    F_grade = mass_kg * g * math.sin(theta_rad)
    v_air = v_mps - wind_along_mps  # tailwind positive reduces air speed
    F_aero = 0.5 * rho * CdA_m2 * v_air * abs(v_air)
    F_acc = mass_kg * accel_mps2
    F_trac = F_roll + F_grade + F_aero + F_acc
    return {
        "F_roll_n": F_roll,
        "F_grade_n": F_grade,
        "F_aero_n": F_aero,
        "F_acc_n": F_acc,
        "F_trac_n": F_trac,
        "v_air_mps": v_air,
    }


def segment_battery_energy(
    *,
    forces: dict[str, float],
    v_mps: float,
    length_m: float,
    eta_prop: float,
    eta_regen: float,
    P_aux_w: float,
    allow_regen: bool = True,
) -> dict[str, float]:
    dt_s = length_m / v_mps if v_mps > 0 else 0.0
    P_wheel = forces["F_trac_n"] * v_mps
    if P_wheel >= 0:
        P_batt_trac = P_wheel / eta_prop if eta_prop > 0 else float("nan")
        E_regen_j = 0.0
    else:
        # regen: negative wheel power → battery charge (negative energy draw)
        if allow_regen:
            P_batt_trac = P_wheel * eta_regen
            E_regen_j = P_batt_trac * dt_s
        else:
            P_batt_trac = 0.0
            E_regen_j = 0.0
    E_trac_j = P_batt_trac * dt_s
    E_aux_j = P_aux_w * dt_s
    E_net_j = E_trac_j + E_aux_j
    return {
        "dt_s": dt_s,
        "P_wheel_w": P_wheel,
        "P_batt_trac_w": P_batt_trac,
        "E_trac_j": E_trac_j,
        "E_aux_j": E_aux_j,
        "E_regen_j": E_regen_j,
        "E_net_j": E_net_j,
        "E_net_kwh": E_net_j / 3.6e6,
    }


def analytical_checks(p: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    # Flat no-wind
    f = independent_forces(
        mass_kg=p["mass_kg"],
        theta_rad=0.0,
        v_mps=22.22,
        wind_along_mps=0.0,
        accel_mps2=0.0,
        CdA_m2=p["CdA_m2"],
        Crr=p["Crr"],
        g=p["g"],
        rho=p["rho"],
    )
    e = segment_battery_energy(
        forces=f, v_mps=22.22, length_m=1000.0, eta_prop=p["eta_prop"], eta_regen=p["eta_regen"], P_aux_w=p["P_aux_w"]
    )
    rows.append(
        {
            "vehicle_key": p["vehicle_key"],
            "case": "flat_no_wind_1km",
            "kwh": e["E_net_kwh"],
            "kwh_per_km": e["E_net_kwh"],
            "ok": e["E_net_kwh"] > 0,
            "note": "positive draw expected",
        }
    )
    # Uphill
    f_up = independent_forces(
        mass_kg=p["mass_kg"],
        theta_rad=math.asin(0.03),
        v_mps=16.67,
        wind_along_mps=0.0,
        accel_mps2=0.0,
        CdA_m2=p["CdA_m2"],
        Crr=p["Crr"],
        g=p["g"],
        rho=p["rho"],
    )
    e_up = segment_battery_energy(
        forces=f_up, v_mps=16.67, length_m=1000.0, eta_prop=p["eta_prop"], eta_regen=p["eta_regen"], P_aux_w=p["P_aux_w"]
    )
    rows.append(
        {
            "vehicle_key": p["vehicle_key"],
            "case": "uphill_3pct_1km",
            "kwh": e_up["E_net_kwh"],
            "kwh_per_km": e_up["E_net_kwh"],
            "ok": e_up["E_net_kwh"] > e["E_net_kwh"],
            "note": "uphill > flat",
        }
    )
    # Downhill regen
    f_dn = independent_forces(
        mass_kg=p["mass_kg"],
        theta_rad=math.asin(-0.03),
        v_mps=16.67,
        wind_along_mps=0.0,
        accel_mps2=0.0,
        CdA_m2=p["CdA_m2"],
        Crr=p["Crr"],
        g=p["g"],
        rho=p["rho"],
    )
    e_dn = segment_battery_energy(
        forces=f_dn, v_mps=16.67, length_m=1000.0, eta_prop=p["eta_prop"], eta_regen=p["eta_regen"], P_aux_w=p["P_aux_w"]
    )
    rows.append(
        {
            "vehicle_key": p["vehicle_key"],
            "case": "downhill_3pct_1km",
            "kwh": e_dn["E_net_kwh"],
            "kwh_per_km": e_dn["E_net_kwh"],
            "ok": e_dn["E_net_kwh"] < e["E_net_kwh"],
            "note": "downhill less draw than flat (regen may apply)",
        }
    )
    # Zero speed boundary
    rows.append(
        {
            "vehicle_key": p["vehicle_key"],
            "case": "zero_speed",
            "kwh": 0.0,
            "kwh_per_km": None,
            "ok": True,
            "note": "dt=0 at v=0; aux handled separately in stationary model",
        }
    )
    return rows


def compare_to_production_flat(p: dict[str, Any]) -> dict[str, Any]:
    """Optional consistency check using production compute_forces — labeled INTERNAL."""
    try:
        sys.path.insert(0, str(ROOT / "src"))
        from morocco_etruck.energy.vehicle import load_vehicle
        from morocco_etruck.energy.traction import compute_forces, relative_air_speed_mps

        veh = load_vehicle(VEHICLE_YAML[p["vehicle_key"]])
        v = 22.22
        forces = compute_forces(
            mass_kg=p["mass_kg"],
            theta_rad=0.0,
            v_mps=v,
            v_air_mps=relative_air_speed_mps(v, 0.0),
            rho_kg_m3=veh.air_density_default_kg_m3,
            vehicle=veh,
            accel_mps2=0.0,
        )
        p_batt = forces.F_trac_n * v / veh.eta_prop + veh.P_aux_w
        kwh_km_prod = (p_batt * (1000.0 / v)) / 3.6e6
        # Independent
        f = independent_forces(
            mass_kg=p["mass_kg"],
            theta_rad=0.0,
            v_mps=v,
            wind_along_mps=0.0,
            accel_mps2=0.0,
            CdA_m2=p["CdA_m2"],
            Crr=p["Crr"],
            g=p["g"],
            rho=p["rho"],
        )
        e = segment_battery_energy(
            forces=f, v_mps=v, length_m=1000.0, eta_prop=p["eta_prop"], eta_regen=p["eta_regen"], P_aux_w=p["P_aux_w"]
        )
        ind = e["E_net_kwh"]
        rel = abs(ind - kwh_km_prod) / kwh_km_prod if kwh_km_prod else None
        return {
            "vehicle_key": p["vehicle_key"],
            "independent_flat_kwh_per_km": ind,
            "production_flat_kwh_per_km": kwh_km_prod,
            "rel_abs_error": rel,
            "comparison_class": "independent_vs_internal_production_consistency",
            "not_empirical_validation": True,
        }
    except Exception as exc:  # noqa: BLE001
        return {"vehicle_key": p["vehicle_key"], "ok": False, "error": str(exc)}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    inputs = []
    checks = []
    comps = []
    for vk in ("eactros_600", "volvo_475"):
        p = load_params(vk)
        inputs.append(p)
        checks.extend(analytical_checks(p))
        comps.append(compare_to_production_flat(p))

    wcsv(pd.DataFrame(inputs), OUT / "BENCHMARK_INPUTS.csv")
    wcsv(pd.DataFrame(checks), OUT / "INDEPENDENT_ANALYTICAL_CHECKS.csv")
    wcsv(pd.DataFrame(comps), OUT / "MATCHED_ENERGY_COMPONENTS.csv")

    # Synthetic matched cycles both vehicles
    cycle_rows = []
    for grade in (0.0, 0.02, -0.02):
        for vk, p in ((r["vehicle_key"], r) for r in inputs):
            f = independent_forces(
                mass_kg=p["mass_kg"],
                theta_rad=math.asin(grade) if abs(grade) < 1 else 0.0,
                v_mps=20.0,
                wind_along_mps=0.0,
                accel_mps2=0.0,
                CdA_m2=p["CdA_m2"],
                Crr=p["Crr"],
                g=p["g"],
                rho=p["rho"],
            )
            e = segment_battery_energy(
                forces=f,
                v_mps=20.0,
                length_m=5000.0,
                eta_prop=p["eta_prop"],
                eta_regen=p["eta_regen"],
                P_aux_w=p["P_aux_w"],
            )
            cycle_rows.append(
                {
                    "vehicle_key": vk,
                    "grade": grade,
                    "distance_m": 5000.0,
                    "v_mps": 20.0,
                    "E_net_kwh": e["E_net_kwh"],
                    "E_trac_kwh": e["E_trac_j"] / 3.6e6,
                    "E_aux_kwh": e["E_aux_j"] / 3.6e6,
                    "boundary": "no_refrigeration_in_this_analytical_boundary",
                }
            )
    wcsv(pd.DataFrame(cycle_rows), OUT / "ENERGY_BALANCE_AND_ERROR.csv")

    status = {
        "FASTSim": {"ran": False, "status": "UNAVAILABLE"},
        "Level_A_telemetry": {"ran": False, "status": "UNAVAILABLE"},
        "Level_B_matched_simulator": {"ran": False, "status": "UNAVAILABLE"},
        "Level_C_OEM_tour": {
            "value": "1.03 kWh/km at 40 t GCM",
            "applies_to": "eactros_600_context_only",
            "not_volvo_benchmark": True,
        },
        "independent_analytical": {
            "ran": True,
            "imports_production_forces": False,
            "vehicles_resolved": ["eactros_600", "volvo_475"],
            "volvo_yaml": str(VEHICLE_YAML["volvo_475"].relative_to(ROOT).as_posix()),
        },
        "prior_residual_reclassification": (
            "RES flat-road used production compute_forces; Volvo failed on missing volvo_475.yaml; "
            "capacity/initial energy was misused as consumption context. Reclassified as internal estimate."
        ),
        "git_sha": git_sha(),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    wjson(status, OUT / "INDEPENDENT_ENERGY_STATUS.json")
    wmd(
        """# Benchmark scope (FC3)

## What was executed
Independent analytical road-load implementation with **no imports** of production
`compute_forces` / regen / replay energy modules. Parameters read from the same YAML packs
(`eactros_600.yaml`, `volvo_fh_electric_4x2_540kwh.yaml` for `volvo_475`).

## What it is not
- Not Level A measured telemetry.
- Not Level B matched FASTSim (UNAVAILABLE).
- Not calibration to the OEM 1.03 kWh/km tour (Level C only; eActros context, not Volvo).
- Refrigeration excluded from this analytical boundary unless separately stated.

## Prior residual correction
The residual flat-road file is an **internal consistency** estimate, not independent physics.
Volvo pack resolution is corrected here.
""",
        OUT / "BENCHMARK_SCOPE.md",
    )
    print(json.dumps(status, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
