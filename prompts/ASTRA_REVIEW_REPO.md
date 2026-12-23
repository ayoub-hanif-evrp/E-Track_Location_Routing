# E-Track | Repository-specific execution brief for Cursor

[ayoub-hanif-evrp/E-Track_Location_Routing](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing) · [inspected snapshot](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/tree/b217ec370e509928e494a627c1a9ada25efeacc5) · local branch **`astra_review`**

## Start here

Execute this brief in the repository. It supersedes the earlier generic ASTRA plan. Read the whole file once. Keep a short progress record with commands and evidence so a resumed session can continue. **Implement, run, inspect and deliver.** The author owns all manuscript and bibliography edits. Do not touch `paper/`, the submitted DOCX, old outputs, published tags or remote branches. Do not merge, push, publish or use paid compute.

The question is whether the three directional additions still enable service under consistent physics and verification, and how much reserve can be gained **without delaying arrival**. A smaller gain, no cooling-induced reversal, an inconclusive comparison or a corrected historical claim is a legitimate finding. Never tune an input, select a route, drop a negative case or loosen a check to get a preferred number.

| Work order | Deliverable that must exist before moving on |
|---|---|
| 0. Preserve and recount | Frozen inputs intact, historical counts reconciled, issues log, first regenerated plots from existing evidence clearly marked historical |
| 1. Check the actual code paths | Reproducible speed, slope, charging, HOS and TRU tests. Resolve which changes affect simulation versus only plotting or metadata |
| 2. Establish a common primary panel | 136 explicit classifications linked to 224 policy rows. Trace replay first, solve where required. Give bounds if any are unresolved |
| 3. Obtain the most useful new evidence | No-delay reserve experiment, paired departure cases, terrain and speed stability, additional site alternatives and thermal accounting |
| 4. Release | Validated figures, precise tables, offline gallery, commands, traceable results and limitations |

**First deliverable.** On this branch, complete the read-only recount, correct the taper and missing-value previews in an isolated renderer, and run the U2 pilot through the new speed and charge checks. Keep these artifacts useful even if a large campaign is interrupted. Continue automatically through the remaining work. If time or memory is tight, defer the balanced extension, continuous-only speed bracket and synthetic temperature sweep before compromising the primary verification or fixed-stop reserve tests.

**Avoid wasted work.** No wholesale solver rewrite. No new campaign of 17,408 independent runs. No rebuilding all archived packs. No new “final” ledger on top of older ledgers without a runnable numerical check. Do not inherit the historical 84/119 solve budget or its STOP notes as instructions for this new study. Keep the new work separate and do not quietly change the scientific meaning of historical runs.

## 0. Safe start and working paths

Run `git status --short --branch`, `git rev-parse HEAD`, `git remote -v`, `git branch -a --list '*astra_review'` and `git worktree list` before writes. Verify this is the intended repository. Compare the current code to the inspected snapshot if different. Use the author's current intended project tip, never reset it to the inspected SHA. Follow applicable project instructions. Preserve existing edits, ignored local graph data and historical evidence.

- For a clean intended checkout, create the branch with `git switch -c astra_review`. An untracked copy of this brief alone is fine. If the branch exists, inspect it and resume safely. If other work is in progress, use a separate worktree from the intended commit if that preserves the necessary project inputs. Do not stash, discard or carry unrelated changes. Confirm `git branch --show-current` is exactly `astra_review`.
- Put new tracked scripts in `scripts/astra_review/`, tests in `tests/unit/test_astra_*.py` and parameters in `configs/astra_review/`. Prefer small compatible changes in existing modules where a shared fix is necessary. Keep legacy semantics available through explicit options. Use `artifacts/astra_review/<run_id>/` for generated results. This directory is ignored by Git. Provide the author an actual local release directory and ZIP, with exact paths. Never assume an ignored file will travel with a commit.
- Treat `results/final_evidence/` as a read-only historical dataset. Do not run its wholesale regeneration, packaging, catalog, normalization or publication scripts against their defaults. Some write into the frozen tree. In particular `scripts/final_evidence/publication_viz/build_all.py` can delete PNGs. Use separate output paths even for previews. Protect tracked and untracked author assets. Save pre/post status and a digest inventory.
- Use the existing Python 3.12 environment when compatible. Otherwise make a dedicated virtual environment and use `python -m pip install -r requirements-lock.txt` then `python -m pip install -e ".[dev,dem,extract]" --no-deps` as in `.github/workflows/full-reproducibility.yml`. Check imports, including optional mapping dependencies, before long runs. Record dependencies added for visualization separately. Keep the core solver usable offline.

### Graph and regression checks

The root README's old warning about the v1 release is stale for v2. I retrieved the [v2 archive](https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip) and verified its **22,792,404 bytes**, archive SHA-256 `9c55942a9c0ae7958ab1a0df18e54acb1edcb443e3e598e42e6c318359cadc1a` and all three member hashes against `data/metadata/multiroute_graph_archive_pin.json`. Check local members first. If missing, use the pinned restoration command. If present but different, preserve them separately and work in an isolated checkout. Never bypass a mismatch.

```bash
python scripts/final_evidence/restore_multiroute_graph.py --check-only
# Only if restoration is needed, then recheck
python scripts/final_evidence/restore_multiroute_graph.py --pin data/metadata/multiroute_graph_archive_pin.json --url https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/releases/download/multiroute-graph-v2/multiroute_graph.zip
python scripts/final_evidence/restore_multiroute_graph.py --check-only
```

From the repository root, before code changes, create the verification directory and capture the following commands' results. Use distinct report paths after changes. Follow CI for the full unit and integration checks at the end.

```bash
python -c "from pathlib import Path; Path('artifacts/astra_review/base').mkdir(parents=True,exist_ok=True)"
python scripts/final_evidence/verify_release_manifest.py --git
python scripts/final_evidence/validate_final_evidence.py --json artifacts/astra_review/base/validator.json
python scripts/final_evidence/smoke_reproduce.py
python -m pytest -q tests/unit/test_closeout_a4_a5_cache_and_reuse.py tests/unit/test_closeout_b3_station_authorization.py tests/unit/test_fc_admission.py tests/unit/test_multiroute_speed_and_grid.py tests/unit/test_charging_taper_and_hos.py tests/unit/test_publication_energy_account.py tests/unit/test_resolved_provenance_negative.py
```

Check where the smoke script writes its ignored log and preserve an existing copy. A historical hash manifest can legitimately differ for changed source files on a new branch. Record the baseline and exact diff. Do not regenerate it to hide changes. A green frozen validator alone says nothing about new calculations.

### Evidence map

The following shorthand is for this brief. Resolve paths relative to the repository root.

| Alias | Path |
|---|---|
| FE | `results/final_evidence` |
| T | `FE/tables/results` |
| PV | `FE/experiments/publication_validation_2026_12_13` |
| FC | `PV/focused_closure_2026_12_14` |
| CL | `FE/experiments/referee_2026_12_07_closeout` |
| S | `scripts/final_evidence` |
| V | `S/publication_viz` |
| E and O | `src/morocco_etruck/energy` and `src/morocco_etruck/optimization` |

Read `FE/FINAL_AUTHORITATIVE_SOURCE_REGISTRY.json`, `FC/KNOWN_LIMITATIONS.md`, `FC/FINAL_HANDOVER.md` and `V/paths.py` first. Do not treat `archive/historical_results` or `paper/figures` as authority. The inspected tree contains 31 publication PNGs, despite older 17- and 25-figure descriptions. Inventory actual outputs by filename and content, not old numbering.

**Cheap first task.** Save this tested read-only check as `scripts/astra_review/recount.py` and run `python scripts/astra_review/recount.py` from the project root. Capture stdout. Extend it into explicit tests and CSV exports. Do not use optimized Python with assertions disabled. It checks historical files, not the simulation itself.

```python
import csv, hashlib, json
from collections import Counter, defaultdict
from pathlib import Path

root = Path("results/final_evidence")
def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

panel = rows(root / "tables/results/R-T37_matched_corrected_224_panel.csv")
union = {r["od_id"]: set(filter(None, r["station_keys_on_union"].split(",")))
         for r in rows(root / "dataset/od_station_keys_on_union.csv")}
keys, projected = {}, defaultdict(set)
for r in panel:
    k = (r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["infra_tag"])
    assert r["operationally_served"] in {"True", "False"}
    outcome = (r["operationally_served"] == "True", r["objective"],
               r["min_soc"], r["arrival_soc"])
    assert keys.setdefault(k, outcome) == outcome
    sites = {x.removeprefix("y_") for x in r["installed"].split(",") if x}
    projected[k[:3], tuple(sorted(sites & union[k[1]]))].add(outcome)

assert len(panel) == 224 and len(keys) == 136
assert all(len(v) == 1 for v in projected.values())
base = {k[:3] for k in keys}
print("policy rows, physical keys, projected local cases", len(panel), len(keys), len(projected))
print("possible local cases over all site sets", sum(2**len(union[k[1]]) for k in base))
for tag in ("I0", "I1", "I2", "I3"):
    group = [v[0] for k, v in keys.items() if k[3] == tag]
    print(tag, sum(group), len(group))
b3 = rows(root / "experiments/referee_2026_12_07_closeout/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv")
assert len(b3) == 97
for r in b3:
    assert hashlib.sha256(Path(r["trace_path"]).read_bytes()).hexdigest() == r["trace_sha256"]
fc = root / "experiments/publication_validation_2026_12_13/focused_closure_2026_12_14"
pairs = rows(fc / "g2_unlocks/STRICT_INFRA_UNLOCKS.csv")
print("hashes verified", len(b3), "transition classes", Counter(r["claim_level"] for r in pairs))
for r in pairs:
    actions = json.loads(json.loads(Path(r["b3_trace_path"]).read_text(encoding="utf-8"))["action_trace_json"])
    print(r["pair_id"], [(a["action_type"], round(a["dt_s"]/60, 2))
                         for a in actions if a["action_type"] != "DRIVE"])
```

On the inspected snapshot the 224 rows yield 136 physical keys, 97 served, 39 negative. All 97 B3 files matched their recorded hashes. The 34 distinct vehicle/OD/SOC cases give 20, 24, 26 and 27 served at I0–I3. Re-expansion gives 36, 40, 44 and 46 out of 56. Verify the physical key also fixes 5,300 kg, cool weather, 10% reserve, refrigeration on, zero respiration, 2 kWh, 2 min and the same terrain and model. Keep all new experimental dimensions in any new key. **Historical totals are comparison values, never required corrected outcomes.**

## 1. Fix the highest-risk issues before spending solver time

### 1A. Establish the actual speed rule and repair its identity

This is the first technical gate. **Do not implement another adaptive-speed algorithm.** The project already has one. Follow the active call chain.

1. `configs/optimization/multiroute_pilot.yaml` defaults adaptation off. `S/protocol_prepare.py:prepare_mission` defaults `speed_patch=True` and calls Stage C's imported patch. `scripts/run_high_impact_realism_sprint.py:_patch_realistic_speed_policy` sets peak adaptation on, continuous adaptation off, and a 40 km/h floor by default. All historical R-T37 rows record `speed_patch=True`. `S/run_closeout_c3_adaptive_climb.py` writes a literal `production_adapt_flag=False`. Neither a flag in a CSV nor that hard-coded diagnostic proves what executed.
2. `O/multiroute_physics.py:MultirouteMissionContext` stores `ctx.speed_policy` and resolved adaptation fields. Around lines 460–464 of `S/protocol_prepare.py` the preparation digest looks under `ctx.cfg.speed_policy`. Instrument the live context to check for missing or constant hashes. In the new identity schema hash the actual policy, effective peak/continuous flags, floor, cruise and per-edge effective speed inputs. Fail on absence or contradictory settings. Inspect `O/drive_table_cache.py` separately. A bad provenance digest does not by itself prove that drive tables were wrongly reused.
3. Use the same `prepare_mission` pathway as the evidence. Capture the resolved policy from the loader, graph, drive-table builder, `E/transitions.py`, `O/arc_preprocessing.py` and `O/multiroute_replay.py`. Emit commanded/achieved speed, adaptation flag, wheel kW, limit, distance, duration, weather and power margins at microsegment resolution. Test on `casa_agadir` and `agadir_casa`, both vehicles, including arcs `4cdd8ccfa29a6839` and `de460fd517a844be` where present. Use one flat unaffected control.
4. Compare explicit fixed, peak-adaptive at 40 km/h minimum, and a continuous-only diagnostic. Use the existing `max_power_feasible_speed_mps` path. Do not allow a 1 km/h fallback. A floor for slowing on a climb must never increase an already slower command. Recompute all drive time, energy, auxiliary, TRU and duty effects. Confirm the policy reaches both solve and replay. Check cold/warm caches and reversed run order. Save `speed_policy_audit.csv` with both the boolean setting and observed number of slowed segments.
5. `prepare_mission` temporarily replaces a module loader and clears `stage_c._PREP_CACHE`. Its lower-level `scripts/run_stage_c_hos_national.py:_prepare_one` has a different key. Do not parallelize monkey-patched preparation in threads. Keep process isolation and unique temp files, or replace the patch with explicit typed inputs covered by regression tests. `scripts/run_paper_scientific_results_campaign.py:_temp_demand_cfg` currently writes under the old output directory. Route ASTRA temp work into the run directory. Never key a scientific result on a short mission filename.

**Decision.** If the correct adaptive policy already ran, retain it and report fixed speed as a counterfactual. If the historical mode cannot be established, show both explicitly. Version all affected identities in either case. Never change a historical digest retroactively.

### 1B. Resolve grade geometry in the actual drive path

`E/traction.py:grade_angle_rad` currently clamps the elevation ratio and takes asin. `O/arc_preprocessing.py` uses stored lengths and in places recomputes 2-D geodesic lengths. Trace lengths through `road_network.py`, `E/terrain.py`, `E/transitions.py` and both solver and replay. Determine what the denominator means per code path. Save a worked segment from each path.

- For horizontal ground length dx, use `theta = atan2(dz, dx)`, `grade = dz/dx` and along-road distance `ds = hypot(dx,dz)` consistently for work and travel time. Keep horizontal chainage for DEM sampling. Where input is already along-road length, a valid `asin(dz/ds)` is appropriate. Never adjust twice or change just the angle while silently mixing distances. Keep reference, physical and cost distances separately defined.
- Flag missing samples, join discontinuities, extreme short grades, nonpositive spacing, bridges, tunnels and ramps. No favorable clipping, manual flattening or silent DEM substitution. Test a 10 m rise over 100 m horizontal, reversed geometry, zero elevation, downhill headroom, reserve violation before recovery and `grade work = mass × g × dz` with other forces removed.
- Read the existing `data/processed/multiroute/elevation{,_glo30_ma30,_glo30_ma90}` profile directories. Inspect `S/build_processed_dem_profiles.py`. The 30 m sampling and centered ±15/±45 m windows mean a nominal MA30 window can contain only the center sample. Record effective sample counts, smoothing versus resampling differences, ascent/descent, length-weighted grade percentiles, quality flags and offending lengths. Validate that the arrays actually differ. No blanket redownload of all DEM tiles.
- Preserve legacy geometry under a named version. If physics changes, propagate the new length convention through power-adaptive speed, energy, time, tables, cache keys and replay. Rerun affected cases. An independent alignment or road survey is required to resolve pavement validity. Without one, report profile sensitivity.

### 1C. Fix the charging figure and audit delivered charge

**Confirmed plot defect.** `V/fig_pack_25.py:fig_f08` around lines 534–535 hard-codes two `np.where` curves beginning at 80%. `E/vehicle.py:conservative_ccs_taper_factor` implements a shared normalized curve with values 1.00 through 60%, 0.70 at 80%, 0.35 at exactly 95% and 0.20 just above 95%. The last discontinuity deserves an explicit boundary test and a modeling note. Do not change the solver to match the incorrect drawing. Retire the fabricated curves from the new output.

- Export the exact function at every breakpoint and immediately either side. Show one normalized curve where identical. At 70% SOC the production factor must equal 0.85 in the historical test, while the old drawing shows 1.00. Show absolute kW only with actual site/vehicle caps and labeled electrical boundary. Stage C passes 350 kW. The pilot YAML lists efficiency 0.95 and 20 cents per grid kWh. The realism script uses `ROAD_CENTS=100.0` while the pilot default differs. Verify **resolved** station power, price, road cost, derating order, CCS ceiling and efficiency for each case. Vehicle ceilings of 400/350 kW do not imply two different effective rates at the same capped site.
- Trace `O/problem.py:charge_duration_steps`, `O/resource_transitions.py:apply_charge` and `E/vehicle.py:tapered_battery_charge_minutes`. Search uses discrete capacity and SOC. In `O/multiroute_replay.py:continuous_replay_multiroute` a CHARGE with `steps` uses that time directly. Add an independent deliverability check from continuous pre-charge SOC, true usable capacity, charger limits, loads and the actual taper. Check requested inflow fits duration and headroom before any saturation clamp. Never silently shrink an impossible charge. Keep planned time, minimum delivery time, actual net gain, grid kWh, losses and stationary consumption separate.
- First reproduce the declared gross-inflow model independently via piecewise integration, checking the existing 40-midpoint approximation. Also compare a load-coupled sensitivity where `dE/dt = P_batt_in(SOC) − P_aux − P_TRU`. Count loads once. Test zero effective power, near-full SOC, overlong and deliberately shortened actions. Recompute clocks after any corrected duration. Trace the different temperature sources for WAIT and CHARGE in continuous replay, including the first weather point fallback and `inst.tru_mean_w`. Use a consistent stated convention, especially when replacing waiting with charging.
- Audit `T/R-T23b_charging_identical_soc_interval.csv` against the 2-minute B3 traces. It labels a 5-minute discrete comparison. In U2 the recorded SOC change 0.4521144 → 0.7132553 times 600 is about 156.685 kWh net. The action buys 158 kWh gross. Explain which integral each reported comparison uses. Export separate fixed net-SOC and fixed gross-inflow rows. Do not mix their durations.
- Test matching manufacturer benchmarks in a separate fixture. [Volvo Morocco](https://www.volvotrucks.ma/fr-ma/trucks/electric/volvo-fh-electric.html) lists 20–80% in 65 min at 350 kW CCS. The [eActros 600 sheet, page 5](https://www.mercedes-benz-trucks.com/content/dam/brandhub/markets/gb/files/product-sheets/eActros-600-product-sheet.pdf.coredownload.pdf#page=5) describes roughly 60 min at up to 400 kW under favorable conditions. Match versions, SOC basis and current limits. Report deviations. One endpoint cannot calibrate and independently validate an entire curve.

### 1D. Make solver and certificate use identical admissibility rules

- `scripts/run_final_operational_correction.py:evaluate_mission_operational` clones the template with the route mask, sets `hos_in_search=True`, adjusts the wait bound and assigns rest nodes. `S/witness_certify_declared_infra.py:certify_witness` constructs its own clone. `O/multiroute_adapter.py:clone_physics_instance_for_subset` does not explicitly carry all HOS fields and `O/problem.py` defaults HOS off. Compare the exact serialized solver and verifier instances. Build a single operational-instance factory with explicit masks, active sites, rest eligibility, HOS limits, charging flag, deadline, objective and numerical policy. Preserve an independent chronological check. Confirm the solver's chosen path uses only allowed arcs.
- In `O/replay.py:replay_solution` the CHARGE branch re-applies the quantum through `apply_charge`, while continuous replay uses supplied steps when present. Assert the re-derived action duration agrees with stored steps and separately check physical delivery time. Test a valid action with its stored step count decreased by one. Inspect actual enforcement of break eligibility and duty transitions. If replay omits a constraint, add a separately tested audit. Never treat an adjusted schedule as verification of the original one. Report discrete, physical, authorization, duty and energy-balance checks separately. B3's `verified_feasible_witness` and `verified_discrete_feasible` are separate fields. Require both for the new primary classification.
- Solver actions are in `solver_action_trace_json` with `type`. Physical action records are in `action_trace_json` with `action_type`. Validate schemas and one-to-one order. Never authorize a station from an observed charge or feed the wrong schema to the verifier. A malformed or empty action list fails admission.
- Check the 270/45/540 min boundaries, 46 min grid representation, daily versus elapsed 20 h, interrupted and ineligible rest, charging plus residual wait and repeated charges. Explain U5's 266.2 min physical drive against summed grid drive steps. The FC HOS-off sentinel is one **itinerary** that fails full replay. The mission itself has a successful HOS-on case. Do not claim a coverage loss from the sentinel alone.
- `O/multiroute_replay.py` starts from `inst.E_truck_init / usable`. Retain legacy replay and add a separately named exact-departure audit. For Volvo 50%, distinguish 237.5 kWh physical, 238 historical and 236 conservative at q=2. The discrete capacity is 474 versus 475 kWh usable. Carry the existing `legacy_round` and `conservative_floor_q` treatments separately. Verify no artificial energy supports a new positive. Track cumulative rounding loss and time padding per action.
- Reuse `O/independent_oracle_nonlinear.py`, `tests/unit/test_closeout_b2_nonlinear_oracle.py`, `test_stepwise_step2_hos_reference.py` and `test_dominance.py`. Confirm the 38 archived fixture agreements. Extend with actual charge/partial-wait edges, a timeout without an incumbent, an ineligible stop, shortened charging and any changed state. Test conservative dominance against a tiny unpruned enumerator on affected cases. Track elapsed time, memory, labels expanded/generated/dominated, queue high water mark and actual termination. A historical `OPTIMAL` string is insufficient for a current minimum-cost or maximum-margin claim.

### 1E. Correct the refrigeration outputs

`V/fig_pack_25.py:fig_f24` groups R-T17 off/on rows and takes the first value without requiring a complete trip. `FC/g4_thermal/THERMAL_COOL_RT17_PAIRS.csv` contains Volvo `casa_marrakech` at 50% with both outcomes INFEASIBLE and 0.0 in the energy column. Show “Neither served” in a status table and no kWh point. `FC/g4_thermal/THERMAL_TS1_ENERGY_SEMANTICS.csv` explicitly marks the one-minute total unavailable. A raw zero in that series is not a total.

Use `O/multiroute_replay.py` with `emit_trace=True`, require `extras.trace_complete` and sum `E_refrig_drive_kwh + E_refrig_stationary_kwh`. Independently reconcile per-action `E_refrig_kwh` for DRIVE, CHARGE, WAIT using `V/energy_account.py:account_trace` where compatible. Audit `S/run_fc_thermal_matched.py` and `S/run_fc_necessary_remainder.py` for lossy exports. Keep separate drive, charge, wait and total fields, missing reason, route ID and evidence path. Reject ambiguous duplicate pairs and missing components. Avoid `or 0` and blanket `fillna(0)`. Save both the complete solver actions and continuous outputs on new runs.

## 2. Reconcile one common panel

**Important correction to the earlier review.** `FC/g2_unlocks/FC1_SUMMARY.json` says seven strict and zero strict common-protocol. `S/run_fc_unlock_common_protocol.py` counts **disjoint classes**, as explained in `FC/g2_unlocks/UNLOCK_MECHANISM_REPORT.md`. The second label is the fallback class for a fresh match with residual-era mismatch. All seven CSV rows are `STRICT_INFRA_UNLOCK` with both compatibility flags true. Zero in that subclass is not evidence of seven failed checks. Do not “fix” it to seven. Add unambiguous fields `strict_total`, `strict_residual_identity_match`, `strict_fresh_only` and `unresolved`. Test they reconcile from row predicates. The full-panel preparation question remains.

1. Build `panel_index.csv` from `T/R-T37_matched_corrected_224_panel.csv`. Map the 224 policy rows to 136 unique keys with `vehicle_key, od_id, soc_frac, payload_kg, infra_tag` under the fixed protocol. Use the step-4 semantics overlay for unevaluated energy-only fields. Never turn SKIPPED into infeasible. Link `CL/phase_b/certification/B3_SERVED_KEY_CERTIFICATION.csv`, `PV/residual_2026_12_13/g1_identity_negative/NEGATIVE_CERTIFICATION.csv` and FC's seven pairs. Require exact joins, no label inheritance by filename. Identify absent files and discrepant fields.
2. Freeze the ASTRA input schema, chosen primary settings and sensitivity variants **before comparing coverage**. Record graph bytes, selected path and arc mask, DEM bytes, applied vehicle, weather points and hours, fridge, load, SOC and init rule, numerical grid, speed parameters, station powers, model version, constraint and solver versions. Include date, source, units and provenance of every parameter. Distinguish physics, allowed actions, installed treatment, objective, attempt limits and evidence identity. Use `S/resolved_input_provenance.py`, `S/evidence_reuse.py` and `S/fc_admission.py`. Check for empty effective station power maps, wrapper-derived statuses and differences in digest schema. Never compare hashes from unlike schemas directly.
3. Prepare once per distinct physical setup, then clone the actual operational instance by allowed station set. First replay all stored B3 actions against the resolved corrected setup. Keep the original and newly verified trajectories. Where replay fails, preserve the failure and solve again before deciding mission status. For negative cases with changed inputs, ambiguous historic termination or missing evidence, run fresh search to exhaustion or explicitly report the limit. Capture the true terminal path in `O/label_setting.py:solve_mrls`. Distinguish empty queue from time/expansion cap. Reuse negative evidence only under proven identical constraints and complete termination evidence. Include which label/frontier statistics support it.
4. Produce `panel_results.csv` with exactly one disposition per planned key. Use `F` for a verified itinerary, `I` for exhausted restricted-model infeasibility and `U` for unresolved. Store a detailed reason such as limit, invalid input, replay rejected, missing evidence or not run. A limit with a verified solution establishes feasibility only. Any apparent negative inconsistent with a new feasible witness must be reopened. Preserve all attempts separately. Report the first violation per rejected plan and aggregate search rejections without treating them as proof of a unique cause.
5. Group by portfolio and vehicle. Report F/I/U with the original denominator N, coverage interval `[F/N,(F+U)/N]` when needed, and actual paired gain/loss cases. Recompute I3 minus I0 before rounding. Recheck nesting, unchanged non-infrastructure inputs, newly authorized station actually charged at and no unrelated policy changes. Keep the physical 34-case denominator primary and the 56-row policy denominator secondary. Do not pool replays and reoptimization or invent population confidence intervals.

Use the historical 300 s / 1,000,000-expansion standard and a documented escalation up to 600 s / 5,000,000 for material unresolved comparisons unless a measured resource constraint calls for different recorded limits. `S/protocol_prepare.py:evaluate_prepared` has shorter defaults, so pass limits explicitly. Benchmark first, estimate wall time from measured setup and solve costs, save atomic checkpoints and resume only on matching inputs. No repeated unchanged timeout loops. If blocked, finish independent work and supply exact remaining cases and commands.

## 3. Prioritized scientific results

### A. Reserve recovery within the same stop — first new experiment

This is the best immediate use of the archived itineraries. Four have no explicit wait. Three have charge followed by waiting. These are historical facts from the action traces, not predictions about new feasibility.

| ID | eActros mission | Starting SOC | First served | Charge + wait | Maximum original stationary budget |
|---|---|---:|---|---:|---:|
| U2 | Casablanca → Agadir | 80% | I1 | 30 + 16 min | 46 min |
| U5 | Casablanca → Tangier | 80% | I2 | 10 + 36 min | 46 min |
| U7 | Agadir → Casablanca | 80% | I3 | 16 + 30 min | 46 min |

- Revalidate all seven transitions. For each unchanged witness, pin drive arc IDs, stop location, arrival time at the stop and original destination deadline. Enumerate admissible replacement CHARGE quanta from the arrival label through headroom using `O/resource_transitions.py:apply_charge`. Derive a fresh action with consistent steps, cost, grid energy and stationary drain. Generate a legal remaining WAIT through the same action set as `O/label_setting.py`. No second burst. Never just edit a serialized duration or convert minutes to kWh at constant power.
- Reject actions that miss the driver break or add any physical arrival delay in the no-delay experiment. Independently replay the whole suffix and audit the minimum before, during and after the stop. Increased energy can reduce regenerative headroom. Retain the original as a feasible option. For each case choose the highest replayed minimum SOC, then least grid energy, then shortest time. Report whether 15% minimum SOC can be achieved on that fixed route at zero delay. Save every trial, including failures and ties.
- For all transitions compare original cost-ranked, earliest-arrival and best minimum SOC under the original elapsed deadline. If a full reroute is needed, preserve elapsed time and running minimum in any dominance comparisons. A grid deadline in rounded steps may exclude physically on-time routes. Report the constraint actually enforced. Label fixed-sequence optima separately from best found after rerouting. Do not report global optimality without proof. Extend with +5/+10/+20 min for cases below 15%, recording realizable grid times. Reoptimize the 15% reserve across the full primary panel where the local cases are reusable. Preserve the earlier four selected cases separately.
- Output `reserve_flexibility.csv` with original and new margin in percentage points and kWh, baseline and added grid kWh, physical elapsed difference, minimum location, change in charge/wait, routing scope, verification and bound. Rebuild the full minimum-margin distribution. The historical 21/97 below five points describes selected plans only.

### B. Starting energy and the exact contribution of each site

The original mixed policy changes only `casa_agadir`, `casa_marrakech` and `marrakech_agadir` at 50%. Report these six truck–direction cases at both starting SOCs. Historical counts are 4/6 → 6/6 at 80%, 0/6 → 2/6 at 50% from I0 to I3. Show the four paired cells and identify where starting charge alone works, sites alone work, either works, both are needed, neither works, or a case is unresolved. Distinguish already feasible and nonmonotone cases. Repeat with all 14 directions at both SOCs where feasible. This extension has 224 **distinct** scenarios, unlike the old 224 policy rows. Show the added departure kWh and do not claim equal cost of interventions.

**Efficient nine-site enumeration.** `FE/dataset/od_station_keys_on_union.csv` has at most three directionally accessible station keys per OD. I projected the historical installed sets onto these keys. The 136 cases collapsed to **50 local settings** with zero differences in recorded service, objective, minimum and arrival SOC inside each group. Across all nine-site portfolios the analogous estimate is **110** local settings for the 34 base cases or **164** for the balanced 56. This is a planning estimate and a testable equivalence hypothesis.

- Generate the 512 global subsets from the nine retained directional IDs. Check each against `configs/optimization/paper_scientific_portfolio.yaml` and prepared templates. Keep installation IDs `y_*` distinct from station node keys. `O/multiroute_placement_evaluation.py:active_keys_for_installed` must be authoritative. Cross-check the CSV, current masks and `FE/dataset/od_candidate_accessibility_long.csv`. If a candidate lacks a valid mapping, report it and resolve before comparing sites. No fake proximity snaps.
- For each base case group subsets only when their fully resolved operational instances are identical except reporting names and global site IDs. Verify station keys, powers, permissions, graph, masks, rest nodes, demand, cost, objective and every future-relevant resource. Check by direct paired solves across representative equivalent subsets including a negative, a charged success and a no-station OD. A mismatched group must be split. With verified independence of missions and no shared capacities, solve each local problem once and expand to portfolio rows. Never transfer unverified optimality. Do not give a global location cost to an individual route.
- Extend `S/witness_certify_declared_infra.py` with an explicit installed-set interface. Its current `installed_ids_for_infra` accepts just I0–I3 and defaults unknown labels to an empty set. Reject unknown IDs explicitly. For each expanded positive row verify station authorization against its declared global portfolio. Keep trace hashes and the local-to-global crosswalk. Reuse only within one physical scenario family and evidence level.
- At minimum complete 1 empty + 9 single + 36 pair + 84 triple portfolios, then all 512 using the validated reduction. Report each size's spread, all leaders and ties, the original ladder rank, its six possible orders, leave-one-out and per-site gains. Differentiate unresolved competitors and use bounds on ranks. Evaluate leading triples and the original triple under alternative terrain/speed treatments. Show ties or rank reversals honestly. Do not infer national demand or grid/site capacity.
- Save `portfolio_map.csv`, `portfolio_scores.csv` and `three_site_comparison.csv`. Include the count of actual preparations, replays, solver calls and expanded evaluations. Do not sell 17,408 expanded rows as independent optimizations.

### C. Terrain stability, thermal response and supporting tests

1. **Terrain × speed.** Run `stored`, `glo30_ma30` and `glo30_ma90` crossed with explicit prescribed and peak-adaptive policies on the same 136 original cases. These are 816 planned rows including the primary slice. Reuse only within proven equivalence classes. First prioritize the seven transitions, remaining I3 failures and critical Agadir arcs. Then complete the panel. Report I0–I3 counts and paired gain uncertainty per slice. Reoptimize separately from holding actions fixed. Compare against `FC/g3_terrain` and `CL/phase_c/c4`. The historical 20 reoptimized, 16 fully matched and 18 replay cells are different cohorts. Do not pad denominators. Flag any gain that depends on one processing choice.
2. **Refrigeration.** Recreate the two complete cool on/off pairs, the infeasible Volvo control and the four hot one-minute solves of `S/run_fc_necessary_remainder.py:run_thermal_ts1` under isolated outputs. Reuse authentic full traces if available. The +2 minute hot differences already persisted at one minute. The missing evidence is complete TRU energy, joint elapsed time, smaller energy quantum and generality. On the seven transition successors and both vehicles on the three low-SOC directions at I3, compare cooling off, transmission and transmission plus respiration under both actual cool and hot fixtures. Keep off-only, on-only, both, neither and unresolved categories. Emit paired changes only on comparable trips. Distinguish identical decisions from rerouted solutions. Expand matched cooling-only contrasts across the panel after recording cost.
3. **Thermal physics.** Use `configs/energy/pass2_tomato_firm_ripe.yaml` and `E/refrigeration.py`. Trace weather through `E/weather.py` and the actual fixture loader. Export dates, locations, ambient temperature, wind, humidity where used, station mapping, assumptions, COP and hourly exposure by action. Check whether the first weather point is used at every stop. Treat `warm` as unsupported unless separately implemented. The current preparation rejects it. For optional synthetic 10/20/30/40 °C sweeps, use a distinct protocol and preserve historical fixture guards. Hold nonthermal weather effects constant within pairs. Check 9 °C setpoint, 80 W/K and COP implementation. Validate respiration scaling with [UC Davis](https://postharvest.ucdavis.edu/produce-facts-sheets/tomato), e.g. 7.5 × 122 × 5.3 × 4184 / 86400 ≈ 235 thermal W at the stated proxy. Report proxy limits and airflow/solar assumptions. Do not invent measured cold-chain data. Split charger derating from thermal stress.
4. **Numerical resolution.** Use the existing integer grid. Compare (kWh, min) = (2,2), (1,2), (2,1), (1,1) first on transitions and classification-sensitive cases, then (1,1) against the whole primary panel subject to budget. Do not pass `0.5` into an integer-kWh solver. Use continuous replay and convergence of independent integration for sub-kWh sensitivity. Full half-kWh search would require deliberate integer rescaling and separate verification. Record lost fractions by action and test resegmentation of an unchanged physical path.
5. **Ablations.** Reuse `FC/g2_design_mechanism/MATCHED_MODEL_ABLATIONS.csv` as a locator, not a new matched sample. Compare the full model against one change at a time for HOS, taper, cooling, flat terrain, speed policy and route flexibility. Run actual HOS-off optimization on the transition/failure cohort, expanding if feasible. Do not count an energy-only pass of a fixed witness as a fresh solve. Preserve the direction-blind topology counterfactual as non-executable where flagged. Use a separately labeled constant-kWh/km baseline to measure disagreement. Provide gains, losses, timing, route switches, tested membership and costs by contrast.
6. **Other prior studies.** Audit `T/R-T28c_authoritative_payload_envelope.csv`, `R-T41_vehicle_physics_sensitivity.csv`, `R-T43b_merged_thermal_adverse_step8.csv`, the Step 7 physical controls and CL D1–D4 evidence. Preserve the 64-cell membership, including 15 served, 48 negatives and one historical limit. Reevaluate affected cells after changed physics. Match 5.3/10/15 t, the 85% charging case, equal dispatchable energy, drag, rolling, propulsion efficiency and auxiliaries to their baselines. Do not assign a continuous payload frontier. Record untested cells. Avoid unrelated reruns.
7. **External checks.** Use `FC/g5_energy` and `FC/g5_external`. Compare to compatible independently measured energy, charge or grade records only if available and licensed. Quantify bias and error in physical units for matched observations. Keep [Copernicus surface heights](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM), [road-grade processing literature](https://doi.org/10.1016/j.trc.2018.05.004) and [thermal model measurements](https://doi.org/10.1016/j.ijrefrig.2025.04.026) in their appropriate roles. No claims of field validation from software checks. Explain candidate rejections, Oujda exclusions, path choice, anchors, actual HGV-access limits and unresolved assumptions in the technical data dictionary.

## 4. Figure production — make the results immediately readable

Use a new data-driven renderer under `scripts/astra_review/`. Reuse the existing colors, directed geometries and trace accounting where correct. Read `V/style.py`, `V/paths.py`, `V/geo.py`, `V/access_geom.py`, `V/fig_pack_25.py` and `V/energy_account.py`. The frozen renderer reads legacy data through module constants. Call reusable functions with explicit data and paths. Do not point a renderer at historical CSVs after a corrected run or use old constants in calculated labels.

**Build two separate galleries.** First build a small historical preview directly from saved data while preparing the model checks. It must say “Historical reproduction” and use the corrected *representation* of existing measurements. Then build the release gallery solely from the approved new ledger. Every chart must have one question, a short answer generated from its own data, a denominator, and links to the exact CSV and figure files. Put explanatory prose in the gallery, not inside the PNG.

### Main set chosen for this study

Use these six main figures. Use the seventh if the site comparison passes equivalence and completeness checks. Keep at most two panels per figure. Stable filenames, no article numbering in the artwork. Existing F-numbers below refer to `FE/publication/figures/`, not the author's manuscript numbering.

| Filename and print size | Exact visual design | Data and decision rule |
|---|---|---|
| `A01_directional_access` · 180 × 126 mm | Left 64% a clean route map with six primary cities, 14 directional missions grouped by corridor, small gray retained sites and three numbered historical additions. Right a Benguerir enlargement showing both carriageways, entrance/exit paths, and labeled travel arrows. | Replace F01–04 and overlapping F13. Use `FE/tables/dataset/D-T04_candidate_inventory.csv`, `data/processed/multiroute/od_anchors.json` and actual edges. Check lon/lat and the displaced point near Casablanca. Inset uses local scale. No hand-moved site. Record source attribution and scale. No unlicensed tiles or live-network requirement for a rebuild. |
| `A02_coverage_dispatch` · 180 × 94 mm | Left four horizontal bars, I0–I3 in cumulative order, axis 0–34. Label counts and percentages directly. Right four aligned pairs of dots for 50% and 80% departure for the **same six** low-charge cases, axis 0–6. | Define portfolio names in a shared key. Mark unresolved upper extensions with hatching. Show paired changes in percentage points. Do not compare 56 rows with six matched cases. Plot actual new counts, even when unchanged. |
| `A03_mission_matrix` · 180 × 142 mm | 14 full direction labels in seven reciprocal pairs. Four columns grouped by truck with 80% and 50% within each. Put I0/I1/I2/I3 codes inside shaded cells, × for consistently infeasible, ? for unresolved first service and N/A for out of design. | Replace F11–12. Only populate all 50% cells from the balanced extension. For primary results leave the 11 untested directions per vehicle outside the 50% comparison. Never relabel the mixed policy as all 50%. If nesting fails, show four explicit status cells instead of “first served.” |
| `A04_margin_without_delay` · 180 × 111 mm | Left true ECDF of minimum SOC above reserve for all verified primary cases, thresholds at 2 and 5 percentage points. Right paired dots for each new transition before and after fixed-stop reallocation, sorted by baseline margin, with right-side text for minutes saved or added and extra grid kWh. | The most important new plot. Name direction, truck and starting SOC or use a keyed aligned table. Mark no available wait versus tested no gain. Never connect unmatched cases. Do not compare seven optimized cases to a 97-case ECDF as if paired. If no transitions survive, show individual diagnostic statuses instead. |
| `A05_terrain_speed` · 180 × 113 mm | Left six rows, one per terrain × speed choice. Paired I0/I3 counts on a common 0–34 scale with Δ and U labels. Right requested wheel power against chainage around the documented Agadir segment on the same commanded-speed basis for the three profiles, labeled cap and first failure. | Define the arc and chainage origin. Show original location even if the violation disappears. Use aligned elevation and realized speed plots in the supplement. Do not mix point failures, 18 legacy replay cells and new full-panel results. No overlay of unrelated axes. |
| `A06_refrigeration` · 180 × 110 mm | Left observed complete-trip cooling kWh by case for matched cool/hot pairs. Right paired on-minus-off changes in charging and elapsed minutes on a common signed axis with a visible zero line. Include zero changes and the paired denominator. | Replace F24. Use physical TRU totals, never pad-only values. For many cases show actual dots with median and IQR by condition, no smoothing. Include the feasibility transition counts in a companion table. Clearly state where elapsed time stays constant despite a charging change. |
| `A07_portfolio_comparison` · 180 × 99 mm | Site count on x, verified scenarios out of 34 on y. Count identical portfolios at each coordinate using labeled frequencies or area with a size key. Highlight the original sequence with outlined diamonds. Right panel lists the three-site distribution and the original triple's rank including ties. | Restrict ranking to completed comparable designs. Show bounds where unresolved. Supply every tied triple in CSV. If site identification remains incomplete, withhold this ranking and provide a clearly labeled diagnostic table. |

Use “No additions”, “+ Benguerir toward Agadir”, “+ Larache toward Tangier” and “+ Benguerir toward Casablanca” for cumulative I0–I3. Reserve a key outside the axes. Use the actual case counts. Mark substitutions if local nomenclature differs.

**Supplement.** Produce separate, readable assets for (S01) the actual charging envelope and reference intervals, (S02) paired elapsed-time SOC and drive/charge/wait strips for U2 and U4 with physical minima, (S03) gross traction and regeneration on a signed scale plus a separate smaller-load panel, (S04) grade and achieved-speed diagnostics, (S05) higher-payload tested-cell matrix, (S06) charge-versus-wait under nominal/85% power, (S07) paired gains/losses for model changes, (S08) grid, runtime and limit behavior. Put precise component values and remaining physical controls in tables. Omit empty comparative panels with an explicit reason. No 31-figure recopy.

### Export and acceptance tests

- The current `V/style.py:save_figure` changes size late, calls the style after elements have been created and saves a tight-cropped PNG. Set style before creating objects, build the figure at final physical width, reserve legend and annotation space, use a single layout engine and save without tight cropping. No hard-coded 5.5 pt labels or negative panel positions that collide with ticks. Use `fig.canvas.draw()` and renderer extents to detect real collisions. Do not fix them by indiscriminately shrinking fonts.
- Use white background, dark ink #172B3A, light major grids, 8.5–9 pt ticks, 9–10 pt axis labels, 10–11 pt panel tags and minimum 7.5 pt at final size. Use sentence case and full route names, including Fès. Blue #0072B2 circles for eActros, vermilion #D55E00 squares for Volvo. Use separate shapes for dispatch SOC in the panel comparing SOC. Encode statuses by text/symbols as well as color. Use signed deltas, consistent comparable axes, no truncated bars, no 3D and no redundant top titles. Keep model IDs, vehicle codes U2/U4 and flags such as `I1_ac` out of visible labels. Verify `I1_ac` denotes the reverse-direction single-site configuration before expanding it. Do not equate it to I3.
- Export each asset at native 600 dpi as `.png` on white, vector `.pdf` with embedded fonts and editable `.svg`, plus a 1600 px wide preview. At 180 mm expect 4251–4252 px width. SVG and PDF can retain raster geographic backgrounds. Provide a print-size proof PDF and an offline HTML gallery using relative paths. Use [Matplotlib layout guidance](https://matplotlib.org/stable/users/explain/axes/constrainedlayout_guide.html) and check the final page size, not just DPI metadata. Keep attribution with maps and comply with source terms.
- Save a same-stem CSV and JSON sidecar for every figure with filters, input hashes, plotted counts, units, missing-value rules, reading key, limitations, rebuild command and alt text. No magic constants for labels, actor counts, annotations or percentages. For maps include source geometry references.
- Programmatically check all CSV-to-plot values, stated counts, missing statuses, tied results, clipping and legend collisions. Verify the correct taper at 60/70/80/95%, no point for an infeasible thermal observation, correct clocks on time strips, and no charge-induced horizontal movement on distance plots. Verify the stored time trace rather than joining sparse macro endpoints over hills.
- Open every PNG and inspect at intended article size and in grayscale. Review the final print proof, correct defects in the plotting code and regenerate. `PIL.Image.open` only proves file readability. If the environment cannot inspect visuals, say so and flag the proof for human inspection. Do not certify unseen images.

## 5. Test and hand over

Build one small CLI, e.g. `python scripts/astra_review/run.py` with `audit`, `pilot`, `primary`, `experiment --family ...`, `figures`, `verify` and `all --resume`. These are **new** commands to implement. Use the existing entry points where appropriate. One command must regenerate plots from validated tables without rerunning MRLS. One must reproduce a single case from its identifier. No network requirement for saved-data figure rebuilding.

For each run include the code commit and working diff fingerprint, Python/OS and dependencies, exact arguments, seeds, source hashes, cache status, per-case raw actions, verification flags, solver configuration, model and input versions, stop reasons, duration, CPU and memory. Provide a frozen design index before execution. Use atomic checkpoint files. Keep the source/assumption register, site ledger, weather inputs and numerical overrides in the release. Do not redistribute restricted raw data or secrets.

**Quality checks to run**, in addition to focused tests and the post-change legacy checks. Use unique filenames for repeated runs.

```bash
python -m pytest -q -m "not integration" -rs --junitxml=artifacts/astra_review/unit.xml
python scripts/final_evidence/check_test_skips.py artifacts/astra_review/unit.xml --json artifacts/astra_review/skip_unit.json
python -m pytest -q -m integration --junitxml=artifacts/astra_review/integration.xml
python scripts/final_evidence/check_test_skips.py artifacts/astra_review/integration.xml --json artifacts/astra_review/skip_integration.json
git diff --stat
git status --short
```

Use `.github/workflows/full-reproducibility.yml` as a check, not as permission to submit a remote build. No blanket test exclusions, altered skip allowlists, source data edits or replacement of expected scientific values to obtain green tests. Reproduce the primary classifications from clean rebuilt inputs or disclose the exact scope of the clean rerun. Rebuild all release figures in a second directory and compare underlying data and content. Verify that the frozen evidence and author files did not change.

**The researcher should open `release/index.html` first.** Include only verified outputs in the main gallery. Provide a separate diagnostic section. Deliver:

1. `release/main_png/`, `release/vector/`, `release/supplement/`, `release/plot_data/`, `release/print_proof.pdf` and a local ZIP. Open the ZIP in a clean temporary directory and verify relative links.
2. `release/tables/` including historical versus corrected results, 136-key panel, policy map, seven-case transition recheck, six-case intervention table, reserve flexibility, terrain/speed, thermal totals, portfolio scores, solver performance and failure reasons. Keep unmatched or failed records visible. Supply UTF-8 CSVs suitable for Excel and a short field dictionary.
3. `release/key_results.csv` with one row per usable quantitative claim, exact numerator and denominator, unit, original value, corrected value or interval, matched sample, supporting file, verification status and material limitation. Identify obsolete values the author should stop using. Include no manuscript prose.
4. `release/REPRODUCE.md` with tested commands, data and graph restoration, run IDs and checksums. Include `review_resolution.csv` mapping every task to a change, test, evidence file and status. Distinguish pre-existing evidence, fresh replay, new solve, proven equivalent reuse and unresolved. Mark any departure from protocol.
5. A concise final message naming branch, commit or local diff, files, tests, actual number of preparations/replays/solver calls, unresolved cases, path to gallery and ZIP, and the five substantive results below.

**Answer these questions with numbers and evidence paths.** How much coverage survives correction? Which of the matched low-charge cases respond to depot SOC versus sites? Which newly feasible trips gain reserve at the same arrival time? Do modeled cooling loads change feasibility, stationary time or both? How stable is the original infrastructure choice across equal-size alternatives and terrain/speed treatments?

Do all useful work within the available data and computing resources. A missing field record is an explicit limitation. It is never a reason to fabricate a result, repeat an unrelated suite of simulations or leave all independent work unfinished.
