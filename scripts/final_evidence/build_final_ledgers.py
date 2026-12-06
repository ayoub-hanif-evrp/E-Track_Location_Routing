#!/usr/bin/env python3
"""Build the Step-10 canonical registry and final ledgers.

Outputs (all under results/final_evidence/):
  FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json   machine-readable registry (hash = committed blob)
  FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv         central findings, classification, scope
  FINAL_REFEREE_RESOLUTION_MATRIX.csv        requirement matrix with final dispositions

Headline numbers are recomputed from source tables and asserted against the frozen values
recorded in the Step 1-9 checkpoints, so a stale or edited source fails the build.
The prose documents (FINAL_RESEARCH_EVIDENCE_INDEX.md, FINAL_TECHNICAL_VALIDATION_REPORT.md)
are written by hand and cite these files.

Run after the tooling commit (hashes are read from HEAD):
    python scripts/final_evidence/build_final_ledgers.py
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
FE = "results/final_evidence"
T = f"{FE}/tables/results"
S = f"{FE}/experiments/referee_2026_12_03_stepwise"
E11 = f"{FE}/experiments/referee_2026_11_29"
PANEL = f"{T}/R-T37_matched_corrected_224_panel.csv"
MARGINS = f"{T}/R-T44_operating_margins.csv"
CERT = f"{S}/step8/STEP8_SERVED_KEY_CERTIFICATION.csv"
INFEAS = f"{S}/step8/STEP8_INFEASIBLE_RECERT.csv"
REVIEW = f"{S}/REVIEW_REQUIREMENTS_MATRIX.csv"
REG_OUT = ROOT / FE / "FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json"
LEDGER_OUT = ROOT / FE / "FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv"
MATRIX_OUT = ROOT / FE / "FINAL_REFEREE_RESOLUTION_MATRIX.csv"

KEY = ["vehicle_key", "od_id", "soc_frac", "payload_kg", "infra_config_id"]


# --------------------------------------------------------------------------- git helpers
def _git(*args: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True).stdout


def head_blob(rel: str) -> tuple[int, str]:
    """(bytes, sha256) of the committed blob at HEAD; a directory gives its git tree hash."""
    try:
        data = _git("cat-file", "blob", f"HEAD:{rel}")
        return len(data), hashlib.sha256(data).hexdigest()
    except subprocess.CalledProcessError:
        tree = _git("rev-parse", f"HEAD:{rel}").decode().strip()
        return 0, f"git-tree:{tree}"


def entry_paths(paths: list[str]) -> list[dict]:
    out = []
    for p in paths:
        size, digest = head_blob(p)
        out.append({"path": p, "bytes": size, "sha256_or_tree": digest})
    return out


# --------------------------------------------------------------------------- recomputed facts
def load_facts() -> dict:
    panel = pd.read_csv(ROOT / PANEL)
    served = panel[panel["operationally_served"].astype(str).str.lower().isin(["true", "1"])]
    facts = {
        "rows": len(panel),
        "od_ids": panel["od_id"].nunique(),
        "keys": panel.drop_duplicates(KEY).shape[0],
        "served_rows": len(served),
        "served_keys": served.drop_duplicates(KEY).shape[0],
        "infeasible_rows": int((~panel["operationally_served"].astype(str).str.lower().isin(["true", "1"])).sum()),
    }
    facts["infeasible_keys"] = (
        panel[~panel["operationally_served"].astype(str).str.lower().isin(["true", "1"])]
        .drop_duplicates(KEY)
        .shape[0]
    )
    cov = served.groupby(["vehicle_key", "soc_scenario", "infra_config_id"])["od_id"].nunique()
    facts["coverage"] = cov.unstack("infra_config_id")

    m = pd.read_csv(ROOT / MARGINS)
    ms = m[m["operationally_served"].astype(str).str.lower().isin(["true", "1"])]
    uniq = ms.drop_duplicates(KEY)
    pp = uniq["reserve_margin_pp"].astype(float)
    facts["margin_unique_served"] = len(uniq)
    facts["margin_lt2"] = int((pp < 2).sum())
    facts["margin_2_5"] = int(((pp >= 2) & (pp < 5)).sum())
    facts["margin_ge5"] = int((pp >= 5).sum())

    cert = pd.read_csv(ROOT / CERT)
    facts["cert_pass"] = int(cert["cert_pass"].astype(str).str.lower().isin(["true", "1"]).sum())
    facts["cert_rows"] = len(cert)
    infe = pd.read_csv(ROOT / INFEAS)
    facts["infeas_recert_rows"] = len(infe)
    facts["infeas_recert_status"] = infe["status"].value_counts().to_dict()
    return facts


def assert_facts(f: dict) -> None:
    expect = {
        "rows": 224,
        "keys": 136,
        "served_rows": 166,
        "served_keys": 97,
        "infeasible_rows": 58,
        "infeasible_keys": 39,
        "margin_unique_served": 97,
        "margin_lt2": 10,
        "margin_2_5": 11,
        "margin_ge5": 76,
        "cert_pass": 97,
        "cert_rows": 97,
        "infeas_recert_rows": 39,
    }
    bad = {k: (f[k], v) for k, v in expect.items() if f[k] != v}
    if bad:
        raise SystemExit(f"FACT MISMATCH (computed, expected): {bad}")
    if f["infeas_recert_status"] != {"INFEASIBLE": 39}:
        raise SystemExit(f"INFEASIBLE RECERT STATUS UNEXPECTED: {f['infeas_recert_status']}")


def coverage_text(f: dict) -> str:
    cov = f["coverage"]
    parts = []
    for (veh, scen), row in cov.iterrows():
        vals = "/".join(str(int(row[c])) for c in sorted(cov.columns))
        parts.append(f"{veh} {scen}: {vals}")
    return "; ".join(parts)


# --------------------------------------------------------------------------- registry
def build_registry() -> dict:
    E = {
        "primary_panel_224": dict(
            role="primary", status="active",
            paths=[PANEL, f"{S}/step4/R-T37_energy_semantics_migrated.csv"],
            protocol="ts=2 min; q=2; 5.3 t payload; cool weather; stored terrain; 10% reserve; taper on; "
                     "refrigeration on; 300 s / 1,000,000 expansions standard, <=1 escalation 600 s / 5e6",
            sources=["EXP-S1-01", "EXP-S8-02"],
            replaces="matched_corrected_224 (authoritative_pending, 2026-11-29 registry)",
            replaced_by=None,
            claim_scope="14 constructed equally weighted OD scenarios x 2 vehicles x 2 SOC scenarios x I0-I3 "
                        "infrastructure ladder; not representative freight flows; hypothetical sites",
            reason="Recount reproduces 224/136/166/97/58/39 (V01); served flags, traces and nesting verified "
                   "(V02-V07, V12); Step-8 certification 97/97; energy semantics migration in step4 overlay. "
                   "Release status conditional: no remote CI and no Linux checkout run (see S10-05).",
            prior_status="authoritative_pending -> resolved to active (scientific gates) with release_conditional",
        ),
        "served_certification_step8": dict(
            role="primary", status="active",
            paths=[CERT, f"{S}/step8/STEP8_CERTIFY_SUMMARY.json", f"{S}/step8/STEP8_NESTING_REGRESSIONS.csv"],
            protocol="as primary_panel_224", sources=["EXP-S8-02"], replaces=None, replaced_by=None,
            claim_scope="97 distinct served physical keys", reason="97/97 cert_pass; 0 nesting regressions",
        ),
        "infeasible_recert_step8": dict(
            role="negative_result_retained", status="active",
            paths=[INFEAS, f"{S}/step8/STEP8_INFEASIBLE_REOPT_INVENTORY.csv"],
            protocol="as primary_panel_224; conservative dominance; <=1 escalation",
            sources=["EXP-S8-02"], replaces=None, replaced_by=None,
            claim_scope="39 distinct INFEASIBLE keys under the restricted discrete action set",
            reason="39/39 remain restricted_discrete_infeasible; not a physical proof of impossibility",
        ),
        "coverage_historical_ts5": dict(
            role="historical", status="historical",
            paths=[f"{T}/R-T02_infrastructure_coverage.csv"],
            protocol="ts=5 min historical", sources=[], replaces=None, replaced_by="primary_panel_224",
            claim_scope="historical 5-minute protocol coverage",
            reason="Preserved; superseded for claims by the 2-minute primary panel",
        ),
        "diagnostic_matched_subset_r31": dict(
            role="diagnostic", status="diagnostic",
            paths=[f"{T}/R-T31_matched_corrected_primary_subset.csv"],
            protocol="pilot subset", sources=[], replaces=None, replaced_by="primary_panel_224",
            claim_scope="pilot subset only", reason="diagnostic_not_replacement_for_224",
        ),
        "volvo_settat_benguerir_matched_step8": dict(
            role="comparison", status="conditional",
            paths=[f"{T}/R-T02b_volvo_settat_vs_benguerir_matched_step8.csv",
                   f"{T}/R-T02b_volvo_settat_vs_benguerir_paired_deltas_step8.csv",
                   f"{S}/step8/STEP8_VOLVO_MATCHED_REPORT.json"],
            protocol="ts=2; Volvo 475 kWh; 2 hypothetical sites; standard + <=1 escalation",
            sources=["EXP-S8-01"], replaces="volvo 5-min summary", replaced_by=None,
            claim_scope="14 ODs, 18 jointly served pairs; stressed Benguerir 8 vs Settat 9; common80 Benguerir 11 vs Settat 10",
            reason="Paired deltas only on jointly served pairs; small paired sample; sites hypothetical",
        ),
        "volvo_settat_benguerir_5min_historical": dict(
            role="historical", status="historical",
            paths=[f"{T}/R-T02_volvo_settat_vs_benguerir_summary.csv"],
            protocol="ts=5 min historical", sources=[], replaces=None,
            replaced_by="volvo_settat_benguerir_matched_step8",
            claim_scope="historical 5-minute summary (common80 10 vs 9)",
            reason="Differs from corrected 2-minute matched comparison (11 vs 10); both retained",
        ),
        "agadir_terrain_reversal_step5": dict(
            role="mechanism", status="conditional",
            paths=[f"{S}/step5/AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json",
                   f"{S}/step5/AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json",
                   f"{S}/step5/AGADIR_TERRAIN_FAILING_ARC_MACRO_TERRAIN_STATS.json"],
            protocol="fixed-itinerary replays under stored, MA30 and MA90 terrain; bounded speed-policy diagnostics",
            sources=["EXP-S5-01", "EXP-S5-02"], replaces=None, replaced_by=None,
            claim_scope="casa_agadir and agadir_casa; control casa_marrakech",
            reason="peak_motor_power_exceeded on arcs 4cdd8ccfa29a6839 and de460fd517a844be; DEM-based terrain, no independent road-elevation validation",
        ),
        "matched_terrain_reopt_step6": dict(
            role="terrain_robustness", status="conditional",
            paths=[f"{S}/step6/STEP6_MATCHED_TERRAIN_REOPT.csv", f"{S}/step6/STEP6_MATCHED_PANEL_INVENTORY.csv",
                   f"{S}/step6/STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv"],
            protocol="matched MA30/MA90 reoptimization, 10% reserve", sources=["EXP-S6-01", "EXP-S6-03"],
            replaces=None, replaced_by=None,
            claim_scope="40 matched cells: 8 OPTIMAL / 32 INFEASIBLE; fixed-itinerary 8 ok / 10 fail",
            reason="Terrain choice changes feasibility; no coverage-based terrain selection",
        ),
        "terrain_robustness_bounds_step6": dict(
            role="terrain_robustness", status="conditional",
            paths=[f"{S}/step6/STEP6_ROBUSTNESS_BOUNDS.csv", f"{S}/step6/STEP6_ROBUSTNESS_BOUNDS.json"],
            protocol="restricted discrete model + verified physical witnesses", sources=["EXP-S6-01", "EXP-S6-03"],
            replaces=None, replaced_by=None,
            claim_scope="23 physical keys: robust intersection 1, union 8; 20 partial_or_unresolved",
            reason="Bounds are not national extrapolation",
        ),
        "reserve_first_failure_step6": dict(
            role="diagnostic", status="conditional",
            paths=[f"{S}/step6/STEP6_RESERVE_FIRST_FAILURE.csv", f"{S}/step6/STEP6_RESERVE_DIAGNOSIS_INVENTORY.json"],
            protocol="15% reserve, q=2 vs q=1", sources=["EXP-S6-02"], replaces=None, replaced_by=None,
            claim_scope="4 keys, 16 cells", reason="q=1 does not rescue eActros stressed keys; only two q values tested",
        ),
        "screening_136_step6": dict(
            role="screening", status="diagnostic",
            paths=[f"{S}/step6/STEP6_SCREENING_136KEYS.csv", f"{S}/step6/STEP6_SCREENING_SUMMARY.json"],
            protocol="read-only screen", sources=["EXP-S6-04"], replaces=None, replaced_by=None,
            claim_scope="136 infra-tagged keys -> 50 installed-deduped physical keys",
            reason="Selection of matched ladder only; not a result",
        ),
        "reserve_sensitivity_r34_uncorrected": dict(
            role="units_superseded", status="superseded",
            paths=[f"{T}/R-T34_reserve_sensitivity.csv"],
            protocol="pre-Step-4 units", sources=[], replaces=None,
            replaced_by="reserve_sensitivity_r34_corrected",
            claim_scope="none (units)",
            reason="Recorded pp column held fractions (e.g. 0.118226 vs 0.10); do not read as percentage points",
        ),
        "reserve_sensitivity_r34_corrected": dict(
            role="units_corrected", status="active",
            paths=[f"{S}/step4/R-T34_reserve_sensitivity_corrected.csv"],
            protocol="units corrected (fraction / pp / kWh)", sources=["EXP-S4-01"], replaces="reserve_sensitivity_r34_uncorrected",
            replaced_by=None, claim_scope="reserve sensitivity", reason="pp = 100 x fraction; kWh = fraction x usable",
        ),
        "operating_margins_step9": dict(
            role="margins", status="active",
            paths=[MARGINS, f"{S}/step9/STEP9_OPERATING_MARGINS.csv", f"{S}/step9/STEP9_MARGINS_SUMMARY.json"],
            protocol="as primary_panel_224", sources=["EXP-S8-02"], replaces=None, replaced_by=None,
            claim_scope="97 unique served keys: <2 pp 10; 2-<5 pp 11; >=5 pp 76; 166 scenario rows 11/15/140",
            reason="Deterministic margin bins, not probabilities; unserved rows carry nulls",
        ),
        "hot_thermal_r35_partial": dict(
            role="thermal", status="superseded",
            paths=[f"{T}/R-T35_hot_thermal_family.csv"],
            protocol="pre-correction hot thermal family", sources=[], replaces=None,
            replaced_by="merged_thermal_adverse_step8",
            claim_scope="Volvo casa_agadir hot_tx_resp cell superseded",
            reason="Fingerprint defect (M3); see R-T43",
        ),
        "combined_adverse_r38_respiration_cells": dict(
            role="thermal", status="superseded",
            paths=[f"{T}/R-T38_combined_adverse.csv"],
            protocol="pre-correction respiration cells", sources=[], replaces=None,
            replaced_by="merged_thermal_adverse_step8",
            claim_scope="respiration cells only", reason="Superseded by R-T43 corrected reruns",
        ),
        "corrected_hot_respiration_r43": dict(
            role="thermal", status="active",
            paths=[f"{T}/R-T43_corrected_hot_respiration.csv"],
            protocol="corrected respiration reruns", sources=[], replaces=None, replaced_by=None,
            claim_scope="hot thermal respiration cells", reason="Supersedes p12/p14 respiration cells",
        ),
        "merged_thermal_adverse_step8": dict(
            role="thermal", status="active",
            paths=[f"{T}/R-T43b_merged_thermal_adverse_step8.csv", f"{S}/step8/STEP8_MERGED_THERMAL_ADVERSE.csv",
                   f"{S}/step8/STEP8_MERGE_SUMMARY.json"],
            protocol="key-wise merge with run IDs and hashes", sources=[], replaces="R-T35/R-T38 respiration cells",
            replaced_by=None, claim_scope="27 canonical merged rows", reason="Precedence documented in merge summary",
        ),
        "limit_payload_soc_merged_step8": dict(
            role="ladders", status="active",
            paths=[f"{S}/step8/STEP8_MERGED_LIMIT_PAYLOAD_SOC.csv", f"{S}/step8/STEP8_PAYLOAD_SOC_LADDER_NOTE.json",
                   f"{T}/R-T42_limit_escalation_merged.csv"],
            protocol="LIMIT escalation and payload/SOC ladders", sources=["EXP-S2-03"], replaces=None,
            replaced_by=None, claim_scope="11 merged rows", reason="10t 74/64/52/42 min verified; wait reported separately",
        ),
        "refrigeration_physics_step7": dict(
            role="physics", status="conditional",
            paths=[f"{S}/step7/STEP7_THERMAL_REPORT.json", f"{S}/step7/STEP7_RESPIRATION_RECHECK.csv",
                   f"{S}/step7/STEP7_THERMAL_ISOLATION.csv"],
            protocol="steady respiration load; UC Davis 7.5 mL/kg/h midpoint; 122 factor",
            sources=["EXP-S7-01"], replaces=None, replaced_by=None,
            claim_scope="234.8415 W at 5.3 t; 443.10 W at 10 t; 664.65 W at 15 t",
            reason="Steady load, not a cargo-temperature model; Bank et al. as benchmark, not validation",
        ),
        "battery_cf_equal_controls_step7": dict(
            role="sensitivity", status="conditional",
            paths=[f"{S}/step7/STEP7_BATTERY_CF_EQUAL_CONTROLS.csv"],
            protocol="equal payload/gross and equal absolute initial kWh (380 kWh)", sources=["EXP-S7-02"],
            replaces=None, replaced_by=None,
            claim_scope="casa_marrakech, casa_agadir; 6/6 OPTIMAL",
            reason="Non-OEM pack; equal initial energy gives unequal dispatchable energy at 10% reserve",
        ),
        "charging_envelope_step7": dict(
            role="physics", status="conditional",
            paths=[f"{S}/step7/STEP7_CHARGING_REPORT.json", f"{S}/step7/STEP7_CHARGING_RECONCILIATION.csv",
                   f"{S}/step7/STEP7_CHARGING_DERATE_PRESERVED.csv", f"{T}/R-T23b_charging_identical_soc_interval.csv",
                   f"{T}/R-T36_charge_envelope_derate.csv"],
            protocol="constant vs taper vs 20-80% envelope vs 0.85 derate", sources=[], replaces=None,
            replaced_by=None, claim_scope="charging time and power reconciliation",
            reason="Envelope is not a measured OEM curve; queue/dwell not modelled",
        ),
        "speed_policy_step7": dict(
            role="sensitivity", status="conditional",
            paths=[f"{S}/step7/STEP7_SPEED_POLICY.csv"],
            protocol="segment-policy cruise cap 70/90 km/h + peak-power adapt", sources=["EXP-S7-03"],
            replaces=None, replaced_by=None,
            claim_scope="casa_agadir eActros s80: 70 km/h 385.6 min vs 90 km/h 339.7 min (drive)",
            reason="Cruise_mps alone was non-binding; segment caps are the binding treatment",
        ),
        "weather_hourly_step7": dict(
            role="weather", status="unresolved",
            paths=[f"{S}/step7/STEP7_WEATHER_REPORT.json", f"{S}/step7/STEP7_WEATHER_ASSIGNMENT_AUDIT.csv",
                   f"{S}/step7/STEP7_HOURLY_WEATHER_INPUT_SENSITIVITY.csv", f"{T}/R-T39_weather_expanded_comparison.csv"],
            protocol="expanded ERA5 assignment; hourly input sensitivity", sources=[], replaces=None,
            replaced_by=None, claim_scope="input sensitivity only",
            reason="Hourly mission re-optimization not executed (no time-dependent tables); weather uncertainty limited",
        ),
        "dem_processed_r40": dict(
            role="terrain", status="conditional", paths=[f"{T}/R-T40_dem_processed_comparison.csv"],
            protocol="processed DEM comparison", sources=[], replaces=None, replaced_by=None,
            claim_scope="DEM processing comparison", reason="Terrain sensitivity prominent; no independent road-elevation ground truth",
        ),
        "vehicle_physics_r41": dict(
            role="vehicle_physics", status="conditional", paths=[f"{T}/R-T41_vehicle_physics_sensitivity.csv"],
            protocol="vehicle physics sensitivity", sources=[], replaces=None, replaced_by=None,
            claim_scope="parameter sensitivity", reason="Parameter packs are not universal brand rankings",
        ),
        "direction_blind_unlocks_step8": dict(
            role="direction_blind", status="conditional",
            paths=[f"{S}/step8/STEP8_DIRECTION_BLIND_UNLOCKS.csv", f"{T}/R-T27e_direction_blind_unlocked_missions_step8.csv"],
            protocol="direction-blind regenerated with effective sets", sources=[], replaces=None, replaced_by=None,
            claim_scope="2 unlocks", reason="National effect not claimed",
        ),
        "parameter_provenance_step7": dict(
            role="provenance", status="active",
            paths=[f"{T}/R-T30b_parameter_provenance_step7.csv", f"{S}/step7/STEP7_PARAMETER_PROVENANCE.csv",
                   f"{S}/step7/STEP7_BENCHMARK_PLAUSIBILITY.csv"],
            protocol="provenance register", sources=[], replaces="R-T30 provenance labels", replaced_by=None,
            claim_scope="manufacturer / literature / assumed / unverified labels",
            reason="No field calibration; Daimler 1.03 kWh/km order-of-magnitude only",
        ),
        "dataset_access_step7": dict(
            role="dataset", status="active",
            paths=[f"{S}/step7/STEP7_DATASET_QUALITY_REPORT.json", f"{S}/step7/STEP7_DATASET_STAGE_COUNTS.csv",
                   f"{S}/step7/STEP7_ADM_OPERATOR_SEARCH.csv", f"{S}/step7/STEP7_OD_CARGO_CONTEXT.csv"],
            protocol="stage count reconciliation; HGV audit; ADM/operator search", sources=[], replaces=None,
            replaced_by=None, claim_scope="HGV access unknown on all edges; no verified candidate site",
            reason="Confirmed-only sensitivity not run (no verified candidate)",
        ),
        "hos_oracle_step2": dict(
            role="software_verification", status="active",
            paths=[f"{S}/step2/HOS_BENCHMARK_RECORDS.csv", f"{S}/step2/HOS_BENCHMARK_SUMMARY.json",
                   f"{S}/step2/STEP2_MATHEMATICAL_VERIFICATION_REPORT.md", "tests/unit/test_stepwise_step2_hos_reference.py"],
            protocol="independent finite-state oracle on synthetic arcs + constant-power charging",
            sources=["EXP-S2-01", "EXP-S2-03"], replaces=None, replaced_by=None,
            claim_scope="142 cases: 111 agree; 29 MRLS-on LIMIT carried; 0 unexplained mismatches",
            reason="Software equivalence within the restricted model; not physical validation",
        ),
        "prefix_defect_step2": dict(
            role="software_verification", status="superseded",
            paths=[f"{S}/step2/PREFIX_DEFECT_REPRODUCTION.json"],
            protocol="pre-fix reference solver", sources=["EXP-S2-02"], replaces=None,
            replaced_by="postfix_verification_step2",
            claim_scope="defect reproduction", reason="Kept as evidence of the defect",
        ),
        "postfix_verification_step2": dict(
            role="software_verification", status="active",
            paths=[f"{S}/step2/POSTFIX_VERIFICATION.json"],
            protocol="post-fix reference solver", sources=["EXP-S2-02"], replaces="prefix_defect_step2",
            replaced_by=None, claim_scope="5 defect cases", reason="Post-fix matches hand-derived OPTIMAL on all 5",
        ),
        "solver_dominance_step3": dict(
            role="software_verification", status="active",
            paths=[f"{S}/step3/STEP3_SOLVER_VERIFICATION_REPORT.md", f"{S}/step3/CARRYOVER_REVERIFY.json",
                   f"{S}/step3/IMPACT_MAP.json", f"{S}/step3/STRATIFIED_TRACE_REPLAY.json",
                   f"{S}/step3/HOS_LEGAL_SCOPE_NOTE.md"],
            protocol="energy-equality conservative dominance; exact-state dedup; strict > pruning",
            sources=["EXP-S3-01", "EXP-S3-02", "EXP-S3-03"], replaces=None, replaced_by=None,
            claim_scope="31/31 carryover fixtures agree after escalation",
            reason="Energy-monotone dominance was unsound (headroom/quantum counterexample)",
        ),
        "graph_provenance_multiroute": dict(
            role="data_provenance", status="active",
            paths=["data/metadata/multiroute_graph_archive_pin.json", "data/processed/multiroute/build_manifest.json",
                   "scripts/pack_multiroute_graph_artifact.py", "scripts/final_evidence/restore_multiroute_graph.py"],
            protocol="OSM morocco-261106 (data timestamp hint 2026-11-07); built 2026-11-18 (task 05B); "
                     "pre-prune 391,885 nodes / 397,493 edges; post-prune 391,653 / 397,255",
            sources=[], replaces=None, replaced_by=None,
            claim_scope="archive SHA-256 9c55942a...; members pinned (build_manifest packed from committed bytes); graph CSVs not in git",
            reason="Raw PBF absent from workspace; provenance limited to the build manifest; ODbL inherited",
        ),
        "figures_step9": dict(
            role="figures", status="active",
            paths=[f"{S}/step9/STEP9_FIGURE_TABLE_CATALOG.csv", f"{S}/step9/STEP9_FIGURE_INSPECTION_LOG.csv",
                   f"{T}/R-T00_figure_table_catalog_step9.csv"],
            protocol="figures from canonical tables", sources=[], replaces=None, replaced_by=None,
            claim_scope="19 catalog rows", reason="All 13 PNGs inspected; D4/R3 titles fixed",
        ),
        "withdrawn_direction_blind_closure_invalid": dict(
            role="withdrawn", status="withdrawn",
            paths=[f"{FE}/experiments/closure_2026_11_28/direction_blind_missions.csv"],
            protocol="invalid closure treatment", sources=[], replaces=None, replaced_by="direction_blind_repaired_48",
            claim_scope="none", reason="Refuse as active (from 2026-11-29 registry)",
        ),
        "direction_blind_repaired_48": dict(
            role="direction_blind", status="active",
            paths=[f"{FE}/experiments/referee_2026_11_28/direction_blind_missions_repaired.csv"],
            protocol="repaired direction-blind missions", sources=[], replaces="withdrawn_direction_blind_closure_invalid",
            replaced_by=None, claim_scope="48 executed missions", reason="executed_passed in 2026-11-29 registry",
        ),
        "withdrawn_refrigeration_ts2_invalid": dict(
            role="withdrawn", status="withdrawn",
            paths=[f"{FE}/experiments/closure_2026_11_28/refrigeration_controlled_ts2.csv"],
            protocol="invalid ts=2 refrigeration", sources=[], replaces=None, replaced_by=None,
            claim_scope="none", reason="Refuse as active",
        ),
        "withdrawn_joint_adverse_r34_invalid": dict(
            role="withdrawn", status="withdrawn",
            paths=[f"{E11}/withdrawn/joint_adverse_uncertainty_WITHDRAWN_invalid_treatment.csv"],
            protocol="invalid treatment", sources=[], replaces=None, replaced_by=None,
            claim_scope="none", reason="Refuse as active",
        ),
        "withdrawn_p3_v1_wrong_registry": dict(
            role="withdrawn", status="withdrawn",
            paths=[f"{E11}/matched_corrected_224_panel.csv"],
            protocol="v1 wrong OD/SOC registry", sources=[], replaces=None, replaced_by="primary_panel_224",
            claim_scope="none", reason="Superseded wrong OD/SOC registry; diagnostic only",
        ),
        "withdrawn_claims_step8": dict(
            role="claims", status="withdrawn",
            paths=[f"{S}/step8/STEP8_CLAIM_CORRECTIONS.csv"],
            protocol="claim corrections", sources=["EXP-S8-01"], replaces=None, replaced_by=None,
            claim_scope="global best-at-cardinality and cost-effective investment selection; 512-subset campaign not evaluated",
            reason="Unsupported by the evidence; not launched",
        ),
        "northbound_pass2_unresolved": dict(
            role="unresolved", status="unresolved",
            paths=["tests/skip_policy.json"],
            protocol="northbound route expansion and speed/grade tests", sources=[], replaces=None, replaced_by=None,
            claim_scope="7 skipped tests with category generator_absent",
            reason="Generator absent from repository; not reproducible here",
        ),
        "validator_gap_dem_weather_digest": dict(
            role="unresolved", status="unresolved",
            paths=["scripts/final_evidence/validate_final_evidence.py"],
            protocol="stale DEM / weather digest check", sources=[], replaces=None, replaced_by=None,
            claim_scope="validators check graph restore and trace/figure freshness; DEM/weather digests not compared",
            reason="Not implemented; adversarial stale-DEM/weather negative tests not written",
        ),
        "legacy_final_reports_2026_11": dict(
            role="legacy_report", status="superseded",
            paths=[f"{FE}/validation/FINAL_NUMERICAL_VALIDATION_REPORT.md",
                   f"{FE}/validation/FINAL_SCIENTIFIC_RESULTS_REPORT.md",
                   f"{FE}/validation/claim_to_evidence_ledger.csv",
                   f"{FE}/validation/claim_to_evidence_ledger_referee.csv",
                   f"{FE}/validation/SCIENTIFIC_CLOSURE_STATUS.md"],
            protocol="pre-revision", sources=[], replaces=None,
            replaced_by="FINAL_TECHNICAL_VALIDATION_REPORT.md",
            claim_scope="none (historical)", reason="Retained; superseded by Step-10 ledgers",
        ),
        "prior_registry_2026_11_29": dict(
            role="registry", status="superseded",
            paths=[f"{E11}/AUTHORITATIVE_SOURCE_REGISTRY.json"],
            protocol="registry 2026-11-29+mandatory-2026-12-02", sources=[], replaces=None,
            replaced_by="FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json",
            claim_scope="none (historical)", reason="Retained; baseline commit cb860a3",
        ),
        "path_a_and_campaign_historical": dict(
            role="historical", status="historical",
            paths=["results/validation/path_a", "results/paper_campaign"],
            protocol="pre-revision Path A and paper campaign", sources=[], replaces=None, replaced_by=None,
            claim_scope="historical", reason="Preserved; tree hash shown (not re-reviewed in Step 10)",
        ),
        "manuscript_paper_non_authoritative": dict(
            role="manuscript", status="conditional",
            paths=["paper"],
            protocol="manuscript (not current evidence)", sources=[], replaces=None, replaced_by=None,
            claim_scope="none", reason="Stale; deliberately untouched; not authoritative for numerical claims",
        ),
    }
    reg = {
        "registry_version": "2026-12-06+step10",
        "supersedes": "2026-11-29+mandatory-2026-12-02 (results/final_evidence/experiments/referee_2026_11_29/AUTHORITATIVE_SOURCE_REGISTRY.json)",
        "hash_basis": "SHA-256 of the committed blob at HEAD at build time (tree hash for directories)",
        "status_vocabulary": ["active", "historical", "withdrawn", "superseded", "conditional", "unresolved", "diagnostic"],
        "release_status": "conditional: local verification only; no remote CI run; no Linux checkout (see step10 validation record)",
        "entries": [],
    }
    for eid, e in E.items():
        reg["entries"].append(
            {
                "id": eid,
                "role": e["role"],
                "status": e["status"],
                "paths": entry_paths(e["paths"]),
                "protocol": e.get("protocol"),
                "source_attempt_ids": e.get("sources", []),
                "replaces": e.get("replaces"),
                "replaced_by": e.get("replaced_by"),
                "claim_scope": e.get("claim_scope"),
                "reason": e.get("reason"),
                "prior_status": e.get("prior_status"),
            }
        )
    return reg


# --------------------------------------------------------------------------- ledger
def build_ledger(f: dict) -> list[dict]:
    cov = coverage_text(f)
    C = []

    def add(cid, theme, claim, denom, cls, evidence, mech, protocol, verif, limits, steps):
        C.append(dict(claim_id=cid, theme=theme, finding=claim, scenario_denominator=denom,
                      classification=cls, supporting_paths=evidence, mechanism=mech,
                      input_protocol=protocol, numerical_physical_verification=verif,
                      limitations=limits, step_refs=steps))

    PROTO = "ts=2 min; 5.3 t; cool; stored terrain; 10% reserve; taper; refrigeration on"
    add("C01", "operational_feasibility_envelopes",
        f"Served coverage (of 14 ODs) per vehicle, SOC scenario and infrastructure config I0-I3: {cov}. Coverage is nested (no I_k to I_k+1 regression).",
        f"14 ODs x 2 vehicles x 2 SOC scenarios x 4 configs; {f['rows']} rows / {f['keys']} keys",
        "supported_within_model", f"{PANEL}; {FE}/experiments/referee_2026_12_03_stepwise/step8/STEP8_NESTING_REGRESSIONS.csv",
        "solver-served operational missions under finite restricted model", PROTO,
        "BASELINE_RECOUNT; validators V01 V02 V04 V12; Step-8 nesting 0 regressions",
        "Equally weighted constructed OD scenarios; not national coverage; hypothetical sites; not representative freight flows",
        "1,2,8")
    add("C02", "operational_feasibility_envelopes",
        f"{f['served_keys']} distinct served physical keys ({f['served_rows']} scenario rows) pass independent certification: cert_pass {f['cert_pass']}/{f['cert_rows']}.",
        f"{f['served_keys']} served keys of {f['keys']}", "supported_within_model", f"{CERT}",
        "replay of stored action traces with energy conservation and audit flags", PROTO,
        "validators V02 V04 V05 V06 V07; trace SHA-256 match", "Certifies the replay of the stored plan, not global optimality of the restricted model", "8")
    add("C03", "operational_feasibility_envelopes",
        f"{f['infeasible_keys']} distinct infeasible keys remain infeasible after re-solve under conservative dominance (status {f['infeas_recert_status']}).",
        f"{f['infeasible_keys']} infeasible keys of {f['keys']}", "supported_within_model", f"{INFEAS}",
        "restricted discrete action set; Volvo I3 exclusions are restricted_discrete_infeasible with energy SKIPPED",
        PROTO, "Step-3 dominance fixes; no flips", "Restricted action set; not a physical impossibility proof; SKIPPED is not energy infeasibility", "3,8")
    add("C04", "directional_infrastructure_vehicle_interaction",
        "Agadir-direction missions (casa_agadir, agadir_casa) are the failing family under matched MA30/MA90 terrain; reoptimization at 10% reserve is infeasible for the Agadir directions.",
        "40 matched cells: 8 OPTIMAL / 32 INFEASIBLE (all 8 optima on casa_marrakech)", "conditional",
        f"{S}/step6/STEP6_MATCHED_TERRAIN_REOPT.csv; {S}/step5/AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json",
        "peak motor power exceedance on steep arcs under the DEM-derived profile", "matched MA30/MA90, 10% reserve",
        "EXP-S6-01 40/40 completed at standard budget; fixed-itinerary replays (EXP-S6-03) reproduce the failure mode",
        "Terrain sensitivity is prominent: result depends on the terrain profile; no independent road-elevation validation", "5,6")
    add("C05", "directional_infrastructure_vehicle_interaction",
        "Volvo Benguerir vs Settat preference reverses with SOC scenario: stressed Benguerir 8/14 vs Settat 9/14; common80 Benguerir 11/14 vs Settat 10/14.",
        "14 ODs; 18 jointly served pairs; 2 hypothetical sites", "conditional", f"{T}/R-T02b_volvo_settat_vs_benguerir_paired_deltas_step8.csv",
        "site-dependent unlock/loss on jointly served pairs", "ts=2; Volvo 475 kWh; standard + <=1 escalation",
        "paired deltas only on joint serves; eActros Settat kept separate", "Small paired sample; hypothetical sites; not a siting recommendation", "8")
    add("C06", "directional_infrastructure_vehicle_interaction",
        "Direction-blind analysis is not used for claims; regenerated direction-blind tables with effective sets unlock 2 missions, and the national effect is not claimed.",
        "2 unlocks", "conditional", f"{S}/step8/STEP8_DIRECTION_BLIND_UNLOCKS.csv",
        "effective-set regeneration", "ts=2 cool pilot", "Step-8 merge", "Caveated; no national claim", "8")
    add("C07", "reliability_under_physical_numerical_assumptions",
        "Agadir reversal mechanism: fixed-itinerary replays fail with peak_motor_power_exceeded at first arc 4cdd8ccfa29a6839 (casa_agadir) and de460fd517a844be (agadir_casa) under MA30 and MA90.",
        "2 directions x 2 terrain variants", "conditional", f"{S}/step5/AGADIR_TERRAIN_REVERSAL_REPLAY_DIAGNOSIS.json; {S}/step6/STEP6_FIXED_ITINERARY_CROSSPROFILE_REPLAY.csv",
        "peak motor power on arc slope; 10 of 18 cross-profile replays fail, all peak_motor_power_exceeded",
        "exact stored action sequence", "arc-level macro-terrain statistics recorded", "DEM-based; child profile for 4cdd... is a parent slice (documented)", "5,6")
    add("C08", "reliability_under_physical_numerical_assumptions",
        "Terrain robustness is limited: of 23 physical keys scored, 1 is verified under both MA30 and MA90 (robust intersection) and 8 under at least one (union); 20 remain partial or unresolved.",
        "23 physical keys", "conditional", f"{S}/step6/STEP6_ROBUSTNESS_BOUNDS.csv",
        "intersection and union bounds from restricted model and verified witnesses", "MA30/MA90 matched",
        "bounds are not extrapolated", "No national extrapolation; partial alignment of historical installed labels", "6")
    add("C09", "operational_feasibility_envelopes",
        "At 15% reserve, eActros casa_agadir and casa_marrakech (SOC 0.5, Benguerir) remain infeasible for q=2 and q=1; Volvo casa_agadir (SOC 0.8, Benguerir) is served at 15% for q=2 and q=1 (min SOC 0.177 and 0.164); fixed-itinerary replays fail on the SOC floor.",
        "4 keys x 2 q values", "supported_within_model", f"{S}/step6/STEP6_RESERVE_FIRST_FAILURE.csv",
        "reserve-driven first failure", "15% reserve; reopt and fixed replay", "EXP-S6-02", "Only q=2 and q=1 tested; stressed keys not rescued by q=1", "6")
    add("C10", "reliability_under_physical_numerical_assumptions",
        f"Operating margins over {f['margin_unique_served']} unique served keys: <2 pp = {f['margin_lt2']}; 2 to <5 pp = {f['margin_2_5']}; >=5 pp = {f['margin_ge5']}.",
        f"{f['margin_unique_served']} unique served keys (166 scenario rows: 11 / 15 / 140)", "supported_within_model", MARGINS,
        "deterministic reserve margin bins (pp = 100 x fraction; kWh = fraction x usable)", PROTO,
        "validators V08 V09 V10", "Deterministic bins, not probabilities; unserved rows are null", "9")
    add("C11", "operational_feasibility_envelopes",
        "Charging: constant vs taper vs 20-80% envelope vs 0.85 derate reconciled (energy balance, average power); R-T36 derate preserved.",
        "charging cases in R-T23b / R-T36", "conditional", f"{S}/step7/STEP7_CHARGING_REPORT.json; {T}/R-T36_charge_envelope_derate.csv",
        "charging power treatment", "as primary protocol with treatment variants", "reconciliation records", "The envelope is not a measured OEM curve; queues and dwell not modelled", "7")
    add("C12", "operational_feasibility_envelopes",
        "Battery counterfactual (non-OEM 600 kWh usable pack) vs the 475 kWh usable baseline: at equal absolute initial energy (380 kWh) dispatchable energy at 10% reserve is 320 kWh vs 332.5 kWh; at equal SOC fraction (480 kWh initial) it is 420 kWh. All six controls are OPTIMAL.",
        "2 ODs x 3 controls; 6/6 OPTIMAL", "conditional", f"{S}/step7/STEP7_BATTERY_CF_EQUAL_CONTROLS.csv",
        "equal initial kWh is not equal dispatchable energy because the 10% reserve scales with usable capacity", "equal payload/gross, 10% reserve", "EXP-S7-02",
        "Non-OEM pack; parameter packs are not universal brand rankings", "7")
    add("C13", "operational_feasibility_envelopes",
        "Speed policy: casa_agadir eActros s80 drive time 385.6 min at 70 km/h vs 339.7 min at 90 km/h; both served; casa_marrakech is mostly power-limited (231.9 vs 229.0 min).",
        "4 cells", "conditional", f"{S}/step7/STEP7_SPEED_POLICY.csv",
        "segment-policy cruise cap with peak-power adaptation", "70/90 km/h", "EXP-S7-03",
        "Sensitivity only; no legal speed-compliance claim", "7")
    add("C14", "reliability_under_physical_numerical_assumptions",
        "Refrigeration steady load: 234.8415 W at 5.3 t (UC Davis midpoint recomputation); the load is a steady respiration term, not a cargo-temperature model.",
        "single load level per payload", "conditional", f"{S}/step7/STEP7_THERMAL_REPORT.json",
        "steady respiration load", "7.5 mL/kg/h midpoint; 122 factor", "recomputed from source constants",
        "Bank et al. used as benchmark, not validation; no field calibration", "7")
    add("C15", "reliability_under_physical_numerical_assumptions",
        "Weather: only hourly time-of-day input sensitivity was evaluated; hourly mission re-optimization was not executed.",
        "2 predeclared windows", "unresolved", f"{S}/step7/STEP7_HOURLY_WEATHER_INPUT_SENSITIVITY.csv",
        "input-level sensitivity", "expanded ERA5 assignment", "assignment audit with raw hashes",
        "Time-dependent mission solve not implemented; weather uncertainty limited", "7")
    add("C16", "software_verification",
        "Solver dominance: energy-monotone dominance was unsound; energy-equality conservative dominance with exact-state dedup and strict > pruning is used; LIMIT incumbents are flagged.",
        "Step-3 counterexamples and carryover fixtures (31/31 agree)", "supported_within_model", f"{S}/step3/STEP3_SOLVER_VERIFICATION_REPORT.md",
        "dominance and pruning proof scope", "restricted action set", "unit tests in tests/unit/test_stepwise_step3_solver_verification.py",
        "Exactness is scoped to the implemented action set", "3")
    add("C17", "software_verification",
        f"HOS reference equivalence: 142 benchmark cases; 111 agree with the independent oracle; 29 MRLS-on LIMIT cases carried; 0 unexplained mismatches.",
        "142 cases", "supported_within_model", f"{S}/step2/HOS_BENCHMARK_SUMMARY.json",
        "independent finite-state oracle", "synthetic arcs and constant-power charging", "tests/unit/test_stepwise_step2_hos_reference.py (46 passed)",
        "Software equivalence on the oracle scope, not physical validation", "2")
    add("C18", "reliability_under_physical_numerical_assumptions",
        "Interpretation withdrawn: energy_feasible=False on 224 rows with energy_status SKIPPED is not an infeasibility result; SKIPPED is not infeasible.",
        "224 rows", "withdrawn", f"{FE}/experiments/referee_2026_12_03_stepwise/checkpoints/step04_checkpoint.md",
        "legacy column semantics", "energy-only not evaluated", "schema migration in step4", "Legacy column documented, not used for claims", "4")
    add("C19", "directional_infrastructure_vehicle_interaction",
        "Global best-at-cardinality placement and cost-effective investment selection are withdrawn as unsupported; the 512-subset campaign was not launched.",
        "0 campaign subsets evaluated", "withdrawn", f"{S}/step8/STEP8_CLAIM_CORRECTIONS.csv",
        "claim correction", "n/a", "n/a", "Would require a placement campaign not in scope", "8")
    add("C20", "directional_infrastructure_vehicle_interaction",
        "Withdrawn pre-repair direction-blind closure results, the invalid ts=2 refrigeration closure, and the invalid joint adverse R34 table are not used as active evidence.",
        "3 withdrawn tables", "withdrawn", f"{FE}/experiments/closure_2026_11_28/direction_blind_missions.csv",
        "invalid treatment", "n/a", "refuse-as-active flags", "Retained for transparency", "legacy")
    add("C21", "reliability_under_physical_numerical_assumptions",
        "Reserve-sensitivity table R-T34 as recorded used a units label error (pp column holds fractions); the corrected overlay is used.",
        "R-T34 rows", "superseded", f"{S}/step4/R-T34_reserve_sensitivity_corrected.csv",
        "unit correction", "reserve 10% to 15%", "Step-4 unit tests", "Do not read the uncorrected pp column", "4")
    add("C22", "operational_feasibility_envelopes",
        "The 224-row panel contains no served energy-only results: energy_status is SKIPPED on all 224 rows, so energy-only feasibility is not a finding.",
        "224 rows", "supported_within_model", PANEL, "energy-only pass not run", "primary protocol", "validator V11", "Energy-only evaluation is out of the primary claim", "4")
    add("C23", "directional_infrastructure_vehicle_interaction",
        "Volvo I3 exclusions (agadir_casa, casa_tangier, tangier_casa) are restricted_discrete_infeasible, not energy-only.",
        "3 exclusions", "supported_within_model", f"{S}/step8/STEP8_VOLVO_I3_EXCLUSION_MECHANISMS.json",
        "restricted model", PROTO, "Step-8 mechanism record", "Restricted model scope", "8")
    add("C24", "software_verification",
        "Graph provenance: pre-prune 391,885 nodes / 397,493 edges; post-prune 391,653 nodes / 397,255 edges (build manifest: 232 isolates removed; 238 edges fewer, reported as n_hgv_no_rejected); HGV access is unknown on all 397,255 edges.",
        "391,653 nodes; 397,255 edges", "supported_within_model", "data/processed/multiroute/build_manifest.json",
        "OSM morocco-261106 graph build", "task 05B", "pin and restore tests", "Raw PBF absent from workspace; grade-scale harmonisation not re-audited in Step 10", "10")
    add("C25", "operational_feasibility_envelopes",
        "No field calibration against Moroccan truck or refrigeration-unit data was obtained; no calibration claim is made.",
        "0 field datasets", "unsupported", f"{S}/step7/STEP7_BENCHMARK_PLAUSIBILITY.csv",
        "plausibility only", "n/a", "n/a", "Plausibility checks are not calibration", "7")
    add("C26", "operational_feasibility_envelopes",
        "Queues, fleet coupling, depot scheduling, grid constraints and global optimal placement are not modelled and no such claim is made.",
        "out of scope", "unsupported", f"{S}/step8/STEP8_CLAIM_CORRECTIONS.csv", "scope exclusion", "n/a", "n/a",
        "Out of scope by design", "8,10")
    add("C27", "operational_feasibility_envelopes",
        "HGV access, charging and parking at the hypothetical sites are unverified; no verified candidate site exists in the evidence.",
        "58,157 HGV-audit edges; ~3964 directed km", "unresolved", f"{S}/step7/STEP7_DATASET_QUALITY_REPORT.json",
        "access accounting", "n/a", "dataset stage counts reconciled", "Confirmed-only sensitivity not run", "7")
    add("C28", "reliability_under_physical_numerical_assumptions",
        "Terrain evidence is an unresolved sensitivity: independent elevation or telemetry validation was not obtained for the Agadir arcs.",
        "2 directions", "unresolved", f"{S}/step5/AGADIR_TERRAIN_STEP5_COMPLETION_REPORT.json",
        "DEM terrain", "MA30/MA90", "raw30 partially unavailable (null diagnostics)", "Attempted acquisition recorded; not validated", "5,6")
    return C


# --------------------------------------------------------------------------- referee matrix
def build_matrix() -> list[dict]:
    rows = list(csv.DictReader((ROOT / REVIEW).read_text(encoding="utf-8-sig").splitlines()))
    out = []
    for r in rows:
        out.append(
            {
                "requirement_id": r["requirement_id"],
                "step": r["step"],
                "requirement": r["requirement"],
                "source_reviewer_or_prompt": r["source"],
                "evidence_output": r["output"],
                "final_status": r["status"],
                "acceptance_test": r["acceptance_test"],
                "residual_limitation_or_note": r["disposition_note"],
            }
        )
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8", newline="\n")


def main() -> int:
    f = load_facts()
    assert_facts(f)
    reg = build_registry()
    REG_OUT.write_text(json.dumps(reg, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_csv(LEDGER_OUT, build_ledger(f))
    write_csv(MATRIX_OUT, build_matrix())
    print(f"registry entries={len(reg['entries'])} ledger rows={len(build_ledger(f))} matrix rows={len(build_matrix())}")
    print("coverage:", coverage_text(f))
    return 0


if __name__ == "__main__":
    sys.exit(main())
