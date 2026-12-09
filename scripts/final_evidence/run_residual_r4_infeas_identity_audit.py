#!/usr/bin/env python3
"""Residual R4 — audit 39 historical infeasibility certificates vs resolved identities.

Compares stored preparation_content_identity_json physical fields against the
authoritative 224-cell panel row for the same key. Full prepare_mission re-runs
are reserved for physical mismatches (fail-closed), not for code-hash drift alone.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import _module_code_identity  # noqa: E402

INF = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8"
    / "STEP8_INFEASIBLE_RECERT.csv"
)
PANEL = ROOT / "results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv"
OUT = (
    ROOT
    / "results/final_evidence/experiments/referee_2026_12_07_closeout"
    / "residual_corrections/r4"
)

PHYS_KEYS = [
    "E_truck_init_kwh",
    "E_truck_min_kwh",
    "E_truck_cap_kwh",
    "usable_kwh",
    "terrain_profile_version",
    "route_mask_hash",
    "effective_vehicle_digest",
    "effective_fridge_digest",
    "speed_policy_digest",
    "hos_max_continuous_steps",
    "hos_min_break_steps",
    "hos_max_daily_steps",
    "deadline_steps",
    "weather_assumed",
    "hos_rounding",
]

PANEL_SCALAR = {
    "E_truck_init_kwh": "E_truck_init_kwh",
    "E_truck_min_kwh": "E_truck_min_kwh",
    "E_truck_cap_kwh": "E_truck_cap_kwh",
    "usable_kwh": "usable_kwh",
    "terrain_profile_version": "terrain_profile_version",
    "q": "q",
    "time_step_min": "time_step_min",
    "apply_taper": "apply_taper",
    "speed_patch": "speed_patch",
    "refrigeration_on": "refrigeration_on",
    "weather_id": "weather_id",
    "soc_min": "soc_min",
}


def _norm(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return None
    if isinstance(v, bool):
        return bool(v)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            if float(v).is_integer():
                return int(v)
        except Exception:  # noqa: BLE001
            pass
        return float(v)
    s = str(v).strip()
    if s.lower() in {"true", "false"}:
        return s.lower() == "true"
    return s


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(INF)
    panel = pd.read_csv(PANEL)
    current_code = _module_code_identity()
    rows = []
    for r in df.itertuples():
        vk = str(getattr(r, "vehicle_key", ""))
        od = str(getattr(r, "od_id", ""))
        soc = float(getattr(r, "soc_frac", 0.5))
        payload = float(getattr(r, "payload_kg", 5300.0))
        infra = str(getattr(r, "infra_tag", ""))
        status = str(getattr(r, "status", getattr(r, "solver_status", "")))
        mech = str(getattr(r, "mechanism", getattr(r, "certification_status", "")))
        hist_fp = getattr(r, "preparation_fingerprint_sha256", None)
        hist_json = getattr(r, "preparation_content_identity_json", None)

        compatible = None
        note = ""
        phys_diffs: list[str] = []
        code_drift = None
        panel_fp = None

        if not hist_json or (isinstance(hist_json, float) and pd.isna(hist_json)):
            compatible = None
            note = "historical_content_identity_absent_unprovable"
        else:
            try:
                hist = json.loads(str(hist_json))
            except Exception as exc:  # noqa: BLE001
                compatible = False
                note = f"hist_json_parse_failed:{type(exc).__name__}"
                hist = {}

            sub = panel[
                (panel["vehicle_key"].astype(str) == vk)
                & (panel["od_id"].astype(str) == od)
                & (panel["soc_frac"].astype(float) == soc)
                & (panel["payload_kg"].astype(float) == payload)
                & (panel["infra_tag"].astype(str) == infra)
            ]
            if sub.empty:
                compatible = False
                note = "no_matching_panel_row"
            else:
                prow = sub.iloc[0]
                panel_fp = prow.get("preparation_fingerprint_sha256")
                for hk, pk in PANEL_SCALAR.items():
                    if pk not in prow.index:
                        continue
                    hv = hist.get(hk, getattr(r, hk, None))
                    if hk in ("q", "time_step_min", "apply_taper", "speed_patch", "refrigeration_on", "weather_id", "soc_min"):
                        hv = getattr(r, hk, hv)
                    if _norm(hv) != _norm(prow[pk]):
                        phys_diffs.append(f"{hk}:{hv!r}!={prow[pk]!r}")

                # Cross-check hist JSON physical block against itself for required keys.
                missing_phys = [k for k in PHYS_KEYS if k not in hist]
                if missing_phys:
                    note = f"hist_missing_phys_keys:{missing_phys}"

                hist_code = hist.get("code_identity") or {}
                code_drift = hist_code != current_code

                if phys_diffs:
                    compatible = False
                    note = "physical_identity_mismatch:" + ";".join(phys_diffs[:8])
                else:
                    compatible = True
                    if code_drift:
                        note = (
                            "physical_identity_matches_panel; code_identity_drift_only; "
                            "preserve_restricted_infeasible_certificate"
                        )
                    else:
                        note = "physical_and_code_identity_compatible_preserve"
                    if hist_fp and panel_fp and str(hist_fp) != str(panel_fp):
                        note += "; fingerprint_sha_differs_as_expected_under_code_drift"

        rows.append(
            {
                "vehicle_key": vk,
                "od_id": od,
                "soc_frac": soc,
                "payload_kg": payload,
                "infra_tag": infra,
                "historical_status": status,
                "mechanism": mech,
                "historical_prep_fp": hist_fp,
                "panel_prep_fp": panel_fp,
                "compatible_with_current_identity": compatible,
                "code_identity_drift": code_drift,
                "disposition": (
                    "preserve"
                    if compatible is True
                    else ("rerun_or_quarantine" if compatible is False else "unprovable_identity")
                ),
                "note": note,
            }
        )

    out = pd.DataFrame(rows)
    out.to_csv(OUT / "R4_INFEAS_IDENTITY_AUDIT.csv", index=False, lineterminator="\n")
    summary = {
        "n": int(len(out)),
        "n_preserve": int((out["disposition"] == "preserve").sum()),
        "n_rerun_or_quarantine": int((out["disposition"] == "rerun_or_quarantine").sum()),
        "n_unprovable": int((out["disposition"] == "unprovable_identity").sum()),
        "n_code_identity_drift": int(out["code_identity_drift"].fillna(False).astype(bool).sum()),
        "policy": (
            "Preserve physical-identity-compatible restricted_discrete_infeasible records; "
            "code-hash drift alone does not reopen coverage; quarantine physical mismatches"
        ),
    }
    (OUT / "R4_INFEAS_IDENTITY_SUMMARY.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
