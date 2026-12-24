#!/usr/bin/env python3
"""Audit saved payload, vehicle and thermal prior-study tables without rewriting them."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json

import pandas as pd

from astra_review.bootstrap import ensure_paths

ensure_paths()

from morocco_etruck.energy.traction import GEOMETRY_LEGACY_ASIN_HORIZONTAL
from astra_review.paths import ART, FE


def main() -> int:
    out = ART / "phase3" / "prior_studies"
    out.mkdir(parents=True, exist_ok=True)
    payload = pd.read_csv(FE / "tables/results/R-T28c_authoritative_payload_envelope.csv")
    vehicle = pd.read_csv(FE / "tables/results/R-T41_vehicle_physics_sensitivity.csv")
    thermal = pd.read_csv(FE / "tables/results/R-T43b_merged_thermal_adverse_step8.csv")
    served = int(payload.operationally_served.astype(str).str.lower().isin(["true", "1"]).sum())
    limit = payload[
        payload.status.astype(str).str.contains("LIMIT|TIMEOUT", case=False)
        | payload.solver_status.astype(str).str.contains("LIMIT|TIMEOUT", case=False)
    ]
    report = {
        "payload_cells": int(len(payload)),
        "payload_served": served,
        "payload_not_served": int(len(payload) - served),
        "payload_historical_limit_rows": int(len(limit)),
        "payload_payloads_kg": sorted({float(x) for x in payload.payload_kg}),
        "production_grade_geometry": GEOMETRY_LEGACY_ASIN_HORIZONTAL,
        "reevaluation": (
            "Primary drive geometry remains the legacy horizontal-asin path and the live "
            "peak-adaptive speed policy. Saved payload cells were not rerun because the "
            "production physics used by those cells was retained."
        ),
        "vehicle_rows": int(len(vehicle)),
        "thermal_rows": int(len(thermal)),
        "no_continuous_payload_frontier": True,
    }
    payload.to_csv(out / "R-T28c_authoritative_payload_envelope_audit.csv", index=False)
    (out / "prior_study_audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["payload_cells"] == 64 and report["payload_served"] == 15 else 2


if __name__ == "__main__":
    raise SystemExit(main())
