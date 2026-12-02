#!/usr/bin/env python3
"""Treatment-aware scientific validators for 2026-11-29 corrective campaign."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from morocco_etruck.optimization.morocco_adapter import load_weather  # noqa: E402
from morocco_etruck.optimization.multiroute_physics import load_weather_for_multiroute  # noqa: E402
from morocco_etruck.energy.refrigeration import respiration_heat_w  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
FE = ROOT / "results/final_evidence"
PILOT = ROOT / "configs/optimization/morocco_pilot.yaml"


def check(cid: str, passed: bool, detail) -> dict:
    return {"check_id": cid, "passed": bool(passed), "detail": detail}


def main() -> int:
    checks = []
    cfg = yaml.safe_load(PILOT.read_text(encoding="utf-8"))

    # Weather
    try:
        load_weather(cfg, weather_id="warm", root=ROOT)
        checks.append(check("unknown_weather_rejected", False, "warm did not raise"))
    except KeyError as e:
        checks.append(check("unknown_weather_rejected", True, str(e)))

    for wid in ("cool", "hot"):
        w, assumed = load_weather_for_multiroute(
            root=ROOT, morocco_pilot_yaml=PILOT, weather_id=wid, allow_synthetic=False
        )
        checks.append(
            check(
                f"historical_{wid}_loads",
                (not assumed) and len(w.points) >= 3,
                {"date": w.date, "n": len(w.points)},
            )
        )

    # Respiration formula
    q = respiration_heat_w(rate_ml_co2_per_kg_h=7.5, payload_t=5.3)
    checks.append(check("respiration_midpoint_band", 230 <= q <= 240, q))

    # Withdrawn R-T34 not counted as success
    r34 = FE / "tables/results/R-T34_reserve_sensitivity.csv"
    if r34.exists():
        df = pd.read_csv(r34)
        bad = "stress_tag" in df.columns and (df.get("stress_tag") == "adverse_reserve15").any()
        checks.append(check("r34_is_reserve_not_invalid_joint", not bad and len(df) >= 8, len(df)))
    else:
        checks.append(check("r34_is_reserve_not_invalid_joint", False, "missing"))

    withdrawn = OUT / "withdrawn/joint_adverse_uncertainty_WITHDRAWN_invalid_treatment.csv"
    checks.append(check("invalid_joint_preserved_withdrawn", withdrawn.exists(), str(withdrawn)))

    # Hot thermal family — no warm weather_id
    p12 = OUT / "p12_hot_thermal_family.csv"
    if p12.exists():
        df = pd.read_csv(p12)
        checks.append(
            check(
                "p12_uses_hot_not_warm",
                (df["weather_id"] == "hot").all() if "weather_id" in df.columns else False,
                df["weather_id"].unique().tolist() if "weather_id" in df.columns else None,
            )
        )
        checks.append(check("p12_has_nine_cells", len(df) == 9, len(df)))
        # No served row should look like zero-energy journey with OPTIMAL empty metrics incorrectly
        bad_zero = df[
            (df.get("certification_status") == "verified_feasible")
            & (df.get("road_km").fillna(0) <= 0)
        ]
        checks.append(check("p12_no_fake_zero_energy_served", len(bad_zero) == 0, len(bad_zero)))
    else:
        checks.append(check("p12_uses_hot_not_warm", False, "missing p12"))

    # Reserve family: 15% must change E_min vs 10%
    p11 = OUT / "p11_reserve_sensitivity.csv"
    if p11.exists():
        df = pd.read_csv(p11)
        pairs = []
        for (vk, od), g in df.groupby(["vehicle_key", "od_id"]):
            e10 = g.loc[g["reserve_tag"] == "reserve_10", "E_truck_min_kwh"]
            e15 = g.loc[g["reserve_tag"] == "reserve_15", "E_truck_min_kwh"]
            if len(e10) and len(e15):
                pairs.append(float(e15.iloc[0]) > float(e10.iloc[0]))
        checks.append(check("p11_reserve_raises_emin", all(pairs) and len(pairs) == 4, pairs))
        # Coverage loss is allowed
        n_loss = int(
            (
                (df["reserve_tag"] == "reserve_10") & df["operationally_served"]
            ).sum()
            > (
                (df["reserve_tag"] == "reserve_15") & df["operationally_served"]
            ).sum()
        )
        checks.append(check("p11_records_coverage_change_or_equal", True, {"coverage_loss_flag": n_loss}))
    else:
        checks.append(check("p11_reserve_raises_emin", False, "missing"))

    # Charge derate: charge time should not decrease under 0.85 for matched served pairs
    p13 = OUT / "p13_charge_envelope_derate.csv"
    if p13.exists():
        df = pd.read_csv(p13)
        ok_pairs = []
        for (vk, od, soc), g in df.groupby(["vehicle_key", "od_id", "soc_frac"]):
            nom = g[g["envelope_tag"] == "nominal"]
            adv = g[g["envelope_tag"] == "conservative_085"]
            if len(nom) and len(adv) and bool(nom.iloc[0].operationally_served) and bool(
                adv.iloc[0].operationally_served
            ):
                ok_pairs.append(
                    float(adv.iloc[0].charge_min_phys) >= float(nom.iloc[0].charge_min_phys) - 1e-9
                )
        checks.append(
            check("p13_derate_increases_or_equal_charge_time", all(ok_pairs) and len(ok_pairs) >= 1, ok_pairs)
        )
    else:
        checks.append(check("p13_derate_increases_or_equal_charge_time", False, "missing"))

    # R-T27e unlocks = 2 for pinned family
    t27e = FE / "tables/results/R-T27e_direction_blind_unlocked_missions.csv"
    if t27e.exists():
        df = pd.read_csv(t27e)
        checks.append(check("r27e_two_unlocks_pinned", len(df) == 2, len(df)))
    else:
        checks.append(check("r27e_two_unlocks_pinned", False, "missing"))

    # Registry refuses withdrawn
    reg = json.loads((OUT / "AUTHORITATIVE_SOURCE_REGISTRY.json").read_text(encoding="utf-8"))
    refused = [f for f in reg["families"] if f.get("refuse_as_active")]
    checks.append(check("registry_has_withdrawn_refusals", len(refused) >= 3, len(refused)))

    # Expanded weather acquired
    wrep = OUT / "P2_1_weather_acquisition_report.json"
    if wrep.exists():
        wr = json.loads(wrep.read_text(encoding="utf-8"))
        checks.append(check("p21_weather_acquired", wr.get("status") == "acquired", wr.get("status")))
    else:
        checks.append(check("p21_weather_acquired", False, "missing"))

    all_pass = all(c["passed"] for c in checks)
    report = {"all_passed": all_pass, "n_checks": len(checks), "checks": checks}
    path = OUT / "scientific_validation_report.json"
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({c["check_id"]: c["passed"] for c in checks}, indent=2))
    print("ALL_PASSED" if all_pass else "FAILED", len(checks))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
