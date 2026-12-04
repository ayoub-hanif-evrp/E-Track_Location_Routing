"""Step 4: migrate R-T34 / R-T37 semantics into campaign overlays (no frozen overwrite)."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.optimization.numerical_semantics import (  # noqa: E402
    canonicalize_certification,
    diagnose_initial_energy,
    energy_served_mask,
    reserve_margins,
)

STEP = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step4"
RT34 = ROOT / "results/final_evidence/tables/results/R-T34_reserve_sensitivity.csv"
RT37 = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"


def migrate_rt34(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    fracs, pps, kwhs, legacy = [], [], [], []
    for _, r in out.iterrows():
        if pd.isna(r.get("min_soc")) or pd.isna(r.get("soc_min")):
            fracs.append(None)
            pps.append(None)
            kwhs.append(None)
            legacy.append(r.get("reserve_margin_pp"))
            continue
        m = reserve_margins(
            min_soc=float(r["min_soc"]),
            reserve_frac=float(r["soc_min"]),
            usable_kwh=float(r["usable_kwh"]),
        )
        fracs.append(m["reserve_margin_fraction"])
        pps.append(m["reserve_margin_pp"])
        kwhs.append(m["reserve_margin_kwh"])
        legacy.append(r.get("reserve_margin_pp"))
    out["reserve_margin_pp_legacy_mislabeled_fraction"] = legacy
    out["reserve_margin_fraction"] = fracs
    out["reserve_margin_pp"] = pps
    out["reserve_margin_kwh"] = kwhs
    return out


def migrate_rt37(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    # Energy: SKIPPED → nullable, energy_evaluated=False
    out["energy_evaluated"] = False
    # Preserve legacy False columns for audit, then null the canonical fields.
    out["energy_feasible_legacy_false_when_skipped"] = out["energy_feasible"]
    out["energy_feasible"] = None
    out["energy_feasible_energy_only"] = None
    out["energy_status"] = "SKIPPED"
    out["certification_status_canonical"] = [
        canonicalize_certification(x) for x in out["certification_status"].astype(str)
    ]
    # Init diagnosis
    nom, corr, undecl, step8 = [], [], [], []
    for _, r in out.iterrows():
        d = diagnose_initial_energy(
            soc_frac=float(r["soc_frac"]),
            usable_kwh=float(r["usable_kwh"]),
            quantum_kwh=int(r["q"]),
            effective_init_kwh=float(r["E_truck_init_kwh"]),
        )
        nom.append(d["nominal_init_kwh"])
        corr.append(d["corrected_floor_q_init_kwh"])
        undecl.append(d["undeclared_init_kwh_vs_floor_q"])
        step8.append(d["protocol_change_requires_step8"])
    out["nominal_init_kwh"] = nom
    out["corrected_floor_q_init_kwh"] = corr
    out["undeclared_init_kwh_vs_floor_q"] = undecl
    out["init_protocol_change_requires_step8"] = step8
    out["energy_served_mask"] = [energy_served_mask(r) for _, r in out.iterrows()]
    # Null physical metrics already None on failed rows; assert zeros not masquerading.
    return out


def main() -> int:
    STEP.mkdir(parents=True, exist_ok=True)
    rt34 = migrate_rt34(pd.read_csv(RT34))
    rt34.to_csv(STEP / "R-T34_reserve_sensitivity_corrected.csv", index=False, lineterminator="\n")
    # Example pin
    ex = rt34[(rt34["vehicle_key"] == "eactros_600") & (rt34["od_id"] == "casa_agadir") & (rt34["soc_min"] == 0.1)]
    example = {}
    if len(ex):
        r = ex.iloc[0]
        example = {
            "min_soc": float(r["min_soc"]),
            "reserve": float(r["soc_min"]),
            "usable_kwh": float(r["usable_kwh"]),
            "legacy_reserve_margin_pp": float(r["reserve_margin_pp_legacy_mislabeled_fraction"]),
            "reserve_margin_fraction": float(r["reserve_margin_fraction"]),
            "reserve_margin_pp": float(r["reserve_margin_pp"]),
            "reserve_margin_kwh": float(r["reserve_margin_kwh"]),
        }

    rt37 = migrate_rt37(pd.read_csv(RT37))
    rt37.to_csv(STEP / "R-T37_energy_semantics_migrated.csv", index=False, lineterminator="\n")
    step8_keys = rt37[rt37["init_protocol_change_requires_step8"] == True][  # noqa: E712
        ["mission_id", "vehicle_key", "od_id", "soc_frac", "E_truck_init_kwh", "corrected_floor_q_init_kwh", "undeclared_init_kwh_vs_floor_q"]
    ].drop_duplicates()
    step8_keys.to_csv(STEP / "STEP8_INIT_ROUNDING_AFFECTED_KEYS.csv", index=False, lineterminator="\n")

    summary = {
        "rt34_n": int(len(rt34)),
        "rt34_example": example,
        "rt37_n": int(len(rt37)),
        "rt37_energy_served_mask_true": int(rt37["energy_served_mask"].sum()),
        "rt37_energy_evaluated_false": int((rt37["energy_evaluated"] == False).sum()),  # noqa: E712
        "rt37_init_step8_keys": int(len(step8_keys)),
        "volvo_50_example": None,
    }
    volvo = rt37[(rt37["vehicle_key"] == "volvo_475") & (rt37["soc_frac"] == 0.5)]
    if len(volvo):
        r = volvo.iloc[0]
        summary["volvo_50_example"] = {
            "E_truck_init_kwh": float(r["E_truck_init_kwh"]),
            "nominal_init_kwh": float(r["nominal_init_kwh"]),
            "corrected_floor_q_init_kwh": float(r["corrected_floor_q_init_kwh"]),
            "undeclared_init_kwh_vs_floor_q": float(r["undeclared_init_kwh_vs_floor_q"]),
        }
    (STEP / "MIGRATION_SUMMARY.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
