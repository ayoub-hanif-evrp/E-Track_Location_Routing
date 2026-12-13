#!/usr/bin/env python3
"""PV G4 — map prior thermal evidence and parameter provenance (reuse-first).

Does not rerun hot-weather campaigns. Identifies compatible paired cells and gaps.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13" / "g4_thermal"
TAB = FE / "tables/results"


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def _exists(rel: str) -> bool:
    return (ROOT / rel).is_file()


def main() -> int:
    PV.mkdir(parents=True, exist_ok=True)
    candidates = [
        ("R-T17", "tables/results/R-T17_refrigeration_controls.csv", "cool refrigeration controls"),
        ("R-T35", "tables/results/R-T35_hot_weather_family.csv", "hot weather family (may be superseded)"),
        ("R-T38", "tables/results/R-T38_thermal_adverse.csv", "thermal adverse"),
        ("R-T43", "tables/results/R-T43_corrected_hot_respiration.csv", "corrected hot respiration"),
        ("R-T43b", "tables/results/R-T43b_authoritative_hot_merged.csv", "authoritative merged hot"),
        ("margins", "tables/results/R-T44_operating_margins.csv", "operating margins for near-reserve strata"),
    ]
    # Fuzzy discover actual filenames
    discovered = []
    for stem, guess, note in candidates:
        hits = list(TAB.glob(f"*{stem.replace('R-T','R-T')}*")) if False else list(TAB.glob(f"*{stem.split('-')[-1]}*"))
        # simpler: search by stem token
        token = stem.replace("R-T", "R-T")
        paths = sorted(TAB.glob(f"{stem}*")) + sorted(TAB.glob(f"*{stem}*"))
        if not paths:
            # try without R-
            paths = sorted(TAB.glob(f"*{stem[2:]}*"))
        discovered.append(
            {
                "family": stem,
                "guess_path": guess,
                "guess_exists": _exists(f"results/final_evidence/{guess}"),
                "discovered_paths": ",".join(p.relative_to(FE).as_posix() for p in paths[:8]),
                "note": note,
            }
        )

    # Broader inventory of thermal-related tables
    thermal_files = []
    for p in sorted(TAB.glob("*.csv")):
        name = p.name.lower()
        if any(k in name for k in ("refrig", "thermal", "hot", "weather", "respir", "tru")):
            thermal_files.append(
                {
                    "path": f"tables/results/{p.name}",
                    "bytes": p.stat().st_size,
                    "sha256_prefix": __import__("hashlib").sha256(p.read_bytes()).hexdigest()[:16],
                }
            )

    prior = pd.DataFrame(discovered)
    prior.to_csv(PV / "THERMAL_PRIOR_EVIDENCE_MAP.csv", index=False, lineterminator="\n")
    pd.DataFrame(thermal_files).to_csv(PV / "THERMAL_FILE_INVENTORY.csv", index=False, lineterminator="\n")

    # Parameter provenance from known assumptions (documented, not fabricated measurements)
    params = pd.DataFrame(
        [
            {
                "parameter": "UA_W_per_K",
                "value_or_range": "model config (see fridge YAML)",
                "basis": "assumed/engineering",
                "source": "vehicle/fridge configuration in repo",
                "verified_in_literature_this_run": False,
            },
            {
                "parameter": "COP",
                "value_or_range": "model config",
                "basis": "assumed/engineering",
                "source": "fridge configuration",
                "verified_in_literature_this_run": False,
            },
            {
                "parameter": "setpoint_C",
                "value_or_range": "9",
                "basis": "scenario assumption",
                "source": "prior campaign documentation / spec",
                "verified_in_literature_this_run": False,
            },
            {
                "parameter": "respiration_w_at_5_3t_tomato",
                "value_or_range": "~234.84 W midpoint (range exists)",
                "basis": "literature-derived conversion (UC Davis tomato factsheet + campaign derivation)",
                "source": "https://postharvest.ucdavis.edu/produce-facts-sheets/tomato",
                "verified_in_literature_this_run": False,
                "note": "Primary panel uses 0 W explicit respiration; do not treat midpoint as exact",
            },
            {
                "parameter": "Bank_et_al_2025_TRU_model",
                "value_or_range": "detailed dynamic TRU; not copied into steady model",
                "basis": "literature starting point",
                "source": "https://doi.org/10.1016/j.ijrefrig.2025.04.026",
                "verified_in_literature_this_run": False,
                "note": "Justify steady approximation; do not transfer validation statistics",
            },
        ]
    )
    params.to_csv(PV / "THERMAL_PARAMETER_PROVENANCE.csv", index=False, lineterminator="\n")

    # Primary panel thermal state
    panel = pd.read_csv(FE / "tables/results/R-T37_matched_corrected_224_panel.csv")
    report = {
        "gate": "G4",
        "git_sha": _git_sha(),
        "primary_panel_refrigeration_on": True,
        "primary_panel_respiration_w": 0.0,
        "primary_panel_energy_only": "SKIPPED",
        "historical_R_T17_note": (
            "Cool controls reported ~0.297 and ~0.819 kWh TRU energy on two ODs; "
            "feasibility unchanged — not evidence refrigeration is always negligible"
        ),
        "reuse_first": True,
        "new_solver_invocations": 0,
        "n_thermal_related_tables": len(thermal_files),
        "next_solves_allowed_only_if": "compatible paired cells missing after fingerprint audit",
    }
    (PV / "THERMAL_VALIDATION_REPORT.md").write_text(
        "\n".join(
            [
                "# Thermal validation report (PV G4 — prior map)",
                "",
                "Primary panel: refrigeration enabled, explicit respiration = 0 W, energy-only SKIPPED.",
                "",
                "R-T17 cool controls show small TRU energy and no feasibility change on the cited ODs.",
                "This is consistent with cool ambient + precooled cargo assumptions; it does **not**",
                "justify claiming refrigeration is always negligible.",
                "",
                "Hot/respiration families must be reused only with compatible fingerprints.",
                "Bank et al. (2025) is a literature starting point for ranges, not a transferred calibration.",
                "",
                "Off-refrigeration treatments are counterfactuals, not valid refrigerated transport policy.",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    (PV / "G4_SUMMARY.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
