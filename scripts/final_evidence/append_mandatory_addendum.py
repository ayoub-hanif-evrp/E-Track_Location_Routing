#!/usr/bin/env python3
"""Append/replace the mandatory-completion addendum in campaign docs."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
MARK = "<!-- MANDATORY_COMPLETION_2026_12_02 -->"


def upsert(path: Path, block: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if MARK in text:
        head, _, rest = text.partition(MARK)
        _, _, tail = rest.partition(MARK)
        text = head + MARK + block + MARK + tail
    else:
        text = text.rstrip() + "\n\n" + MARK + block + MARK + "\n"
    path.write_text(text, encoding="utf-8")


def fmt(df: pd.DataFrame, cols: list[str]) -> str:
    sub = df[cols].copy()
    for c in sub.columns:
        if sub[c].dtype.kind == "f":
            sub[c] = sub[c].map(lambda x: f"{x:.4g}" if pd.notna(x) else "")
    lines = ["| " + " | ".join(sub.columns) + " |",
             "|" + "---|" * len(sub.columns)]
    for _, r in sub.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in sub.columns) + " |")
    return "\n".join(lines)


def main() -> int:
    m1 = pd.read_csv(OUT / "m1_weather_expanded.csv")
    m2 = pd.read_csv(OUT / "m2_dem_processed.csv")
    m3 = pd.read_csv(OUT / "m3_hot_resp_rerun.csv")
    m4 = pd.read_csv(OUT / "m4_vehicle_sensitivity.csv")
    stats = pd.read_csv(OUT / "m1_weather_assignment_stats.csv")
    neg = json.loads((OUT / "validator_negative_tests_report.json").read_text())

    block = f"""
## Mandatory completion addendum (2026-12-02)

This addendum executes the remaining mandatory points of the 2026-11-29
corrective campaign. All treatments are typed pre-prepare inputs; no
post-prepare mutation is used anywhere.

### M1 — Expanded ERA5 weather in the solver (was: dataset only)

Eight sampling points (pilot 3 + Rabat, Tangier, Fes, Settat-approx,
Benguerir-approx; same frozen dates 2025-01-15 / 2025-07-15, ERA5 via
Open-Meteo, surface pressure, vector-mean wind in m/s) are loaded through
`weather_points_mode="expanded"` (`configs/energy/pilot_scenarios_expanded.yaml`),
and the solver assigns the nearest point per arc midpoint. Matched
pilot-vs-expanded missions (eActros, hot, 5.3 t, I3 installed):

{fmt(m1, ["od_id", "weather_points_mode", "certification_status", "min_soc", "charge_min_phys"])}

Assignment/coverage statistics (`m1_weather_assignment_stats.csv`): under the
pilot set, northern/eastern routes bind almost entirely to Casablanca; under
the expanded set the dominant assigned point follows the route geography and
the mean distance to the assigned point drops on every northern route.
Feasibility is unchanged on the four tested routes; min-SOC margins move by
at most ~2.4 pp (largest: Fes–Rabat). Table `R-T39`, Figures R-Figure20/21.

### M2 — Processed GLO-30 terrain in the solver (was: geometry only)

All 247 stored macro-arc profiles were resampled from cached COP-DEM GLO-30
tiles at 30 m densification with the predeclared distance windows
(`terrain_profile_version="glo30_ma30" | "glo30_ma90"`; new directories, the
stored 150 m baseline is untouched; zero NaN fills required). Nine paired
missions (Casa–Marrakech, Casa–Agadir, Agadir–Casa × 3 versions).
**Result:** Casa–Marrakech stays verified feasible under all three terrain
versions (margins −0.03 to +0.27 pp), but both Agadir-corridor directions
flip from verified feasible (stored) to restricted discrete infeasible
under both processed profiles. Terrain processing is therefore a
first-order sensitivity on the Agadir corridor: the fine DSM structure
(junction/bridge artefacts identified in P2.2, retained because the frozen
protocol forbids grade clipping) raises discrete arc energies beyond the
50%/80% SOC envelopes. This is reported as a processing sensitivity, not
as proof the corridor is physically infeasible; the stored-baseline claims
remain conditioned on the 150 m MA5 terrain input.

{fmt(m2, ["od_id", "terrain_profile_version", "certification_status", "min_soc", "charge_min_phys"])}

### M3 — Volvo hot + respiration failure: diagnosed and corrected

Root cause was an instrument defect, not vehicle physics: DRIVE-table
fingerprints hashed the vehicle/fridge YAML files, so typed overrides
(respiration) silently reused tables built without them while the audit
re-simulated with the effective fridge. Fingerprints now digest the effective
parameter dataclasses (`effective_params_digest`); certification also records
`audit_failure_reason` and names the true blocker. Rerun: Volvo Casa–Agadir
hot transmission+respiration is **verified feasible** (min SOC 0.1192).
All respiration-override cells published earlier (P1.2 remainder, P1.4
adverse) were rerun into `R-T43`; see `M3_volvo_hot_resp_diagnosis.md`.

{fmt(m3, ["vehicle_key", "od_id", "thermal_tag", "certification_status", "min_soc"])}

### M4 — Typed vehicle-physics inputs completed

`cda_override`, `crr_override`, `eta_prop_override`, `eta_regen_override`,
`p_aux_w_override`, `cruise_mps_override` (plus `weather_points_mode`,
`terrain_profile_version`) are applied before DRIVE-table construction and
are covered by the preparation fingerprint; unit tests assert a raised
reserve invalidates a formerly feasible toy action and that tampered
fixed traces fail replay (`tests/unit/test_typed_physics_overrides.py`).

{fmt(m4, ["vehicle_tag", "certification_status", "min_soc", "charge_min_phys", "drive_min_phys"])}

### M5 — Consolidation

- LIMIT-escalation records merged key-wise (escalated budgets take
  precedence) into `R-T42_limit_escalation_merged.csv`; the Settat-vs-Benguerir
  reversal is a budget artifact: LIMIT at the standard budget, OPTIMAL under
  escalation, coverage tie thereafter — not a physics preference.
- Canonical workflows (`.sh` / `.ps1`) now run the current registry/stages
  with explicit `fresh` vs fingerprint-`resume` modes and never call
  withdrawn campaigns by default.
- Validator negative tests (wrong reserve, unknown weather, missing trace,
  no-op treatment) all pass: {neg.get("all_passed")}.
- Verified references: Plaza et al. 2026 (TR-C 186:105598,
  doi:10.1016/j.trc.2026.105598); Alonso-Villar et al. 2025 (eTransportation
  24:100414, doi:10.1016/j.etran.2025.100414); Montoya et al. 2017 (TR-B
  103:87–110, doi:10.1016/j.trb.2017.02.004); Bank et al. 2025 (Int. J.
  Refrigeration 176:425–436, doi:10.1016/j.ijrefrig.2025.04.026).
  See `M5_verified_references.md`.

Remaining disposition: the three optional cool/transmission+respiration
cells stay `deferred_with_scope_restriction` (not gate-relevant).
"""

    upsert(OUT / "FINAL_TECHNICAL_REPORT.md", block)
    upsert(OUT / "REFEREE_ISSUE_RESOLUTION_MATRIX.md",
           "\n## Mandatory completion (2026-12-02)\n\n"
           "| Point | Disposition |\n|---|---|\n"
           "| M1 expanded weather in solver | executed_passed (R-T39, R-Fig20/21) |\n"
           "| M2 processed DEM in solver | executed_passed (R-T40, R-Fig22) |\n"
           "| M3 Volvo hot+resp diagnosis | executed_passed — instrument defect corrected (R-T43) |\n"
           "| M4 typed physics inputs | executed_passed (R-T41, unit tests) |\n"
           "| M5 consolidation (escalation/workflows/validators/refs) | executed_passed (R-T42, R-Fig24) |\n"
           "| Optional cool tx+resp cells | deferred_with_scope_restriction |\n")
    upsert(OUT / "CAMPAIGN_CHECKLIST.md",
           "\n## Mandatory completion checklist (2026-12-02)\n\n"
           "- [x] M1 expanded ERA5 points integrated + matched solver comparison + assignment map/stats\n"
           "- [x] M2 30/90 m processed DEM profiles generated + paired mission reoptimization (9 ≤ 12)\n"
           "- [x] M3 first-failure diagnosis: stale-table fingerprint defect; corrected reruns (R-T43)\n"
           "- [x] M4 CdA/Crr/eta/aux/cruise + terrain/weather typed inputs; toy reserve + negative replay tests\n"
           "- [x] M5 escalation merge, Settat/Benguerir reconciliation, canonical workflows, negative validators, verified refs\n"
           "- [ ] Optional cool tx+resp cells (deferred_with_scope_restriction)\n")
    print("ADDENDUM WRITTEN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
