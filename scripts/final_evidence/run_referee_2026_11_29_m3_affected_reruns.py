#!/usr/bin/env python3
"""M3 follow-up: rerun every respiration-override cell published under the
pre-fix DRIVE-table fingerprint (P1.2 tx+resp remainder + P1.4 adverse).

Old rows are retained in their original CSVs and marked superseded in the
registry; corrected rows land in m3_affected_reruns.csv.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from run_referee_2026_11_29_mandatory import RESP_W, _run_family  # noqa: E402


def cells() -> list[dict]:
    out = []
    # P1.2 remaining tx+resp cell
    out.append({
        "key": {"vehicle_key": "eactros_600", "od_id": "casa_marrakech", "treatment": "hot_tx_resp"},
        "prepare": dict(vehicle_key="eactros_600", od_id="casa_marrakech", payload=5300.0,
                        soc=0.5, weather_id="hot", refrigeration_on=True, respiration_w=RESP_W),
        "installed": {"y_benguerir_ca"},
        "stem": "m3r_eactros_600_casa_marrakech_hot_tx_resp",
    })
    # P1.4 combined adverse cells (hot + transmission + respiration + x0.85 derate)
    for vk, od, soc in [
        ("eactros_600", "casa_agadir", 0.5),
        ("eactros_600", "casa_marrakech", 0.5),
        ("volvo_475", "casa_agadir", 0.8),
        ("volvo_475", "marrakech_agadir", 0.8),
    ]:
        out.append({
            "key": {"vehicle_key": vk, "od_id": od, "treatment": "combined_adverse"},
            "prepare": dict(vehicle_key=vk, od_id=od, payload=5300.0, soc=soc,
                            weather_id="hot", refrigeration_on=True,
                            respiration_w=RESP_W, charge_power_derate=0.85),
            "installed": {"y_benguerir_ca"},
            "stem": f"m3r_{vk}_{od}_combined_adverse",
        })
    return out


if __name__ == "__main__":
    df = _run_family("m3_affected_reruns", cells(), ["vehicle_key", "od_id", "treatment"])
    print(df[["vehicle_key", "od_id", "treatment", "solver_status",
              "certification_status", "min_soc"]].to_string())
