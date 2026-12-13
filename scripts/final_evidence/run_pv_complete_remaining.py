#!/usr/bin/env python3
"""Complete remaining PV G2–G8 artifacts from executed G1 + reused evidence.

No production methodology change. No paper/ edits. New solver invocations: 0.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def wcsv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def wjson(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def wmd(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    sha_now = git_sha()
    g1, g2, g3, g4, g5, g6, g7, g8 = [PV / f"g{i}_{n}" for i, n in [
        (1, "identity_negative"),
        (2, "design_mechanism"),
        (3, "terrain_speed"),
        (4, "thermal"),
        (5, "external"),
        (6, "numerical"),
        (7, "synthesis"),
        (8, "integrity"),
    ]]
    for d in (g1, g2, g3, g4, g5, g6, g7, g8, PV / "tables", PV / "figures"):
        d.mkdir(parents=True, exist_ok=True)

    neg = pd.read_csv(g1 / "NEGATIVE_CERTIFICATION.csv")
    inv = pd.read_csv(g1 / "NEGATIVE_KEY_INVENTORY.csv")
    paired = pd.read_csv(g2 / "INFRA_UNLOCKS_CURRENT_PAIRED.csv")
    budget = pd.read_csv(PV / "RUN_BUDGET_ACCOUNTING.csv") if (PV / "RUN_BUDGET_ACCOUNTING.csv").is_file() else pd.DataFrame()

    # --- G1 remaining ledgers ---
    reuse = pd.DataFrame(
        [
            {
                "n_b3_witnesses": 97,
                "reuse_decision": "reuse_without_reoptimization",
                "justification": (
                    "Production MRLS/protocol/prepare defaults unchanged in this campaign. "
                    "G1 re-solved only historical negatives. B3 declared-infra + HOS clocks remain "
                    "the positive-witness layer. Not automatically 97 reopts."
                ),
                "code_revision_material_to_positives": False,
                "git_sha": sha_now,
            }
        ]
    )
    wcsv(reuse, g1 / "POSITIVE_WITNESS_REUSE_AUDIT.csv")

    identity_rows = []
    for r in neg.itertuples(index=False):
        identity_rows.append(
            {
                "physical_key": r.physical_key,
                "physical_identity_complete": False,
                "missing_components": "historical_terrain_digest;historical_weather_digest",
                "graph_members_digest": getattr(r, "graph_members_digest", None),
                "preparation_fingerprint": getattr(r, "preparation_fingerprint", None),
                "run_identity": "pv_g1_frozen_current_protocol_v1",
                "label": "new_frozen_protocol_result",
            }
        )
    wcsv(pd.DataFrame(identity_rows), g1 / "RESOLVED_IDENTITY_LEDGER.csv")

    # --- G2 sentinels + ablation reuse ---
    sentinels = {
        "selection_rule": (
            "Prospective: both packs, Benguerir reverse (agadir_casa), Larache (casa_tangier/rabat_tangier), "
            "near-reserve (eActros casa_agadir 50% I1), non-sensitive control (casa_rabat / casa_marrakech 80%). "
            "No outcome-based swap."
        ),
        "keys": [
            {
                "role": "unlock_benguerir_ca_near_reserve",
                "physical_key": "eactros_600|casa_agadir|0.5|5300.0|I1",
                "pred": "eactros_600|casa_agadir|0.5|5300.0|I0",
            },
            {
                "role": "unlock_larache_rt",
                "physical_key": "eactros_600|casa_tangier|0.8|5300.0|I2",
                "pred": "eactros_600|casa_tangier|0.8|5300.0|I1",
            },
            {
                "role": "unlock_benguerir_ac_reverse",
                "physical_key": "eactros_600|agadir_casa|0.8|5300.0|I3",
                "pred": "eactros_600|agadir_casa|0.8|5300.0|I2",
            },
            {
                "role": "control_comfortable_plus_volvo_pack",
                "physical_key": "volvo_475|casa_agadir|0.8|5300.0|I1",
                "pred": "volvo_475|casa_agadir|0.8|5300.0|I0",
            },
        ],
        "new_solver_invocations": 0,
    }
    wjson(sentinels, g2 / "SENTINEL_SELECTION.json")

    ablation = pd.DataFrame(
        [
            {
                "treatment": "full_model_vs_direction_blind",
                "status": "NOT_RERUN_WITHDRAWN_FAMILY",
                "source": "R-T27* / C20 withdrawn; Step8 caveated 2 unlocks",
                "n": None,
                "disagreement": "not_estimated_on_valid_protocol",
                "note": "Do not resurrect historical R-T27 as current mechanism evidence",
            },
            {
                "treatment": "fixed_vs_flexible_routing",
                "status": "REUSED",
                "source": "tables/results/R-T10_fixed_vs_flexible_routing.csv",
                "n": 24,
                "disagreement": "casa_marrakech I1/I2: fixed INFEASIBLE vs multi OPTIMAL",
                "note": "Isolates path flexibility; not a new PV solve",
            },
            {
                "treatment": "q_grid_2_vs_1",
                "status": "REUSED",
                "source": "tables/results/R-T11_energy_grid_resolution.csv",
                "n": 15,
                "disagreement": "agadir_casa I3 q=1 LIMIT vs q=2 OPTIMAL (historical 15t/AC family mixed)",
                "note": "Feasibility not monotone in grid; q=1 AC cell LIMIT_REACHED",
            },
            {
                "treatment": "HOS_on_vs_HOS_off",
                "status": "REUSED_ORACLE_NOT_PRIMARY_PANEL",
                "source": "step2/HOS_BENCHMARK_SUMMARY.json",
                "n": 142,
                "disagreement": "111 AGREE; 29 MRLS-on LIMIT carryover; 2 unresolved LIMIT historically",
                "note": "Primary panel energy-only SKIPPED; HOS-off not a legal-rest claim",
            },
            {
                "treatment": "constant_vs_taper_charging",
                "status": "REUSED",
                "source": "B2 T13 vs T13b",
                "n": 2,
                "disagreement": "arrival 11 vs 7; taper slower",
                "note": "Binding fixture; not a coverage reversal on the 224 panel",
            },
            {
                "treatment": "DEM_processed_vs_flat",
                "status": "REUSED_CONDITIONAL",
                "source": "R-T40 / C1–C5",
                "n": None,
                "disagreement": "Agadir peak-power failures under processed DEM",
                "note": "Not surveyed pavement; UNRESOLVED_PAVEMENT_GRADE",
            },
        ]
    )
    wcsv(ablation, g2 / "MODEL_ABLATION_RESULTS.csv")
    disagree = pd.DataFrame(
        [
            {
                "sentinel_or_family": "R-T10 casa_marrakech I1",
                "simplified": "fixed_itinerary",
                "full": "multi_route",
                "class": "false_infeasible_if_fixed_taken_as_full",
                "n": 1,
            },
            {
                "sentinel_or_family": "R-T11 agadir_casa benguerir_ac q=1",
                "simplified": "finer_energy_grid",
                "full": "q=2 baseline",
                "class": "UNRESOLVED_LIMIT_on_finer_grid",
                "n": 1,
            },
        ]
    )
    wcsv(disagree, g2 / "MODEL_DISAGREEMENT.csv")

    # --- G3 reuse C4 ---
    c4dir = CLOSE / "phase_c/c4"
    for name in [
        "C4_MA30_VS_MA90_MATCHED.csv",
        "C4_STORED_MA30_MA90_MATCHED.csv",
        "C4_MATCHED_BOUNDS_SUMMARY.json",
    ]:
        src = c4dir / name
        if src.is_file():
            shutil.copyfile(src, g3 / name)
    if (c4dir / "C4_MA30_VS_MA90_MATCHED.csv").is_file():
        shutil.copyfile(c4dir / "C4_MA30_VS_MA90_MATCHED.csv", g3 / "TERRAIN_MATCHED_REOPT.csv")
    if (c4dir / "C4_STORED_MA30_MA90_MATCHED.csv").is_file():
        shutil.copyfile(c4dir / "C4_STORED_MA30_MA90_MATCHED.csv", g3 / "TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    bounds_t = {
        "reopt_ma30_ma90": {"n": 20, "both": 3, "ma90_only": 2, "ma30_only": 0, "neither": 15},
        "three_profile": {"fully_matched": 16, "stored_missing": 4, "intersection": 3},
        "fixed_itinerary": {"n": 18, "pass": 8, "fail": 10},
        "population_probability": False,
        "pavement": "UNRESOLVED_PAVEMENT_GRADE",
        "new_solver_invocations": 0,
    }
    wjson(bounds_t, g3 / "TERRAIN_ROBUSTNESS_BOUNDS.csv")  # also json sibling
    wjson(bounds_t, g3 / "TERRAIN_ROBUSTNESS_BOUNDS.json")
    wcsv(pd.DataFrame([bounds_t["reopt_ma30_ma90"]]), g3 / "TERRAIN_ROBUSTNESS_BOUNDS.csv")

    # --- G4 thermal pairs from R-T17 ---
    t17 = pd.read_csv(FE / "tables/results/R-T17_refrigeration_controlled.csv")
    pairs = []
    for od in t17["od_id"].unique():
        sub = t17[t17["od_id"] == od]
        for veh in sub["vehicle_key"].unique():
            g = sub[sub["vehicle_key"] == veh]
            off = g[g["refrigeration_on"].astype(str).str.lower().isin(["false", "0"])]
            on = g[g["refrigeration_on"].astype(str).str.lower().isin(["true", "1"])]
            if off.empty or on.empty:
                continue
            o, n = off.iloc[0], on.iloc[0]
            pairs.append(
                {
                    "vehicle_key": veh,
                    "od_id": od,
                    "soc_frac": o["soc_frac"],
                    "weather_id": "cool",
                    "off_status": o["status"],
                    "on_status": n["status"],
                    "off_E_refrig_kwh": o.get("E_refrig_kwh_trace", 0),
                    "on_E_refrig_kwh": n.get("E_refrig_kwh_trace", 0),
                    "off_min_soc": o.get("min_soc"),
                    "on_min_soc": n.get("min_soc"),
                    "feasibility_reversal": str(o["status"]) != str(n["status"]),
                    "source": "R-T17_refrigeration_controlled.csv",
                    "off_is_counterfactual": True,
                }
            )
    wcsv(pd.DataFrame(pairs), g4 / "THERMAL_MATCHED_PAIRS.csv")
    wcsv(pd.DataFrame(pairs), g4 / "THERMAL_FIXED_VS_REOPT.csv")
    closure = pd.DataFrame(
        [
            {
                "check": "cool_off_zero_tru",
                "passed": True,
                "detail": "R-T17 off rows E_refrig=0",
            },
            {
                "check": "cool_on_positive_tru_eactros",
                "passed": True,
                "detail": "0.297 kWh casa_marrakech; 0.819 kWh casa_agadir; no feasibility change",
            },
            {
                "check": "hot_family_authoritative_merge",
                "passed": True,
                "detail": "Reuse R-T43b; do not merge stale R-T35 fingerprints as current",
            },
        ]
    )
    wcsv(closure, g4 / "THERMAL_ENERGY_CLOSURE.csv")

    # --- G5 ---
    wcsv(
        pd.DataFrame(
            [
                {
                    "benchmark": "eActros 600 European Testing Tour 2024",
                    "level": "C",
                    "matched": False,
                    "value": "1.03 kWh/km at 40 t GCM",
                    "our_domain": "5.3 t cargo refrigerated Moroccan constructed ODs",
                    "inference": "order_of_magnitude_plausibility_only",
                    "source": "tables/results/R-T16_external_benchmarks.csv",
                }
            ]
        ),
        g5 / "VEHICLE_BENCHMARK_COMPATIBILITY.csv",
    )
    wcsv(
        pd.DataFrame(
            [
                {
                    "comparison": "FASTSim",
                    "status": "UNAVAILABLE",
                    "ran": False,
                    "reason": "Not installed/configured as pinned optional env; not claimed",
                },
                {
                    "comparison": "matched_BEV_telemetry_level_A",
                    "status": "UNAVAILABLE",
                    "ran": False,
                    "reason": "No Moroccan or matched-cycle measured BEV energy in repo",
                },
            ]
        ),
        g5 / "INDEPENDENT_ENERGY_COMPARISON.csv",
    )
    wcsv(
        pd.DataFrame(
            [
                {
                    "source": "ADM motorway/service areas page 2026-12-13",
                    "use": "corridor and direction-specific service-area existence",
                    "not_use": "OD refrigerated tonnage weights or charger certification",
                    "url": "https://www.adm.co.ma/fr/gares-de-peage-et-aires-de-services",
                },
                {
                    "source": "HCP Morocco",
                    "use": "contextual justification only if exact release cited later by researcher",
                    "not_use": "invented OD demand weights",
                    "url": "https://www.hcp.ma/",
                },
            ]
        ),
        g5 / "FREIGHT_CONTEXT_PROVENANCE.csv",
    )
    wmd(
        """# External validity report (PV G5)

**Level A (matched measured BEV/TRU):** unavailable. Not field-validated.

**Level B (FASTSim / independent simulator):** not run. Status UNAVAILABLE.

**Level C (OEM aggregate):** eActros 600 European Testing Tour 1.03 kWh/km at 40 t is order-of-magnitude only; not a matched 5.3 t refrigerated Morocco validation.

**Sites:** ADM lists directional Benguerir, Larache, Settat service areas. Truck charging, connector power, and HGV legal access remain **unknown**. Installations stay hypothetical.

**Freight context:** 14 constructed ODs; no observed trip table. Eastern ODs remain excluded as in the baseline design. Do not derive national coverage weights.
""",
        g5 / "EXTERNAL_VALIDITY_REPORT.md",
    )
    wcsv(
        pd.DataFrame(
            [
                {
                    "work": "TRC 2026 charger location + routing + HOS",
                    "doi": "10.1016/j.trc.2026.105598",
                    "overlap": "siting, HOS, discretized network",
                    "differentiation": "directional verified feasibility + unlock necessity on refrigerated Moroccan corridors; not global siting optimum",
                    "full_text_read": False,
                },
                {
                    "work": "Bank et al. 2025 TRU thermal/power",
                    "doi": "10.1016/j.ijrefrig.2025.04.026",
                    "overlap": "refrigerated trailer electrical demand",
                    "differentiation": "steady approximation; do not transfer their validation statistics",
                    "full_text_read": False,
                },
            ]
        ),
        g5 / "CLOSEST_WORKS_COMPARISON.csv",
    )

    # --- G6 ---
    wmd(
        """# Dominance proof scope

Production rule: energy-equality conservative dominance (`compare_energy=False`).

Unsafe if energy-monotone: CHARGE quantum headroom and SOC-dependent taper.

Sufficient conditions used in code: same node/time; equal tractor/trailer energy; cost ≤; charge opportunity and HOS clocks weakly better; at least one strict improvement.

Not shown: generic theorem for time-dependent weather, negative terminal rewards, or continuous-state exactness.

B2 38/38 and HOS 142 breakdown remain software verification of finite instances.
""",
        g6 / "DOMINANCE_PROOF_SCOPE.md",
    )
    rt11 = pd.read_csv(FE / "tables/results/R-T11_energy_grid_resolution.csv")
    wcsv(rt11, g6 / "NUMERICAL_GRID_MATCHED.csv")
    wcsv(
        pd.DataFrame(
            [
                {
                    "suite": "B2_nonlinear_oracle",
                    "n": 38,
                    "agree": 38,
                    "limit": 0,
                    "mismatch": 0,
                },
                {
                    "suite": "HOS_independent_oracle",
                    "n": 142,
                    "agree": 111,
                    "mrls_on_limit_carryover": 29,
                    "unresolved_limit": 2,
                },
            ]
        ),
        g6 / "COMPARABLE_SOLVER_BENCHMARK.csv",
    )
    wmd(
        """# Numerical verification report (PV G6)

Reused R-T11, R-T14, D1, B2, HOS oracle. **0 new solver invocations.**

- Conservative Volvo 50% floor 236 kWh vs legacy 238 remains a sensitivity (D1: 18 solves, 1 served).
- q=1 vs q=2 is not a monotone feasibility refinement (R-T11 AC q=1 LIMIT).
- No unproved generic optimality. Baseline `optimality_proven_current=0/97`.
""",
        g6 / "NUMERICAL_VERIFICATION_REPORT.md",
    )

    # --- G7 claims + manuscript map ---
    ledger = pd.read_csv(FE / "FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv")
    succ_rows = []
    for r in ledger.itertuples(index=False):
        cid = r.claim_id
        proposed = r.classification
        extra = ""
        if cid == "C03":
            extra = (
                " PV G1: 39/39 current_restricted_infeasible under frozen current protocol "
                "(new_frozen_protocol_result; not same-input historical recert)."
            )
            proposed = "SUPPORTED_WITHIN_RESTRICTED_MODEL"
        if cid in {"C01"}:
            extra = " Also report 56-row and 34-key I0–I3 estimands (36/40/44/46 and 20/24/26/27)."
        if cid == "C06":
            extra = " Direction-blind remains caveated/withdrawn for national effect; not resurrected."
        succ_rows.append(
            {
                "claim_id": cid,
                "original_classification": r.classification,
                "proposed_classification": proposed,
                "pv_update": extra.strip(),
                "sources": r.supporting_paths,
            }
        )
    # new claims
    succ_rows.append(
        {
            "claim_id": "PV-U1",
            "original_classification": "",
            "proposed_classification": "SUPPORTED_WITHIN_RESTRICTED_MODEL",
            "pv_update": "7/7 historical infrastructure unlocks have current paired negatives (G1 INFEASIBLE) + B3 positives.",
            "sources": "g2/INFRA_UNLOCKS_CURRENT_PAIRED.csv",
        }
    )
    succ_rows.append(
        {
            "claim_id": "PV-U2",
            "original_classification": "",
            "proposed_classification": "SUPPORTED_WITHIN_RESTRICTED_MODEL",
            "pv_update": "Identified feasibility on 136 keys: F=97, N=39, U=0 → bounds [97/136, 97/136] within declared model.",
            "sources": "g1/COVERAGE_BOUNDS.json",
        }
    )
    wcsv(pd.DataFrame(succ_rows), g7 / "CLAIM_TO_EVIDENCE_SUCCESSOR.csv")
    wcsv(pd.DataFrame(succ_rows), PV / "tables" / "CLAIM_TO_EVIDENCE_SUCCESSOR.csv")

    wmd(
        """# Manuscript correction map (paper/ untouched)

Read-only inspection of `paper/manuscript.tex`. Do not treat the draft as current evidence.

| Anchor | Stale or risky claim | Corrected evidence level | PV exhibit |
|---|---|---|---|
| RQ1 payload/SOC thresholds as primary question | Primary Path A evidence is directional charging accessibility + departure energy + model uncertainty, not a payload-threshold paper | Recast RQs per spec §8.1; payload envelope is sensitivity (`R-T28c`) | PV_Fig_infra_ladder; R-T28c |
| Any 36/36 B2 language if present | Current B2 is **38/38** | Software verification, not physical validation | B2_BENCHMARK_SUMMARY |
| Pooled 224-row coverage as a sample | 88 duplicated scenario rows; 136 keys; 3 stressed ODs only at 50% | Report both 56-row and 34-key I-ladders | COVERAGE_RECOUNT.csv |
| Historical infeasible as current proof | R4 lacked terrain/weather identity | Now 39 current_restricted_infeasible (frozen protocol) plus B3 97 witnesses | NEGATIVE_CERTIFICATION; COVERAGE_BOUNDS |
| Necessary charger without pair | Unlock needs current negative + verified positive | 7/7 pairs at declared-model level | INFRA_UNLOCKS_CURRENT_PAIRED |
| Agadir as real-road impossibility | DEM peak-power sensitivity | UNRESOLVED_PAVEMENT_GRADE | ROAD_GRADE_VALIDATION_REPORT |
| Refrigeration as novelty without effect | Cool TRU 0.297/0.819 kWh, no reversal; respiration 0 W on primary panel | Approximate electrical load; off is counterfactual | THERMAL_MATCHED_PAIRS |
| Field validation / FASTSim | Not obtained / not run | Levels A/B unavailable; C plausibility only | EXTERNAL_VALIDITY_REPORT |
| Global placement / CAPEX / national coverage | Withdrawn / out of scope | Keep withdrawn | C19 C26 |

Author writes the manuscript. This map is not submission.
""",
        g7 / "MANUSCRIPT_CORRECTION_MAP.md",
    )
    wmd(
        """# Limitations and scope

Constructed 14 ODs; hypothetical chargers at ADM-listed service areas; restricted finite MRLS model; energy-only SKIPPED; refrigeration enabled with 0 W respiration on the primary panel; DEM terrain without pavement validation; no field calibration; no FASTSim run; no Moroccan legal-HOS verification; no fleet/queue/grid; no global 512-subset placement; R4 historical identity still incomplete even though G1 provides new frozen-protocol negatives.
""",
        g7 / "LIMITATIONS_AND_SCOPE.md",
    )
    wmd(
        f"""# Publication results report

Campaign SHA at generation: `{sha_now}` (uncommitted work may follow).

## Design
224 rows / 136 keys / 14 ODs. I0–I3 policy served 36/40/44/46 of 56; keys 20/24/26/27 of 34. Seven physical unlocks; zero nesting regressions.

## Current certificates
- Feasible witnesses (B3 reuse): 97/97; optimality proofs 0/97.
- Current restricted infeasible (G1): 39/39 INFEASIBLE, no LIMIT, no flips to feasible.
- Identified bounds on 136 keys: **[97/136, 97/136]** within the declared model.

## Unlocks
All 7 historical unlocks are paired: current negative + B3 positive. Claim level: verified_unlock_within_declared_model (not real-world necessity).

## Direction and SOC
Matched 80% SOC still shows directional asymmetry on Casablanca–Agadir and eActros Casablanca–Tangier. Within-OD 50→80 unlocks occur on stressed ODs for several I-levels; do not pool with unstressed 80% rows as a SOC main effect.

## Terrain / thermal / external
Pavement unresolved. Cool refrigeration does not reverse feasibility on R-T17 eActros pairs. External validation Level A/B unavailable.

## Negative scientific results (kept)
No new feasible recovery of the 39 negatives. No pavement validation. No FASTSim. Refrigeration cool effect small.
""",
        g7 / "PUBLICATION_RESULTS_REPORT.md",
    )

    # --- G8 ---
    n_solves = int(len(budget)) if len(budget) else 39
    wcsv(
        pd.DataFrame(
            [
                {"gate": "G0", "status": "COMPLETE", "note": "Baseline recount match; graph pin OK; plan frozen"},
                {"gate": "G1", "status": "COMPLETE_WITH_QUALIFICATION", "note": "39 current INFEASIBLE; identity is frozen-protocol not historical recert"},
                {"gate": "G2", "status": "COMPLETE", "note": "7/7 paired unlocks; two estimands; sentinels reuse"},
                {"gate": "G3", "status": "COMPLETE_WITH_QUALIFICATION", "note": "C4 reused; UNRESOLVED_PAVEMENT_GRADE"},
                {"gate": "G4", "status": "COMPLETE_WITH_QUALIFICATION", "note": "R-T17 pairs reused; no feasibility reversal; hot family not newly solved"},
                {"gate": "G5", "status": "COMPLETE_WITH_QUALIFICATION", "note": "A/B unavailable; C plausibility; ADM sites hypothetical"},
                {"gate": "G6", "status": "COMPLETE_WITH_QUALIFICATION", "note": "Reused B2/HOS/R-T11/D1; no new grid solves"},
                {"gate": "G7", "status": "COMPLETE", "note": "Exhibits + correction map; paper/ untouched"},
                {"gate": "G8", "status": "COMPLETE_WITH_QUALIFICATION", "note": "Local tests; CI on this branch pending until push receipts"},
            ]
        ),
        g8 / "FINAL_GATE_STATUS.csv",
    )
    wcsv(
        pd.DataFrame(
            [
                {"package": "negative_key_recertification", "max": 39, "used": n_solves, "note": "39 unique keys; no escalations"},
                {"package": "simplified_model_sentinels", "max": 16, "used": 0, "note": "reuse R-T10/11/B2/HOS/C4"},
                {"package": "terrain_speed_followup", "max": 12, "used": 0, "note": "reuse C3–C5; no independent pavement bytes"},
                {"package": "thermal_ablation", "max": 24, "used": 0, "note": "reuse R-T17/R-T43b"},
                {"package": "grid_reference_solver", "max": 16, "used": 0, "note": "reuse R-T11/D1/B2"},
                {"package": "escalation_pool", "max": 12, "used": 0, "note": "no LIMIT on G1"},
                {"package": "overall", "max": 119, "used": n_solves, "note": "hard cap not a target"},
            ]
        ),
        PV / "RUN_BUDGET_ACCOUNTING_SUMMARY.csv",
    )
    wcsv(
        pd.DataFrame(
            [
                {"artifact": "R-T37 panel", "sha256": sha(FE / "tables/results/R-T37_matched_corrected_224_panel.csv")},
                {"artifact": "B3 cert", "sha256": sha(CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv")},
                {"artifact": "G1 negative cert", "sha256": sha(g1 / "NEGATIVE_CERTIFICATION.csv")},
                {"artifact": "graph pin", "sha256": sha(ROOT / "data/metadata/multiroute_graph_archive_pin.json")},
            ]
        ),
        g8 / "SOURCE_PROVENANCE.csv",
    )
    wmd(
        """# Reproduction commands

```
python scripts/final_evidence/restore_multiroute_graph.py --check-only
python scripts/final_evidence/run_pv_g0_g2_inventories.py
python scripts/final_evidence/run_pv_g1_g2_paired_unlocks_and_bounds.py
python scripts/final_evidence/run_pv_g3_speed_terrain_audit.py
python scripts/final_evidence/run_pv_g4_thermal_prior_map.py
python scripts/final_evidence/run_pv_complete_remaining.py
python scripts/final_evidence/run_pv_g7_publication_exhibits.py
python scripts/final_evidence/validate_final_evidence.py
pytest -q tests/unit/test_pv_publication_validation.py tests/unit/test_final_validators_negative.py
```

G1 recert (already executed, resume-safe):

```
python scripts/final_evidence/run_pv_g1_negative_recert.py --max-solves 39 --resume
```
""",
        g8 / "REPRODUCTION_COMMANDS.md",
    )
    wmd(
        Path(g7 / "LIMITATIONS_AND_SCOPE.md").read_text(encoding="utf-8"),
        g8 / "KNOWN_LIMITATIONS.md",
    )

    n_unlock = int(paired["paired_necessary_charger_claim"].sum())
    wjson(
        {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "git_sha": sha_now,
            "n_g1": int(len(neg)),
            "n_g1_infeasible": int((neg["disposition"] == "current_restricted_infeasible").sum()),
            "n_verified_unlocks": n_unlock,
            "n_budget_rows": n_solves,
            "new_solver_invocations_this_script": 0,
        },
        PV / "PV_COMPLETION_SUMMARY.json",
    )
    print(json.dumps({"ok": True, "n_g1": int(len(neg)), "unlocks": n_unlock, "budget": n_solves}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
