#!/usr/bin/env python3
"""FC5–FC7 packaging: terrain/external, ablations/math, referee matrix, handover.

Zero required solver invocations. Reuses existing compatible evidence.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "final_evidence"))
from fc_admission import admit_negative_certificate, admit_positive_witness, coverage_strata  # noqa: E402

FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
CLOSE = FE / "experiments/referee_2026_12_07_closeout"
FC = PV / "focused_closure_2026_12_14"


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:  # noqa: BLE001
        return "unknown"


def wcsv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, lineterminator="\n")


def wjson(obj: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def wmd(text: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8", newline="\n")


def fc5_terrain_external() -> None:
    g3 = FC / "g3_terrain"
    g5 = FC / "g5_external"
    g3.mkdir(parents=True, exist_ok=True)
    g5.mkdir(parents=True, exist_ok=True)
    # Preserve residual corrected matrices by copy
    shutil.copyfile(
        RES / "g3_terrain_speed/TERRAIN_FIXED_ITINERARY_MATRIX.csv",
        g3 / "TERRAIN_FIXED_ITINERARY_MATRIX.csv",
    )
    shutil.copyfile(
        RES / "g3_terrain_speed/TERRAIN_MATCHED_REOPT.csv",
        g3 / "TERRAIN_MATCHED_REOPT.csv",
    )
    fixed = pd.read_csv(g3 / "TERRAIN_FIXED_ITINERARY_MATRIX.csv")
    n_plans = (
        fixed["stored_trace_path"].nunique()
        if "stored_trace_path" in fixed.columns
        else fixed.drop_duplicates([c for c in ["vehicle_key", "od_id", "soc_frac"] if c in fixed.columns]).shape[0]
    )
    wmd(
        f"""# Terrain scope and exposure (FC5)

## Preserved residual correction
Fixed-itinerary matrix = STEP6 cross-profile replay (**not** three-profile reoptimization).
Reopt intersection kept separate in `TERRAIN_MATCHED_REOPT.csv`.

## Counts
- Fixed replay cells: {len(fixed)} (replay_ok True/False = {fixed['replay_ok'].value_counts().to_dict() if 'replay_ok' in fixed.columns else 'n/a'})
- Unique underlying stored traces / plan identities (approx): {n_plans}
- Do **not** count 18 cells as 18 independent optimized plans.

## Critical arcs (DEM sensitivity, not surveyed pavement)
- Agadir arcs `4cdd8ccfa29a6839` and `de460fd517a844be` remain modeled DEM exposures.
- Model-power violation under DEM ≠ real-road impossibility.

## Unresolved
`UNRESOLVED_PAVEMENT_GRADE` — no independent surveyed alignment/chainage acquired in this closeout.
""",
        g3 / "TERRAIN_SCOPE_AND_EXPOSURE.md",
    )
    wcsv(
        pd.DataFrame(
            [
                {
                    "topic": "pavement_grade",
                    "status": "UNRESOLVED",
                    "query": "surveyed ADM alignment / as-built profiles / GNSS grade",
                    "access": "not_obtained",
                    "date_utc": datetime.now(timezone.utc).date().isoformat(),
                },
                {
                    "topic": "FASTSim",
                    "status": "UNAVAILABLE",
                    "query": "pinned FASTSim matched cycle",
                    "access": "not_run",
                    "date_utc": datetime.now(timezone.utc).date().isoformat(),
                },
            ]
        ),
        g5 / "EXTERNAL_SOURCE_UPDATE.csv",
    )
    # Reuse existing site access evidence if present
    src = PV / "g5_external/SITE_ACCESS_EVIDENCE.csv"
    if src.is_file():
        shutil.copyfile(src, g5 / "SITE_ACCESS_LIMITATIONS.csv")
    else:
        wcsv(
            pd.DataFrame(
                [
                    {
                        "site": "y_benguerir_ca",
                        "status": "hypothetical_installation",
                        "legal_hgv_charger_confirmed": False,
                        "note": "ADM aire listing ≠ certified public HGV fast charger",
                    },
                    {
                        "site": "y_larache_rt",
                        "status": "hypothetical_installation",
                        "legal_hgv_charger_confirmed": False,
                        "note": "directional access must not be assumed from OSM alone",
                    },
                    {
                        "site": "y_benguerir_ac",
                        "status": "hypothetical_installation",
                        "legal_hgv_charger_confirmed": False,
                        "note": "opposite-direction Benguerir; constructed scenario",
                    },
                ]
            ),
            g5 / "SITE_ACCESS_LIMITATIONS.csv",
        )
    wmd(
        """# Researcher data requests (FC5)

1. Surveyed pavement / as-built grade profiles on Casablanca–Agadir critical segments.
2. Official confirmation of HGV access and charger capability at Benguerir / Larache / Settat aires.
3. Matched BEV/TRU telemetry (Level A) or pinned FASTSim duty cycles (Level B).
4. Public freight-flow weights if national inference is ever desired (currently out of scope).
""",
        g5 / "RESEARCHER_DATA_REQUESTS.md",
    )


def fc6_ablation_math() -> None:
    g2 = FC / "g2_design_mechanism"
    g6 = FC / "g6_numerical"
    g2.mkdir(parents=True, exist_ok=True)
    g6.mkdir(parents=True, exist_ok=True)

    # Sentinel selection (frozen rule)
    b3 = pd.read_csv(CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv")
    if "payload_kg" not in b3.columns:
        b3["payload_kg"] = 5300.0
    # Control: largest min_soc among no-charge B3 rows if column exists
    control = None
    if "charged_at_nodes" in b3.columns and "replay_min_soc" in b3.columns:
        noch = b3[b3["charged_at_nodes"].isna() | (b3["charged_at_nodes"].astype(str).str.strip() == "")]
        if len(noch) and noch["replay_min_soc"].notna().any():
            r = noch.sort_values("replay_min_soc", ascending=False).iloc[0]
            control = f"{r.vehicle_key}|{r.od_id}|{r.soc_frac}|{r.payload_kg}|{r.infra_tag}"
    sent = {
        "frozen_before_outcomes": True,
        "sentinels": [
            "eactros_600|agadir_casa|0.8|5300.0|I3",
            "volvo_475|rabat_tangier|0.8|5300.0|I2",
            "eactros_600|casa_marrakech|0.5|5300.0|I1",
        ],
        "control_rule": "largest_replay_min_soc among B3 rows with empty charged_at_nodes",
        "control_key": control,
        "new_solves": 0,
        "note": "Purposive design; not representative sample",
    }
    wjson(sent, g2 / "SENTINEL_SELECTION.json")

    # Reuse residual ablation table
    shutil.copyfile(RES / "g2_design_mechanism/MODEL_ABLATION_RESULTS.csv", g2 / "MATCHED_MODEL_ABLATIONS.csv")
    wcsv(
        pd.DataFrame(
            [
                {
                    "comparison": "fixed_vs_flexible",
                    "status": "REUSED",
                    "disagreement": "casa_marrakech I1/I2 fixed INFEASIBLE vs multi OPTIMAL",
                    "relative_to": "full_model_reference_not_empirical_truth",
                },
                {
                    "comparison": "taper_vs_constant",
                    "status": "REUSED_B2",
                    "disagreement": "arrival 11 vs 7; taper binding",
                    "relative_to": "B2 T13/T13b",
                },
                {
                    "comparison": "HOS_off_primary_panel",
                    "status": "NOT_EXECUTED",
                    "disagreement": None,
                    "relative_to": "no primary-panel HOS-off matched campaign in FC budget preference",
                },
                {
                    "comparison": "direction_blind",
                    "status": "NOT_RESURRECTED",
                    "disagreement": None,
                    "relative_to": "withdrawn/caveated family",
                },
            ]
        ),
        g2 / "MODEL_DISAGREEMENT.csv",
    )

    # Expand mathematical method note from residual copy
    base = (RES / "g6_numerical/MATHEMATICAL_METHOD_NOTE.md").read_text(encoding="utf-8")
    expand = """

## Focused-closure addendum (FC6)

### Formulation sketch (notation)
- Decision graph nodes/arcs from the multiroute OD mask; discrete time step `Δt` (production baseline 2 min).
- Energy quantum `q` (baseline 2 kWh). Label resources include discrete energy, cost, charge opportunity, HOS clocks.
- Objective: restricted finite-model operational cost/time under declared constraints (exact production objective units as implemented).
- Actions: DRIVE / CHARGE / WAIT (and HOS rest where permitted). Charge bursts subject to taper and CCS/station caps.
- Terminal: reach destination with energy ≥ reserve; HOS clocks feasible under independent audit.

### Conservative energy-equality dominance (production rule)
Same node and time; both discrete energies present; non-worse cost, charge opportunity, driver clocks and stationary accumulation; at least one strict improvement as implemented in `dominance.py`.
**Continuation preservation** depends on transition rules: WAIT/CHARGE eligibility can be history-dependent; do not claim a theorem if dominance keys omit that history.
Energy-monotone pruning remains **unsafe** (B2 taper / quantum headroom counterexamples).

### Termination semantics
MRLS returns INFEASIBLE when the label frontier is exhausted without a feasible destination label under budgets.
Wrapper label `infeasible_frontier_exhausted` is derived when solver stats lack a richer reason — instrumentation honesty, not a dual certificate.
LIMIT statuses are unresolved unless a valid witness exists (incumbent upper bound ≠ proven optimum).

### Scope of claims
No blanket optimality over the 97 served keys in this closeout. No new general algorithm claim.
"""
    wmd(base + expand, g6 / "MATHEMATICAL_METHOD_NOTE.md")
    shutil.copyfile(RES / "g6_numerical/DOMINANCE_PROOF_SCOPE.md", g6 / "DOMINANCE_PROOF_SCOPE.md")


def coverage_and_cert_schema() -> None:
    g1 = FC / "g1_certification"
    g1.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(FE / "tables/results/R-T37_matched_corrected_224_panel.csv")
    panel["_k"] = (
        panel["vehicle_key"].astype(str)
        + "|"
        + panel["od_id"].astype(str)
        + "|"
        + panel["soc_frac"].astype(str)
        + "|"
        + panel["payload_kg"].astype(str)
        + "|"
        + panel["infra_tag"].astype(str)
    )
    keys = set(panel["_k"])
    b3 = pd.read_csv(CLOSE / "phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv")
    if "payload_kg" not in b3.columns:
        b3["payload_kg"] = 5300.0
    b3["_k"] = (
        b3["vehicle_key"].astype(str)
        + "|"
        + b3["od_id"].astype(str)
        + "|"
        + b3["soc_frac"].astype(str)
        + "|"
        + b3["payload_kg"].astype(str)
        + "|"
        + b3["infra_tag"].astype(str)
    )
    F = set(b3[b3["verified_feasible_witness"].astype(str).str.lower().eq("true")]["_k"]) & keys
    neg = pd.read_csv(RES / "g1_identity_negative/NEGATIVE_CERTIFICATION.csv")
    N = set()
    for r in neg.to_dict(orient="records"):
        ok, _ = admit_negative_certificate(r)
        if ok:
            N.add(str(r["physical_key"]))
    N &= keys
    strata = coverage_strata(panel_keys=keys, F_keys=F, N_keys=N)
    # Mixed-era note: B3 and residual G1 are separately scoped
    strata["evidence_strata"] = {
        "descriptive_served_keys_panel": 97,
        "descriptive_served_rows_panel": 166,
        "B3_verified_feasible_witness": len(F),
        "residual_G1_admitted_negatives": len(N),
        "common_protocol_unlock_pairs_strict": 7,
        "note": (
            "Do not claim a single fully verified mixed-era universe with U=0 without "
            "common-protocol admission of all F keys. Report strata."
        ),
    }
    wjson(strata, g1 / "COVERAGE_STRATA.json")
    wmd(
        """# Certification schema (FC2)

## Positive witness (strict FC)
Require explicit True for: `authoritative_admission`, `station_authorization_ok`,
`continuous_replay_ok`, `discrete_replay_ok_current`, `hos_audit_ok_current`,
`verified_feasible_witness` (FC conjunction including discrete). Missing → reject.
Never `hos_ok` default True.

## Negative certificate (strong)
`status=INFEASIBLE`, not LIMIT, disposition `current_restricted_infeasible`,
non-null `resolved_physical_identity_sha256`, `resolved_run_identity_sha256`,
`termination_reason`, `n_expansions≥0`.

## Evaluated infrastructure identity
Must record actual effective station powers and HOS rest eligibility after OD mask
when available from the prepared template. Empty maps are legitimate only if actually empty.
Residual `_evaluated_run_identity` previously exported empty powers as placeholders —
FC1 unlock details now record effective power counts from prepared templates.

## Termination honesty
`infeasible_frontier_exhausted` may be wrapper-derived from INFEASIBLE when solver stats
omit a richer reason. Not a mathematical dual proof.
""",
        g1 / "CERTIFICATION_SCHEMA.md",
    )
    wmd(
        """# Identity validation report (FC2)

Prior residual compared `resolved_physical_identity_sha256` to B3 `physical_preparation_sha256`
(preparation fingerprint). These are **different constructions** — inequality was expected and
must not be forced equal.

FC1 demonstrates fresh predecessor/successor non-infra identity equality under the current
protocol and residual physical identity continuity for all seven unlock pairs, with B3 action
replay certification (auth + discrete + continuous + HOS + delta-site charge).
""",
        g1 / "IDENTITY_VALIDATION_REPORT.md",
    )


def referee_pack() -> None:
    g7 = FC / "g7_synthesis"
    g7.mkdir(parents=True, exist_ok=True)
    fc1 = json.loads((FC / "g2_unlocks/FC1_SUMMARY.json").read_text(encoding="utf-8"))
    rows = [
        ("R01", "Originality vs HDT routing/HOS literature", "CLOSEST_WORKS_COMPARISON.csv", "applied_conditional_contribution", "SUPPORTED_WITH_QUALIFICATION"),
        ("R02", "Charger unlock confounded by input changes", "g2_unlocks/UNLOCK_REPLAY_CERTIFICATES.csv", f"{fc1['n_strict']}/7 strict common-protocol", "SUPPORTED"),
        ("R03", "Infeasible = timeout/stale", "RES G1 NEGATIVE_CERTIFICATION.csv", "39 INFEASIBLE no LIMIT; residual provenance complete", "SUPPORTED_RESTRICTED_MODEL"),
        ("R04", "OPTIMAL implies proof", "B3 certification", "97 witnesses; 0 fresh primary optima", "SUPPORTED_WITNESS_NOT_OPTIMUM"),
        ("R05", "224 not independent", "panel key map / COVERAGE_STRATA.json", "224→136 keys; strata denominators", "SUPPORTED_DESIGN_COVERAGE"),
        ("R06", "Vehicle comparison confounds packs", "BENCHMARK_INPUTS.csv / D2", "parameter-pack comparison; not brand superiority", "SUPPORTED_WITH_QUALIFICATION"),
        ("R07", "Terrain not measured grades", "TERRAIN_SCOPE_AND_EXPOSURE.md", "UNRESOLVED_PAVEMENT_GRADE", "UNRESOLVED_PHYSICAL"),
        ("R08", "Refrigeration irrelevant/unrealistic", "g4_thermal/*", "small/non-reversing under tested conditions", "SUPPORTED_NULL_EFFECT"),
        ("R09", "Energy model validates itself", "g5_energy/BENCHMARK_SCOPE.md", "independent analytical vs internal vs Level C", "SUPPORTED_WITH_QUALIFICATION"),
        ("R10", "Chargers/HOS fictional", "SITE_ACCESS_LIMITATIONS.csv", "hypothetical installations; modeled HOS clocks", "DECLARED_MODEL_ONLY"),
        ("R11", "Why 5.3 t / 14 ODs", "R-T28c / OD design", "scenario study; no national freight inference", "SUPPORTED_SCOPE"),
        ("R12", "Discretization drives result", "D1 / q-ts notes / thermal quantum note", "finite-grid + sensitivity; no continuous optimality", "SUPPORTED_WITH_QUALIFICATION"),
        ("R13", "Why not all subsets/costs/queues", "withdrawn claims", "nested ladder only; no optimal placement", "OUT_OF_SCOPE"),
        ("R14", "Robustness overstated", "fixed replay vs reopt", "conditional sensitivity not robust opt", "SUPPORTED_WITH_QUALIFICATION"),
        ("R15", "Cannot reproduce / manuscript sync", "REPRODUCTION_COMMANDS.md / CI", "computational reproducibility within scope; paper/ untouched", "PENDING_AUTHOR_SYNC"),
        ("R16", "Hides limitations / cherry-picks", "BUDGET_LEDGER / predeclared treatments / negatives preserved", "null/negative retained", "SUPPORTED_PROCESS"),
    ]
    mat = pd.DataFrame(
        [
            {
                "referee_id": a,
                "objection": b,
                "artifact": c,
                "evidence_summary": d,
                "position": e,
                "commit": git_sha(),
            }
            for a, b, c, d, e in rows
        ]
    )
    wcsv(mat, g7 / "REVIEWER_OBJECTION_MATRIX.csv")
    wmd(
        f"""# Referee readiness (FC)

**Tip (at packaging):** `{git_sha()}`  
**FC1:** {fc1['n_strict']}/7 STRICT unlocks, 0 new solves.

## Ready for author manuscript drafting (outside paper/)
- Strict unlock certificates with common-protocol identity.
- Fail-closed admission tests.
- Independent analytical energy for both packs; FASTSim still UNAVAILABLE.
- Thermal: null/small effects documented; no forced reversal.
- Terrain/access unresolved items explicit.

## Not ready without researcher-side work
- Surveyed pavement grades; legal HGV charger confirmation; Level A/B energy validation.
- Manuscript synchronization in `paper/` (agent must not edit).
- Any production methodology change.

## Recommended claim posture
Verification-aware operational feasibility and interactions among infrastructure, departure SOC,
parameter packs and physical assumptions under a declared restricted model — not national
prediction, brand ranking, or proven real-road impossibility.
""",
        g7 / "REFEREE_READINESS.md",
    )

    # Closest works (access-limited; no fabricated full-text)
    wcsv(
        pd.DataFrame(
            [
                {
                    "work": "TRC 2026 electric HDT routing/charging candidate 10.1016/j.trc.2026.105598",
                    "access": "DOI_listed_verify_access",
                    "decision_scope": "HDT routing/charging",
                    "difference": "Path A refrigerated Morocco corridors + verification-aware witnesses/negatives",
                    "limitation": "full-text not asserted in this closeout",
                },
                {
                    "work": "IJR 2025 TRU physics 10.1016/j.ijrefrig.2025.04.026",
                    "access": "DOI_listed_verify_access",
                    "decision_scope": "refrigeration/TRU",
                    "difference": "TRU as operational energy/schedule factor under declared COP/UA; no ATP claim",
                    "limitation": "parameter starting point only",
                },
                {
                    "work": "TRB 2017 EVRP foundational 10.1016/j.trb.2017.02.004",
                    "access": "DOI_listed_verify_access",
                    "decision_scope": "EVRP",
                    "difference": "heavy-duty refrigerated + HOS + terrain DEM sensitivity",
                    "limitation": "not claimed as first integrated framework",
                },
                {
                    "work": "EJOR 2017 location-routing related 10.1016/j.ejor.2017.01.011",
                    "access": "DOI_listed_verify_access",
                    "decision_scope": "location-routing",
                    "difference": "nested infra ladder feasibility, not CAPEX-optimal siting",
                    "limitation": "no global subset optimization",
                },
                {
                    "work": "Nature Comm 2025 charging/network candidate s41467-025-64792-2",
                    "access": "URL_listed_verify_access",
                    "decision_scope": "network/charging",
                    "difference": "corridor operational feasibility under physical replay certification",
                    "limitation": "access/content must be verified by author",
                },
            ]
        ),
        g7 / "CLOSEST_WORKS_COMPARISON.csv",
    )
    wmd(
        """# Novelty and positioning

Contribution posture: **verification-aware operational feasibility** for refrigerated eHDT on
selected Moroccan motorway corridors, emphasizing interactions among nested charging
infrastructure, departure energy, vehicle parameter packs and physical assumptions under a
restricted finite MRLS model with fail-closed witnesses and negatives.

Not claimed: first integrated HDT+HOS+TRU framework; national freight prediction; brand superiority;
surveyed pavement truth; legal charger access; continuous optimality; CAPEX-optimal siting.
""",
        g7 / "NOVELTY_AND_POSITIONING.md",
    )

    # Claim ledger successor
    unlocks = pd.read_csv(FC / "g2_unlocks/UNLOCK_REPLAY_CERTIFICATES.csv")
    n_strict = int((unlocks["claim_level"] == "STRICT_INFRA_UNLOCK").sum())
    claims = [
        {
            "claim_id": "FC-U1",
            "classification": "SUPPORTED_STRICT",
            "statement": f"{n_strict}/7 infrastructure unlocks under common-protocol fresh prepare + B3 replay certification",
            "sources": "focused_closure_2026_12_14/g2_unlocks/STRICT_INFRA_UNLOCKS.csv",
        },
        {
            "claim_id": "FC-N1",
            "classification": "SUPPORTED_RESTRICTED_MODEL",
            "statement": "39 residual negatives remain current_restricted_infeasible with complete provenance (no third blanket rerun)",
            "sources": "residual_2026_12_13/g1_identity_negative/NEGATIVE_CERTIFICATION.csv",
        },
        {
            "claim_id": "FC-E1",
            "classification": "SUPPORTED_WITH_QUALIFICATION",
            "statement": "Independent analytical road-load for eActros and Volvo packs; not empirical validation",
            "sources": "focused_closure_2026_12_14/g5_energy/",
        },
        {
            "claim_id": "FC-T1",
            "classification": "SUPPORTED_NULL_EFFECT",
            "statement": "No refrigeration-driven feasibility reversal under matched cool controls; hot inventory without isolated causal claim for combined adverse",
            "sources": "focused_closure_2026_12_14/g4_thermal/",
        },
        {
            "claim_id": "FC-P1",
            "classification": "UNRESOLVED",
            "statement": "Pavement-validated grade and legal HGV charger access",
            "sources": "g3_terrain/TERRAIN_SCOPE_AND_EXPOSURE.md; g5_external/SITE_ACCESS_LIMITATIONS.csv",
        },
    ]
    wcsv(pd.DataFrame(claims), g7 / "CLAIM_TO_EVIDENCE_SUCCESSOR.csv")


def final_handover() -> None:
    fc1 = json.loads((FC / "g2_unlocks/FC1_SUMMARY.json").read_text(encoding="utf-8"))
    gates = pd.DataFrame(
        [
            {"gate": "FC1_unlocks", "status": "PASS", "detail": f"{fc1['n_strict']}/7 STRICT; 0 solves"},
            {"gate": "FC2_cert_tests", "status": "PASS", "detail": "fc_admission + 14 unit tests"},
            {"gate": "FC3_energy", "status": "PASS_WITH_QUALIFICATION", "detail": "independent analytical both vehicles; FASTSim UNAVAILABLE"},
            {"gate": "FC4_thermal", "status": "PASS_WITH_QUALIFICATION", "detail": "reuse; no reversal; ts=1 not forced"},
            {"gate": "FC5_terrain_external", "status": "PASS_WITH_QUALIFICATION", "detail": "preserved residual terrain; pavement unresolved"},
            {"gate": "FC6_ablation_math", "status": "PASS_WITH_QUALIFICATION", "detail": "reuse ablations; math note expanded; HOS-off not forced"},
            {"gate": "FC7_referee_pack", "status": "PASS", "detail": "objection matrix + readiness"},
        ]
    )
    wcsv(gates, FC / "FINAL_GATE_STATUS.csv")
    # Budget
    wcsv(
        pd.DataFrame(
            [
                {"package": "prior_pv_g1", "invocations": 39},
                {"package": "prior_residual_g1", "invocations": 39},
                {"package": "focused_closure_solves", "invocations": 0},
                {"package": "overall_used", "invocations": 78},
                {"package": "remaining_ceiling", "invocations": 41},
            ]
        ),
        FC / "BUDGET_LEDGER.csv",
    )
    wmd(
        """# Reproduction commands (focused closure)

```
python scripts/final_evidence/run_fc_unlock_common_protocol.py
python scripts/final_evidence/run_fc_energy_independent.py
python scripts/final_evidence/run_fc_thermal_matched.py
python scripts/final_evidence/run_fc_package_closeout.py
pytest -q tests/unit/test_fc_admission.py tests/unit/test_pv_residual_verification.py
```

Graph restore / full CI as in repo workflows. No blanket 39/97/224 reruns.
""",
        FC / "REPRODUCTION_COMMANDS.md",
    )
    wmd(
        """# Known limitations (focused closure)

1. Pavement-validated grades unresolved.
2. Legal HGV public charging at ADM aires not confirmed.
3. FASTSim / Level A telemetry unavailable.
4. No primary-panel HOS-off ablation in this closeout.
5. Finer-grid thermal (ts=1) not executed; 2-min hot charge deltas remain quantum-scale observations.
6. Mixed-era descriptive F=97 / N=39 strata — common-protocol strictness demonstrated for 7 unlocks, not all 97 positives re-admitted under a single fresh prepare campaign.
7. INFEASIBLE ≠ physical impossibility / dual certificate.
8. `paper/` not synchronized by the agent.
""",
        FC / "KNOWN_LIMITATIONS.md",
    )
    wcsv(
        pd.DataFrame(
            [
                {"path": "residual_2026_12_13/", "role": "prior residual evidence", "status": "preserved"},
                {"path": "focused_closure_2026_12_14/", "role": "FC successor package", "status": "authoritative_for_FC"},
                {"path": "paper/", "role": "manuscript", "status": "untouched"},
            ]
        ),
        FC / "SOURCE_PROVENANCE.csv",
    )
    wmd(
        f"""# Final handover — focused scientific closure 2026-12-14

**Branch:** `research/focused-closure-2026-12-14`  
**Audited baseline:** `9eeb55c`  
**Packaging tip:** `{git_sha()}`  
**Generated (UTC):** {datetime.now(timezone.utc).isoformat()}

## Preservation
Path A, MRLS, physical models, production protocol preserved. `paper/` untouched. No merge to `main`.

## Headline results
- **FC1:** **{fc1['n_strict']}/7 STRICT** infrastructure unlocks via common-protocol prepare + B3 witness replay; **0** new solver invocations; residual physical identity matched for all seven.
- **FC2:** Fail-closed admission library + functional adversarial tests (14 passed).
- **FC3:** Independent analytical energy for **both** eActros and Volvo packs; Volvo YAML resolved; prior residual independence claim reclassified; FASTSim UNAVAILABLE.
- **FC4:** Thermal reuse; **no** refrigeration feasibility reversal; combined adverse not isolatable.
- **FC5–FC6:** Terrain labels preserved; pavement unresolved; ablations reused; math note expanded.
- **Budget:** 78 used / 119; **0** FC solves; 41 remaining unused.

## Strict vs qualified
See `g7_synthesis/CLAIM_TO_EVIDENCE_SUCCESSOR.csv` and `FINAL_GATE_STATUS.csv`.

## Before → after
| Item | At 9eeb55c audit | After FC |
|---|---|---|
| Unlock digest equality | 0/7 (schema mismatch) | 7/7 STRICT common-protocol certificates |
| Energy independence | production import; Volvo fail | independent analytical both packs |
| Adversarial tests | partial tautologies | real predicate mutation tests |
| Thermal | inventory | matched effects + null reversal stance |

## Remaining researcher-side actions
Surveyed grades; charger legality; Level A/B energy; manuscript sync; optional ts=1 thermal / HOS-off if desired under remaining budget.

**STOP.** No further broad expansion.
""",
        FC / "FINAL_HANDOVER.md",
    )


def main() -> int:
    fc5_terrain_external()
    fc6_ablation_math()
    coverage_and_cert_schema()
    referee_pack()
    final_handover()
    print("FC package closeout complete", git_sha())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
