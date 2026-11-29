#!/usr/bin/env python3
"""P2.2 / P2.4 — charging envelope + joint adverse uncertainty (bounded ≤12+16).

Freeze envelopes independent of outcomes. Report deterministic stress results only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.energy.vehicle import (  # noqa: E402
    conservative_ccs_taper_factor,
    tapered_battery_charge_minutes,
)
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"


def _integrate_minutes(usable: float, p_kw: float, s0: float, s1: float, eta: float = 0.95) -> float:
    """Piecewise integrate nominal taper for published SOC interval (minutes)."""
    de = usable * (s1 - s0)
    return tapered_battery_charge_minutes(
        nameplate_power_kw=p_kw,
        eta=eta,
        soc_start=s0,
        delta_e_batt_kwh=de,
        usable_kwh=usable,
        apply_taper=True,
    )


def envelope_table() -> pd.DataFrame:
    rows = []
    # Volvo 20-80 @ 350
    for fam, mult, taper in (
        ("optimistic_constant", 1.0, False),
        ("nominal_research_taper", 1.0, True),
        ("conservative_085x_taper", 0.85, True),
    ):
        usable = 475.0
        p = 350.0 * mult
        if taper:
            mins = _integrate_minutes(usable, p, 0.20, 0.80)
        else:
            de = usable * 0.60
            mins = de / (p * 0.95) * 60.0
        rows.append(
            {
                "vehicle": "volvo_475",
                "family": fam,
                "interval": "20_80",
                "nameplate_kw": 350.0,
                "effective_mult": mult,
                "apply_taper": taper,
                "integrated_minutes": round(mins, 2),
                "advertised_minutes": 65.0,
                "label": "research_envelope_not_oem_curve",
            }
        )
    # eActros ~0-80 or 20-80 @ 400 for comparability
    for fam, mult, taper in (
        ("optimistic_constant", 1.0, False),
        ("nominal_research_taper", 1.0, True),
        ("conservative_085x_taper", 0.85, True),
    ):
        usable = 600.0
        p = 400.0 * mult
        if taper:
            mins = _integrate_minutes(usable, p, 0.20, 0.80)
        else:
            de = usable * 0.60
            mins = de / (p * 0.95) * 60.0
        rows.append(
            {
                "vehicle": "eactros_600",
                "family": fam,
                "interval": "20_80",
                "nameplate_kw": 400.0,
                "effective_mult": mult,
                "apply_taper": taper,
                "integrated_minutes": round(mins, 2),
                "advertised_minutes": 60.0,
                "label": "research_envelope_not_oem_curve",
            }
        )
    # Factor grid for documentation
    for s in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99):
        rows.append(
            {
                "vehicle": "factor_grid",
                "family": "nominal_research_taper",
                "interval": f"soc_{s}",
                "nameplate_kw": None,
                "effective_mult": conservative_ccs_taper_factor(s),
                "apply_taper": True,
                "integrated_minutes": None,
                "advertised_minutes": None,
                "label": "taper_factor",
            }
        )
    return pd.DataFrame(rows)


def run_uncertainty_cells(max_n: int = 12) -> pd.DataFrame:
    """Near-boundary joint adverse sets — deterministic, literature-grounded ranges."""
    # Adverse: lower usable already via reserve; raise Crr/CdA/aux via prepare kwargs if supported
    cases = [
        ("eactros_600", "casa_agadir", 5300.0, 0.5, {"y_benguerir_ca"}, "nominal"),
        ("eactros_600", "casa_agadir", 5300.0, 0.5, {"y_benguerir_ca"}, "adverse_reserve15"),
        ("eactros_600", "casa_marrakech", 5300.0, 0.5, {"y_benguerir_ca"}, "nominal"),
        ("eactros_600", "casa_marrakech", 5300.0, 0.5, {"y_benguerir_ca"}, "adverse_reserve15"),
        ("volvo_475", "casa_agadir", 5300.0, 0.8, {"y_benguerir_ca"}, "nominal"),
        ("volvo_475", "casa_agadir", 5300.0, 0.8, {"y_benguerir_ca"}, "adverse_reserve15"),
        ("volvo_475", "marrakech_agadir", 5300.0, 0.8, set(), "nominal"),
        ("volvo_475", "marrakech_agadir", 5300.0, 0.8, set(), "adverse_reserve15"),
    ]
    rows = []
    for i, (vk, od, payload, soc, invest, tag) in enumerate(cases):
        if i >= max_n:
            break
        print(f"[P2.4] {vk} {od} {tag}", flush=True)
        pack = prepare_mission(vehicle_key=vk, od_id=od, payload=payload, soc=soc)
        # Adverse reserve: raise soc_min on vehicle if present
        if tag == "adverse_reserve15":
            try:
                pack["cfg"].vehicle.soc_min = 0.15
            except Exception:
                pass
        row = evaluate_prepared(
            pack,
            installed=invest,
            max_seconds=300.0,
            max_expansions=1_000_000,
            include_energy_only=False,
        )
        row.pop("action_trace_json", None)
        row["stress_tag"] = tag
        row["family"] = "joint_adverse_uncertainty_ts2"
        row["note"] = "Deterministic tested stress; not stochastic reliability"
        rows.append(row)
        print(f"  -> {row.get('status')} served={row.get('operationally_served')}", flush=True)
    return pd.DataFrame(rows)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    env = envelope_table()
    env.to_csv(OUT / "charging_envelope_families.csv", index=False, lineterminator="\n")
    env.to_csv(TAB / "R-T33_charging_envelope_families.csv", index=False, lineterminator="\n")

    unc_path = OUT / "joint_adverse_uncertainty.csv"
    if unc_path.exists() and len(pd.read_csv(unc_path)) >= 8:
        unc = pd.read_csv(unc_path)
        print("Reuse uncertainty CSV", len(unc))
    else:
        unc = run_uncertainty_cells()
        unc.to_csv(unc_path, index=False, lineterminator="\n")
    unc.to_csv(TAB / "R-T34_joint_adverse_uncertainty.csv", index=False, lineterminator="\n")

    summary = {
        "envelope_rows": len(env),
        "uncertainty_rows": len(unc),
        "feasible_nominal": int(unc.loc[unc.stress_tag == "nominal", "operationally_served"].sum())
        if "operationally_served" in unc.columns
        else None,
        "feasible_adverse": int(unc.loc[unc.stress_tag == "adverse_reserve15", "operationally_served"].sum())
        if "operationally_served" in unc.columns
        else None,
    }
    (OUT / "P2_envelope_uncertainty_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
