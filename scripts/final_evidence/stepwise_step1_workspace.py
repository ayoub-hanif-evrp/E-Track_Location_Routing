#!/usr/bin/env python3
"""Step 1 workspace builder: checklist, requirements matrix, experiment
inventory, artifact dependencies, protocol/budget freeze. Idempotent."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CAMP = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise"


def write_csv(name: str, header: list[str], rows: list[list]) -> None:
    with open(CAMP / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows), "rows")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def main() -> int:
    CAMP.mkdir(parents=True, exist_ok=True)
    (CAMP / "checkpoints").mkdir(exist_ok=True)

    # ---------------- STEP_CHECKLIST ----------------
    steps = [
        ("STEP-01", "Freeze baseline and controlled evidence inventory", "PASSED", "BASELINE_RECOUNT.json; checkpoint step01", "Independent recount agrees with pinned evidence"),
        ("STEP-02", "HOS reference-state equivalence + independent oracle", "NOT_STARTED", "reference_solver fix; oracle benchmark records", "Defect reproduced on counterexample; corrected reference agrees with oracle"),
        ("STEP-03", "Production dominance/action/HOS/LIMIT verification", "NOT_STARTED", "solver fixes; verification report", "Step 2 fixtures + Step 3 regressions pass; exactness scoped"),
        ("STEP-04", "Numerical semantics, provenance, experiment integrity", "NOT_STARTED", "schema; fingerprint spec; cache tests", "Status/unit corrections live; adversarial cache tests fail as expected"),
        ("STEP-05", "Agadir terrain reversal diagnosis", "NOT_STARTED", "arc/segment mechanism tables; violation logs", "Each reversal explained or explicitly unresolved; no coverage-based terrain choice"),
        ("STEP-06", "Matched terrain robustness + reserve/q-grid diagnosis", "NOT_STARTED", "matched panel; intersection/union bounds", "Matched keys; status-aware denominators; <=96 targeted solves predeclared"),
        ("STEP-07", "Physical/geographical evidence strengthening", "NOT_STARTED", "provenance register; sensitivity records", "Effective treatments validated; conditional data tasks disposed with evidence; ~30 new cells max"),
        ("STEP-08", "Reconcile authoritative numerical evidence", "NOT_STARTED", "final panel registry; Volvo matched comparison", "Counts derived from source rows; complete matched keys or honest bounds"),
        ("STEP-09", "Operating margins + final figures/tables", "NOT_STARTED", "D1-D5/R1-R8 figure groups; margin tables", "All figures visually inspected; traceable to canonical tables"),
        ("STEP-10", "Reproducibility, clean release, final closure", "NOT_STARTED", "lockfile; required CI; final ledgers", "Clean-checkout verification at exact commit; required CI green"),
    ]
    write_csv("STEP_CHECKLIST.csv",
              ["step_id", "title", "status", "primary_outputs", "acceptance_gate"],
              [list(s) for s in steps])

    # ---------------- REVIEW_REQUIREMENTS_MATRIX ----------------
    # id, step, requirement, source, output, status, acceptance_test, disposition_note
    R = [
        # Step 1
        ("S1-01", 1, "Reproduce baseline counts (224/136/166/97/58/39, no LIMIT/replay/input failures)", "prompt 1.1; review SS3,4.2,8,10", "BASELINE_RECOUNT.json", "PASSED", "Independent aggregation from R-T37 source rows equals pinned values", ""),
        ("S1-02", 1, "Verify served-row audit flags, min-SOC distribution (10/97 <12%, 21/97 <15%, min ~11.313%), nesting, 97 traces", "prompt 1.1", "BASELINE_RECOUNT.json", "PASSED", "All six flags true on served rows; no I-ladder regressions; trace files exist", ""),
        ("S1-03", 1, "Verify baseline protocol from data+code (5.3t, q=2, ts=2, cool pilot, stored terrain, 10% reserve, taper, 300 s/1e6 expansions, floor-drive/ceil-break)", "prompt 1.1", "BASELINE_RECOUNT.json; PROTOCOL_AND_BUDGET_FREEZE.md", "PASSED", "Panel columns unique-valued as pinned; runner code shows 300 s / 1,000,000 expansions", ""),
        ("S1-04", 1, "Create revision workspace + requirement IDs + dependency matrix", "prompt 1.2", "STEP_CHECKLIST.csv; EXPERIMENT_INVENTORY.csv; ARTIFACT_DEPENDENCIES.csv; REVIEW_REQUIREMENTS_MATRIX.csv", "PASSED", "Files exist; every prompt section mapped to an ID", ""),
        ("S1-05", 1, "Record HEAD/state/environment/hashes; verify manifest read-only; preserve historical evidence immutably", "prompt 1.2", "BASELINE_RECOUNT.json; PROTOCOL_AND_BUDGET_FREEZE.md", "PASSED", "Manifest VERIFIED n=838 read-only; HEAD=c89dd9a recorded", ""),
        ("S1-06", 1, "Define status semantics (solver vs certification vs incumbent vs energy-only) before new tables", "prompt 1.2 + Step 4", "PROTOCOL_AND_BUDGET_FREEZE.md", "PASSED", "Semantics document defines all categories incl. feasible_incumbent_verified, unresolved_limit, nullable energy status", "Implementation in tables is Step 4"),
        ("S1-07", 1, "Freeze experimental budget policy (300 s/1e6 standard; one escalation <=600 s, <=5e6 expansions; oracle finite limits; full-identity dedup)", "prompt 1.2", "PROTOCOL_AND_BUDGET_FREEZE.md", "PASSED", "Policy recorded with hardware/worker fields", ""),
        ("S1-08", 1, "Mark existing manuscript non-authoritative in research index (do not edit paper/)", "prompt S0 + 1.2", "PROTOCOL_AND_BUDGET_FREEZE.md", "PASSED", "Index note present; paper/ untouched (git status)", ""),
        # Step 2
        ("S2-01", 2, "Add drive_since_break/daily_drive/stationary_accum to reference state keys via shared helper; audit future-relevant state", "prompt 2.1; review SS4.4,5.1-5.2", "src fix + docstring", "NOT_STARTED", "Old key merges distinguishable clocks; new key separates them", ""),
        ("S2-02", 2, "Independent tiny finite-state oracle (no MRLS/dominance/production transitions as legality definition)", "prompt 2.2", "oracle + benchmark records", "NOT_STARTED", "Oracle enumerates legal states/actions independently", ""),
        ("S2-03", 2, "Diamond-merge + daily/partial-accumulation/interrupted-break/charge-opportunity/parallel-arc fixtures, both insertion orders, HOS-off control", "prompt 2.2", "tests", "NOT_STARTED", "Old code fails counterexample; corrected passes", ""),
        ("S2-04", 2, "Boundary tests 44/45/46 min, 270/540 inclusive, ceil-break 23 steps @2min, stationary drain, SOC/reserve rounding, regen saturation", "prompt 2.2", "tests", "NOT_STARTED", "All boundary assertions pass", ""),
        ("S2-05", 2, ">=20 targeted fixtures + seeded randomized suite (100 HOS-aware + HOS-off controls); oracle vs reference vs MRLS dominance off/on agreement", "prompt 2.2", "benchmark report", "NOT_STARTED", "No unexplained mismatch for identical action sets", "Mismatches carried to Step 3 with failing fixtures"),
        # Step 3
        ("S3-01", 3, "Dominance extension-preservation analysis + adversarial small enumerations (taper, headroom, stationary draw, one-burst, breaks, regen)", "prompt 3.1; review SS5.2-5.6,7,12", "verification report", "NOT_STARTED", "Counterexamples fixed via conservative rule or claims scoped to action set", ""),
        ("S3-02", 3, "Restricted vs fuller WAIT/burst action sets on tiny fixtures; targeted real case only if material", "prompt 3.1", "fixture results", "NOT_STARTED", "Materiality assessed; no silent physical-impossibility claims", "Conditional on fixture outcome"),
        ("S3-03", 3, "Placement pruning/bounds small enumeration tests; no discrete-to-continuous bound transfer without proof", "prompt 3.1", "tests", "NOT_STARTED", "Bounds agree with enumeration on fixtures", ""),
        ("S3-04", 3, "Lexicographic pruning: fix lab.cost >= best_total tie loss or withdraw secondary exactness claims; terminal tie tests", "prompt 3.2", "solver fix + tests", "NOT_STARTED", "Equal-cost earlier-arrival counterexample reaches destination", ""),
        ("S3-05", 3, "LIMIT incumbent reconstruction + witness flags in both solvers; no fabricated bounds; cutoff regressions", "prompt 3.2", "solver fix + tests", "NOT_STARTED", "LIMIT with replay-valid incumbent certifies feasibility not optimality; without witness unresolved", ""),
        ("S3-06", 3, "HOS legal scope check (Decree 2-10-314 Art. 15-19, split breaks, rest eligibility) + physical-time replay audit incl. 44-min rounded-break case; historical witnesses reproduced (Volvo 265.62 min; Casa-Tangier wait-free)", "prompt 3.3", "HOS validation report", "NOT_STARTED", "Physical clocks independent of discrete clock; witnesses reproduced or differences explained", ""),
        ("S3-07", 3, "Impact classification per change; stratified trace replay; reoptimize only affected central keys", "prompt 3.4", "impact map", "NOT_STARTED", "Every change mapped to affected claims/keys", "Full-panel rerun decision deferred to Step 8"),
        # Step 4
        ("S4-01", 4, "Nullable energy-only status (SKIPPED != infeasible false); aggregator/plot status filters", "prompt 4.1; review SS3.1,6.2,8.2,10.2", "canonical schema + migration", "NOT_STARTED", "224-row energy fields nullable with energy_evaluated=False; no aggregator counts SKIPPED as infeasible", "Observed in recount: energy_status=SKIPPED x224, energy_feasible all False"),
        ("S4-02", 4, "Mutually distinguishable certification categories; null physical metrics on failed traces; strict JSON", "prompt 4.1", "schema/data dictionary", "NOT_STARTED", "Category mapping documented and applied", ""),
        ("S4-03", 4, "Correct reserve_margin units (fraction/pp/kWh) in R-T34 + downstream; unit tests", "prompt 4.1", "corrected tables", "NOT_STARTED", "Example: 0.118226 vs 0.10 -> 1.8226 pp / 10.9358 kWh @600", "Recount confirms recorded value equals fraction, not pp"),
        ("S4-04", 4, "Nominal vs effective initial SOC / integer rounding diagnosis (475x0.50=237.5 -> 238); no undeclared energy", "prompt 4.1", "diagnosis + tests", "NOT_STARTED", "Actual initial energy represented; threshold effects tested", "May mark records for Step 8"),
        ("S4-05", 4, "Content-addressed preparation identity (full SHA-256; vehicle/weather bytes/DEM bytes/mask/stations/speed/HOS/grid/code identity); run identity separate", "prompt 4.2", "fingerprint specification", "NOT_STARTED", "Spec covers all listed inputs; null/default normalized", "Registry reuse-by-ID defect noted in prior audit"),
        ("S4-06", 4, "Cache/resume adversarial negative tests (vehicle YAML, reserve, weather/DEM bytes, mask, infra, payload, thermal, derate, speed, HOS/quantum; unknown weather fails) + positive propagation controls", "prompt 4.2", "tests + clean/warm cache matrix (2 vehicles)", "NOT_STARTED", "Changed inputs change digests/tables; unchanged reproduce deterministically", ""),
        ("S4-07", 4, "Trace contract: every new served cell has replayable solver+physical trace matching run digest; legacy records classified compatibility-uncertain where digests missing", "prompt 4.2", "run registry", "NOT_STARTED", "Trace digest equals run identity on new cells", ""),
        # Step 5
        ("S5-01", 5, "Reproduce exact Agadir terrain comparisons; verify identical geometry/direction, arc lengths, masks, terrain source actually used", "prompt 5.1; review S4.1", "same-geometry audit", "NOT_STARTED", "Stored vs MA30/MA90 prepared arcs identical geometry; sources verified in ctx", ""),
        ("S5-02", 5, "Arc/segment mechanism diagnosis: ascent/descent, grade quantiles, seams, grade-bin lengths, coverage/fallback; anchor arc 64f3faedd8750af7 recomputed", "prompt 5.2", "per-arc tables", "NOT_STARTED", "Anchors recomputed from files (not hardcoded)", ""),
        ("S5-03", 5, "Exact fixed-itinerary replay of original feasible Agadir sequences under each terrain; first-failure diagnostics per blocked arc; table-entry absence reasons", "prompt 5.2", "violation/witness logs", "NOT_STARTED", "Failure classified: power/SOC/rounding/rest/deadline/missing-data", ""),
        ("S5-04", 5, "Energy decomposition (rolling/aero/grade/traction/regen credited+saturation/aux/TRU); conservation + net-elevation checks", "prompt 5.2", "energy decomposition tables", "NOT_STARTED", "Units consistent; wheel vs battery distinguished", ""),
        ("S5-05", 5, "Processing-only (raw30 vs MA30/MA90 same locations) vs sampling+processing (stored vs resampled); independent elevation check search; terrain selection criteria fixed before outcomes", "prompt 5.2", "source/uncertainty report", "NOT_STARTED", "No ground truth -> all variants retained as conditional sensitivity", "Conditional on external data availability"),
        ("S5-06", 5, "Predeclared bounded speed-reduction power policy diagnostic on affected segments + control; not primary policy", "prompt 5.3", "bounded comparison", "NOT_STARTED", "Analytical flat/up/down cases pass; policy from power limits + min operable speed", ""),
        # Step 6
        ("S6-01", 6, "Predeclare matched terrain panel (3 ODs x 2 vehicles x <=2 SOC x I0-I3 x MA30/MA90 <=96 solves) after screening all 136 keys; fixed-itinerary cross-profile replay separate", "prompt 6.1; review SS3.4,4.1,8.2,12", "matched mission records", "NOT_STARTED", "Inventory frozen before solving; screening documented", "Expansion triggers predeclared"),
        ("S6-02", 6, "Robust/possible intersection-union bounds with explicit semantics; transitions and margin distributions; no national extrapolation", "prompt 6.2", "bounds tables", "NOT_STARTED", "Lower/possible bounds defined vs restricted model + witnesses", ""),
        ("S6-03", 6, "Reserve first-failure diagnosis (<=4 keys, q=2 vs q=1, one escalation each); preserve historical 15t q5/q2-q1 and 5.3t q1 LIMIT findings", "prompt 6.3", "first-failure table; q-grid comparison", "NOT_STARTED", "Pre-charge vs arrival limitation distinguished by traces", ""),
        # Step 7
        ("S7-01", 7, "Parameter provenance register update (manufacturer/literature/assumed/unverified; 621/540 installed vs 600/475 usable; masses; power caps)", "prompt 7.1; review SS4.3,6,7,8.2,12", "R-T30 successor", "NOT_STARTED", "Every parameter sourced with variant/date/units", ""),
        ("S7-02", 7, "External benchmark search (telemetry/consumption/TRU logs) with availability record; plausibility table if no matched data; Daimler 1.03 kWh/km conditions reconciled", "prompt 7.1", "benchmark table", "NOT_STARTED", "No calibration claim from mismatched averages", "Conditional on public data availability"),
        ("S7-03", 7, "Battery-only counterfactual preserved; equal payload/gross/initial-kWh controls on 2 ODs with dispatchable-energy accounting; bounded power-envelope sensitivity from Step 5 exposure", "prompt 7.1", "counterfactual records", "NOT_STARTED", "Hypothetical packs labeled non-OEM", ""),
        ("S7-04", 7, "Charging reconciliation: constant vs taper vs OEM 20-80% envelope vs 85% derate (energy balance, avg power, wait substitution); <=necessary Casa-Agadir controls", "prompt 7.2", "charging records", "NOT_STARTED", "Envelope constraint not labeled measured curve", "Queue/dwell case conditional only"),
        ("S7-05", 7, "Refrigeration: UC Davis source recheck (7-8 mL/kg/h; 122 factor; 234.84 W @5.3t); fixed-trace isolation + reoptimized response; Bank et al. as benchmark not validation", "prompt 7.2", "thermal records/traces", "NOT_STARTED", "Heat vs electric load distinguished via COP; off=0 labeled counterfactual", ""),
        ("S7-06", 7, "Weather: segment-level assignment audit of expanded ERA5; hourly time-of-day sensitivity (<=8 solves or fixed-trace hourly replay) with predeclared day/time criteria; no synthetic-as-historical", "prompt 7.3", "assignment audit; hourly comparison", "NOT_STARTED", "Hourly evaluation distinguished from daily-mean reoptimization", "Conditional on data availability; attempts saved"),
        ("S7-07", 7, "Speed-policy sensitivity 70/80/90 km/h (or justified range) on <=2 corridors with segment policy, power, HOS recomputed", "prompt 7.3", "speed sensitivity records", "NOT_STARTED", "No illegal constant speed", ""),
        ("S7-08", 7, "Access/freight/dataset credibility: stage counts reconciled; raw OSM tag audit by distance; ADM/operator evidence search; OD/cargo context table; confirmed-only subset sensitivity only if a verified candidate exists", "prompt 7.4", "dataset quality report", "NOT_STARTED", "Unknown != legally confirmed; hypothetical labels retained", "Confirmed-only run conditional on existence of verified candidate"),
        ("S7-09", 7, "Budget discipline: predeclare <=~30 new optimization cells across 7.1-7.3 after reuse", "prompt 7 (Budget)", "EXPERIMENT_INVENTORY.csv", "NOT_STARTED", "Inventory total <=~30 or justified increment approved at checkpoint", ""),
        # Step 8
        ("S8-01", 8, "Final primary-panel certification decision: rerun affected distinct keys (<=136) under one protocol if Steps 2-4 corrections affect certificates; else revalidate traces", "prompt 8.1; review SS3,4.2,5.6,8,10.2", "final panel registry", "NOT_STARTED", "Decision justified per change impact map", "Conditional on Steps 2-4 outcomes"),
        ("S8-02", 8, "Per-served-key independent energy conservation + audit/site/direction/clock/reserve/trace-hash verification; nesting regressions investigated", "prompt 8.1", "certification records", "NOT_STARTED", "All served keys pass independent recomputation", ""),
        ("S8-03", 8, "Corrected matched Volvo Settat-vs-Benguerir two-site comparison (56 labeled rows, <=34 distinct keys; standard + one escalation); paired deltas on jointly served pairs only", "prompt 8.2", "matched comparison table", "NOT_STARTED", "Historical eActros budget artifact kept separate from Volvo reversal", ""),
        ("S8-04", 8, "Withdraw unsupported global placement optimality/economic claims (512-subset scope not evaluated); per-trip vs CAPEX separated", "prompt 8.2", "registry/report corrections", "NOT_STARTED", "Claims scoped to observed tested configurations", ""),
        ("S8-05", 8, "Merge thermal/adverse tables key-wise (R-T35+R-T38+R-T43) with run IDs/hashes/precedence; recompute summaries/plots from merged table", "prompt 8.3", "merged thermal table", "NOT_STARTED", "Failed Volvo cell retained historically, superseded canonically", ""),
        ("S8-06", 8, "Merge LIMIT/payload/SOC ladders after protocol compatibility (R-T29/R-T42 + source attempts; 10t 74/64/52/42 min verified; wait separate); direction-blind R-T27e regenerated with effective sets", "prompt 8.3", "merged ladder; unlock table", "NOT_STARTED", "Only measured brackets; no fabricated frontier", ""),
        # Step 9
        ("S9-01", 9, "Operating-margin analysis per distinct key (SOC margins fraction/pp/kWh, discrete floor margin, clocks, slacks, near-boundary bins <2/2-5/>=5 pp)", "prompt 9.1; review SS3.4,4.1-4.2,6,8,12", "margin records", "NOT_STARTED", "Trace-derived; no zero placeholders; unique vs scenario aggregates separated", ""),
        ("S9-02", 9, "Final figures D1-D5 + R1-R8 from canonical registry; vector PDF + hi-res PNG; visual inspection of every selected figure with log", "prompt 9.2", "figure groups + preview catalog", "NOT_STARTED", "Inspection log complete; units/status/denominators on every figure", ""),
        ("S9-03", 9, "Final tables + catalog: provenance, design, full mission rows, margins, thresholds, bounds, unresolved; automated content checks", "prompt 9.3", "tables + catalog", "NOT_STARTED", "Content checks (not existence-only) pass", ""),
        # Step 10
        ("S10-01", 10, "Required full-reproducibility CI: pinned graph archive SHA-256 verified before extraction; mandatory skips fail job; lightweight CI separate", "prompt 10.1; review SS10,12", "workflow + job URLs", "NOT_STARTED", "Job fails on missing/mismatched archive or mandatory skip", "Branch-protection setting itself external - report actual state"),
        ("S10-02", 10, "Dependency lock + environment spec; classify all skips/warnings; one-command small reproduction from clean checkout with recorded output", "prompt 10.1", "lockfile; reproduction log", "NOT_STARTED", "Clean-environment run reproduces tiny oracle + representative case", ""),
        ("S10-03", 10, "Strengthened scientific validators + adversarial negative tests (wrong payload, stale graph/DEM/weather, no-op treatment, tampered trace, pp mislabel, SKIPPED-as-infeasible, mixed protocol, stale figure, omitted HOS state)", "prompt 10.1", "validators + negative tests", "NOT_STARTED", "Validators fail on tampered copies; no hardcoded coverage", ""),
        ("S10-04", 10, "Canonical artifact hierarchy: final registry + short index; paper/ marked non-authoritative untouched; README workflows verified; licenses/CITATION.cff only with confirmed rights", "prompt 10.2", "registry; index; README", "NOT_STARTED", "authoritative_pending resolved only with gates+release evidence", "LICENSE/DOI conditional on author approval - not unilateral"),
        ("S10-05", 10, "Clean-checkout release verification at exact commit (LF via .gitattributes; manifest generated last, read-only verify; nonzero on change)", "prompt 10.3", "verification record + CI URLs", "NOT_STARTED", "Fresh Linux checkout verifies without regenerating checksums", ""),
        ("S10-06", 10, "Final findings ledger: FINAL_RESEARCH_EVIDENCE_INDEX.md, FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv, FINAL_REFEREE_RESOLUTION_MATRIX.csv, FINAL_TECHNICAL_VALIDATION_REPORT.md; explicit limitations; STOP", "prompt 10.4", "final ledgers", "NOT_STARTED", "Every central finding classified supported/conditional/unresolved/withdrawn/unsupported", ""),
        # Intentionally excluded / deferred scope
        ("X-01", 0, "Manuscript writing/editing, abstract, LaTeX, submission", "prompt S0", "none", "NOT_APPLICABLE_WITH_REASON", "paper/ untouched (git status clean for paper/)", "Intentionally excluded by instruction; author writes manuscript later"),
        ("X-02", 0, "Full fleet/weekly scheduling, depot tours, queue/grid simulation, global optimal placement campaign (512 subsets)", "prompt SS3,6,7,8", "none", "NOT_APPLICABLE_WITH_REASON", "Scope statements in reports scope claims to constructed single-duty OD scenarios", "Excluded unless a step's explicit trigger fires"),
        ("X-03", 0, "DOI/Zenodo deposit, license assignment, branch-protection changes", "prompt 10.2,10.1", "metadata proposal only", "NOT_APPLICABLE_WITH_REASON", "No DOI/license claimed without authorization", "Conditional on researcher approval + service availability"),
    ]
    write_csv("REVIEW_REQUIREMENTS_MATRIX.csv",
              ["requirement_id", "step", "requirement", "source", "output", "status", "acceptance_test", "disposition_note"],
              [list(r) for r in R])

    # ---------------- EXPERIMENT_INVENTORY ----------------
    E = [
        ("EXP-S1-01", 1, "Independent baseline recount from R-T37 source rows", "computational_verification", "none (read-only)", "EXECUTED", "BASELINE_RECOUNT.json", "All pinned counts reproduced exactly"),
        ("EXP-S1-02", 1, "Read-only release manifest verification", "verification", "none", "EXECUTED", "VERIFIED ok n=838", "Read-only; manifest untouched"),
        ("EXP-S2-01", 2, "Independent oracle benchmark: >=20 targeted + 100 seeded HOS-aware + HOS-off controls", "tiny_oracle", "finite state caps; no real-graph retries", "NOT_STARTED", "", "Agreement for identical action sets"),
        ("EXP-S3-01", 3, "Stratified trace replay sample (both vehicles, charge/no-charge, reserve boundary, rest overlap, terrain-sensitive)", "replay", "replay only; reoptimize affected keys only", "NOT_STARTED", "", "Per-change impact classification"),
        ("EXP-S4-01", 4, "Clean vs warm cache/resume matrix: 2 vehicles x nominal/changed thermal/terrain/reserve controls", "preparation_matrix", "small", "NOT_STARTED", "", "Digest/status/trace equivalence"),
        ("EXP-S5-01", 5, "Fixed-itinerary terrain replays: original Agadir sequences x stored/MA30/MA90 + blocked-arc diagnostics", "replay", "no new optimization", "NOT_STARTED", "", "First-failure mechanism per arc"),
        ("EXP-S5-02", 5, "Bounded speed-policy diagnostic: affected segments (2 directions) + 1 control, fixed + reoptimized", "targeted_solves", "<=6 solves", "NOT_STARTED", "", "Separate protocol label"),
        ("EXP-S6-01", 6, "Matched terrain ladder: 3 ODs x 2 vehicles x <=2 SOC x I0-I3 x MA30/MA90", "optimization", "<=96 new solves; standard 300s/1e6 + <=1 escalation 600s/5e6 per key", "NOT_STARTED", "", "Predeclared before solving"),
        ("EXP-S6-02", 6, "Reserve first-failure diagnostics: <=4 keys, q=2 vs q=1", "targeted_solves", "<=4 keys, <=1 escalation each", "NOT_STARTED", "", "Trace-supported mechanism"),
        ("EXP-S7-01", 7, "Physical/geographical sensitivities 7.1-7.3 (counterfactuals, charging, thermal, hourly weather, speed)", "optimization+replay", "<=~30 new optimization cells total after reuse", "NOT_STARTED", "", "Predeclared inventory before execution"),
        ("EXP-S8-01", 8, "Corrected Volvo two-site matched comparison: 56 labeled rows / <=34 distinct keys", "optimization", "standard + <=1 escalation per key; reuse compatible I2 records", "NOT_STARTED", "", "Paired deltas on jointly served only"),
        ("EXP-S8-02", 8, "Conditional full-panel rerun if Steps 2-4 invalidate certificates", "optimization", "<=136 distinct keys, one declared protocol", "NOT_STARTED", "", "Trigger: production correctness change affecting certificates"),
    ]
    write_csv("EXPERIMENT_INVENTORY.csv",
              ["experiment_id", "step", "description", "kind", "budget", "status", "output", "acceptance"],
              [list(e) for e in E])

    # ---------------- ARTIFACT_DEPENDENCIES ----------------
    deps = [
        ("results/final_evidence/tables/results/R-T37_matched_corrected_224_panel.csv", "table", "run_referee_2026_11_29_p3_authoritative_registry.py", "R-T37b coverage; Step1 recount; Steps 6/8 panels", "authoritative_baseline_frozen"),
        ("results/final_evidence/tables/results/R-T37b_corrected_224_coverage.csv", "table", "run_referee_2026_11_29_p3_authoritative_registry.py", "coverage claims", "authoritative_baseline_frozen"),
        ("results/final_evidence/tables/results/R-T34_reserve_sensitivity.csv", "table", "run_referee_2026_11_29_p1_families.py", "Step 4 margin-unit fix; Step 6 reserve diagnosis; R5 figures", "authoritative_with_known_unit_defect"),
        ("results/final_evidence/tables/results/R-T35_hot_thermal_family.csv", "table", "run_referee_2026_11_29_p1_families.py", "Step 8 thermal merge (superseded cell via R-T43)", "authoritative_partially_superseded"),
        ("results/final_evidence/tables/results/R-T38_combined_adverse.csv", "table", "run_referee_2026_11_29_p14_combined.py", "Step 8 thermal merge", "authoritative_partially_superseded"),
        ("results/final_evidence/tables/results/R-T43_corrected_hot_respiration.csv", "table", "build_mandatory_completion_packaging.py (M3 reruns)", "Step 8 canonical thermal precedence", "authoritative"),
        ("results/final_evidence/tables/results/R-T39_weather_expanded_comparison.csv", "table", "run_referee_2026_11_29_mandatory.py (M1)", "Step 7 weather audit; Step 8 consolidation", "authoritative"),
        ("results/final_evidence/tables/results/R-T40_dem_processed_comparison.csv", "table", "run_referee_2026_11_29_mandatory.py (M2)", "Step 5 diagnosis input; Step 6 panel design", "authoritative_negative_result_preserved"),
        ("results/final_evidence/tables/results/R-T41_vehicle_physics_sensitivity.csv", "table", "run_referee_2026_11_29_mandatory.py (M4)", "Step 7.1 sensitivity preservation", "authoritative"),
        ("results/final_evidence/tables/results/R-T42_limit_escalation_merged.csv", "table", "build_mandatory_completion_packaging.py", "Step 8 ladder merge (summary only, needs source attempts)", "authoritative_summary"),
        ("results/final_evidence/tables/results/R-T29_limit_witness_escalation.csv", "table", "closure campaign P0.3", "Step 8 source attempts for ladder", "authoritative"),
        ("results/final_evidence/tables/results/R-T27e_direction_blind_unlocked_missions.csv", "table", "referee 2026-11-28 P0", "Step 8 direction-blind recheck", "authoritative"),
        ("results/final_evidence/tables/results/R-T11_energy_grid_resolution.csv", "table", "historical q-grid runs", "Step 6.3 historical preservation", "historical_protocol_specific"),
        ("results/final_evidence/tables/results/R-T16_external_benchmarks.csv", "table", "benchmark compilation", "Step 7.1 provenance update", "supplementary"),
        ("results/final_evidence/tables/results/R-T23b_charging_identical_soc_interval.csv", "table", "charging taper campaign", "Step 7.2 charging reconciliation", "authoritative"),
        ("results/final_evidence/experiments/referee_2026_11_29/AUTHORITATIVE_SOURCE_REGISTRY.json", "registry", "2026-11-29 campaign + mandatory completion", "all consumers; Step 10 final registry supersedes", "authoritative_pending_role_noted"),
        ("results/final_evidence/manifests/release_manifest_sha256.json", "manifest", "executable_validation.py (generated last)", "CI release-manifest-verify; Step 10 regeneration", "authoritative_for_c89dd9a_bytes"),
        ("data/processed/multiroute/decision_graph.json", "data", "graph build (OSM 2026-11-06 snapshot)", "solver graph input; Step 10 archive hash", "tracked_input"),
        ("data/processed/multiroute/elevation", "data", "COP-DEM GLO-30 fetch (150 m, MA5)", "stored-terrain physics input", "tracked_input_baseline"),
        ("data/processed/multiroute/elevation_glo30_ma30", "data", "build_processed_dem_profiles.py", "MA30 physics input (Steps 5-6)", "tracked_input"),
        ("data/processed/multiroute/elevation_glo30_ma90", "data", "build_processed_dem_profiles.py", "MA90 physics input (Steps 5-6)", "tracked_input"),
        ("tests/fixtures/weather", "data", "Open-Meteo ERA5 fetches (pilot + expanded)", "weather fixture bytes; Step 4 byte-identity", "tracked_input"),
        ("configs/energy/pilot_scenarios.yaml", "config", "project", "pilot weather assignment", "tracked_input"),
        ("configs/energy/pilot_scenarios_expanded.yaml", "config", "build_expanded_weather_fixtures.py", "expanded weather assignment", "tracked_input"),
        ("src/morocco_etruck/optimization/reference_solver.py", "code", "project", "Step 2 state-key fix target", "to_be_corrected_step2"),
        ("src/morocco_etruck/optimization/label_setting.py", "code", "project", "Step 3 dominance/LIMIT fixes target", "to_be_verified_step3"),
        ("src/morocco_etruck/optimization/dominance.py", "code", "project", "Step 3 dominance analysis target", "to_be_verified_step3"),
        ("src/morocco_etruck/optimization/resource_transitions.py", "code", "project", "Steps 2-3 HOS transition target", "to_be_verified_steps2_3"),
        ("scripts/final_evidence/protocol_prepare.py", "code", "project", "Step 4 fingerprint completion target", "to_be_corrected_step4"),
        ("paper/", "manuscript", "author", "none (research index marks non-authoritative)", "non_authoritative_do_not_edit"),
    ]
    rows = []
    for rel, kind, gen, consumers, status in deps:
        p = ROOT / rel.rstrip("*")
        h = sha(p) if p.is_file() else ("glob_or_dir" if p.exists() else "MISSING")
        rows.append([rel, kind, gen, consumers, status, h])
    write_csv("ARTIFACT_DEPENDENCIES.csv",
              ["artifact", "kind", "generated_by", "consumed_by", "status", "sha256_first16_or_note"], rows)

    # ---------------- PROTOCOL AND BUDGET FREEZE ----------------
    recount = json.loads((CAMP / "BASELINE_RECOUNT.json").read_text())
    freeze = f"""# Protocol, status semantics and budget freeze — stepwise revision (Step 1)

Frozen: 2026-12-03. Baseline commit: `{recount['git_head']}` (reviewed commit
c89dd9ac2ccecbfcc1849adafa658a81543bb7f4). Working tree at freeze: clean except
the untracked instruction file `prompts/2026-12-03_referee_method_and_results_stepwise_revision.md`.

## Environment (recorded, not assumed)
- Python {recount['python']}; platform {recount['platform']}
- CPU 13th Gen Intel Core i7-13700 (24 logical cores), RAM 15.7 GB, workers = 1
  (all campaign runners are single-process)
- Packages: {json.dumps(recount['package_versions'])}
- Release manifest verified read-only at freeze: `VERIFIED ok n=838`
  (`results/final_evidence/manifests/release_manifest_sha256.json`,
  sha256 first16 = {recount['pinned_file_sha256']['results/final_evidence/manifests/release_manifest_sha256.json'][:16]})

## Status semantics (defined in Step 1, implemented in tables from Step 4)
Raw solver status is never a certification. Canonical certification categories:
`verified_feasible`, `restricted_discrete_infeasible`,
`feasible_incumbent_verified` (replay-verified witness, optimality NOT proven),
`unresolved_limit`, `replay_failed`, `input_failed`, `not_evaluated`.
- `operationally_served` requires solver OPTIMAL **and** discrete replay,
  continuous replay, action audit, schedule, HOS, daily-driving and
  speed-policy checks all true, with a persisted trace.
- On LIMIT: an incumbent that passes independent replay certifies modeled
  feasibility only (`feasible_incumbent_verified`); without a valid witness
  the cell is `unresolved_limit`. Unknown objective bounds are null, never
  fabricated.
- Energy-only search is reported separately: `energy_evaluated` boolean and
  nullable `energy_feasible` (null/blank = not evaluated). `SKIPPED` must
  never be aggregated as infeasible. (Baseline observation recorded for
  Step 4: R-T37 has energy_status=SKIPPED on all 224 rows and
  energy_feasible=False everywhere, include_energy_only=False.)
- Failed/absent traces carry null physical metrics (no zero-energy or
  initial-SOC placeholders); partial diagnostics are stored separately.
- Physical-only witnesses (fixed-trace replay) are distinct from
  discrete-certified solves.

## Budget policy (frozen for the stepwise revision)
- Standard optimization budget (verified from the code that produced the
  baseline panel): **300 s and 1,000,000 expansions** per cell
  (`run_referee_2026_11_29_p3_authoritative_registry.py`), ts=2 min, q=2 kWh,
  floor-drive/ceil-break, deadline 20 h.
- Escalation: at most **one** per material unresolved key, up to **600 s**
  and at most **5,000,000 expansions**; unresolved cells are retained, never
  retried without bound.
- Tiny oracle/fixtures (Steps 2-3): explicit finite state limits, no
  real-graph solver retries.
- Deduplication only by complete compatible physical + run identity
  (Step 4 fingerprint); never by scenario label alone.
- Every run records actual runtime, hardware, workers and caps.
- Historical 5-minute results remain a separate protocol; no mixing.

## Provenance rules
- Historical evidence under `results/final_evidence/` is immutable; new runs
  go to new directories (this campaign: `referee_2026_12_03_stepwise/`).
- `paper/` is **non-authoritative for current numerical evidence** and is
  deliberately untouched by this revision (author writes the manuscript).
- Known baseline defects carried forward (recorded in Step 1, fixed in
  their owning steps): R-T34 `reserve_margin_pp` stores fraction not pp
  (Step 4); reference-solver HOS state key omits three clocks (Step 2);
  preparation/registry identity incomplete (Step 4); Agadir terrain
  reversals unexplained at mechanism level (Step 5).
"""
    (CAMP / "PROTOCOL_AND_BUDGET_FREEZE.md").write_text(freeze, encoding="utf-8")
    print("PROTOCOL_AND_BUDGET_FREEZE.md written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
