# ASTRA review progress

**Branch:** `astra_review`  
**Verified SHA:** `bea56f36153301efc25d6eb2fbad48ccc8a4701e`  
**Base tip:** `b217ec370e509928e494a627c1a9ada25efeacc5`  
**Run:** `artifacts/astra_review/final_v1`  
**Spec:** `prompts/ASTRA_FINAL_PROMPT.md` with `prompts/ASTRA_REVIEW_REPO.md`  
**Status:** targeted final pass packaged. GitHub workflows on `bea56f3` are green. The review is not declared ready.

## Delivery

- Gallery: `artifacts/astra_review/release/index.html`
- Review pack: `artifacts/astra_review/astra_review_review_pack.zip`
- Release ZIP: `artifacts/astra_review/astra_review_release.zip`
- Print proof: `artifacts/astra_review/release/print_proof.pdf`
- Key results: `artifacts/astra_review/release/key_results.csv`
- Outstanding limitations: `artifacts/astra_review/release/OUTSTANDING_LIMITATIONS.md`

- Release ZIP: 18275537 bytes, SHA-256 `37c38ea5cc694ea593bf02d8ef7c6a7d0bb45ea7ad3f1bd5e27ca10178246c48`
- Review pack: 10020974 bytes, SHA-256 `b489e239985d2236271d7c98aef721ed59dc188a0a576b06a3dd7112c93c19b6`

## Verified current-physics results

- Primary 136-key panel, geometry `astra_atan2_horizontal`: F=97, I=39, U=0. I0–I3 = 20/24/26/27 of 34. Nesting holds. All 97 F have `charge_ok` and `hos_ok`.
- Historical 39 negatives: reuse stayed U because legacy `asin` physics changed. Later fresh solves exhausted all 39 as I. See `negative_audit_after_solve.csv`.
- Balanced 224-key design: F=121, I=103, U=0. The 136 common keys agree with the primary panel.
- Six matched cases: 50% 0/6→2/6; 80% 4/6→6/6. Volvo Casa–Agadir 50% remains never served.
- Zero-delay reserve: 3/7 reach 15%; 6/7 gain; 7/7 same arrival within 1 s.
- Delay: U1, U4 and U6 reach 15% with allowance; U3 stays at 0.13848 through 20 min.
- 15% reserve after the corrected physical charge auditor: F=80, I=53, U=3. I0 18/34; I1 19–20/34; I2 21–22/34; I3 22–23/34.
- Grade compare on stored arc `de460fd517a844be`: energy +0.200 MJ, time +2.53 s, `physics_changed=true`.
- Terrain/speed, 816 keys, U=0. I0→I3: stored peak 20→27; stored prescribed 17→22; MA30 peak 8→10; MA30 prescribed 1→1; MA90 peak 17→19; MA90 prescribed 5→6.
- Thermal cohort: both=18, neither=8. Cooling-off panel: both=97, neither=39. Cooling-off changes no primary feasibility. One hot respiration cell remains U.
- Numerical (1,1) panel: F=96, I=37, U=3. U5 I3 witness at q=1 / t=1 is legal under I2 (`min_soc=0.11320`). Volvo Rabat→Tangier 80% I0/I1 are F at (1,1); the same actions fail the (2,2) tractor floor.
- Charge revalidation under physical usable capacity: 853 rows, 571 replays, 28 targeted solves, 196 prepares. One portfolio local changed U→F: `volvo_475|casa_tangier|0.8|bouznika_cr` (`min_soc=0.14026`). Nested timeout local `volvo_475|casa_tangier|0.8|bouznika_cr,larache_rt` was then certified by that witness.
- Portfolio: verified best 27/34 with 9 ties. 28 triples and 256 portfolios remain unresolved. Upper bounds 24–28. Verified best 27 is not a unique optimum.
- Leading-triple terrain: stored prescribed original 22/34, two alternatives 23/34; MA90 peak original 19/34, one alternative 20/34. Rankings reverse across treatments.

## Not current physics

Do not quote these as corrected-geometry results:

- S05 historical payload envelope
- S06 85% charger table
- S07 ablation table, including HOS-off
- Speed-mode audit and synthetic thermal if still previous geometry
- Obsolete 15% reserve F=87 or first-pass F=83
- Obsolete portfolio claim of two unresolved local cases, 15 ties and a unique 28/34 bound
- Previous (1,1) numerical panel F=98, I=37, U=1

## Unresolved

- `volvo_475|casa_agadir|0.8|I1/I2/I3` at 15% reserve: charge-duration audit failed. Could change 15% I1–I3 coverage.
- Same three Volvo Casa–Agadir 80% keys on the (1,1) panel: charge audit failed. Could change (1,1) coverage.
- `cohort|volvo_475|casa_agadir|0.8|I1|hot|transmission_respiration`: charge-duration audit failed. Off/on transmission pairs for that case remain both F.
- Portfolio stored-peak local U: `eactros_600|casa_agadir|0.8|settat_ca`, `|amskroud_ca,settat_ca`; `volvo_475|casa_agadir|0.5|benguerir_ca,settat_ca`, `|amskroud_ca,benguerir_ca,settat_ca`. These can change ranking if a U local is actually F.
- Portfolio-terrain: 8 `max_seconds` locals on `benguerir_ca,settat_ca`. These can change stored-prescribed and MA90 scores for `y_benguerir_ca+y_larache_rt+y_settat_ca`.
- HOS-off search optimality remains unresolved by relaxation. Pavement grade without surveyed alignment; no field telemetry.

Identical timeouts and charge-audit failures were not repeated. The experimental campaign was not restarted.

## Checks run locally

- Graph pin check: 3 members OK.
- `import astra_review` succeeds after `pip install -e ".[dev]"` with no custom `PYTHONPATH`.
- Historical `pyproject.toml` restored: 1323 bytes, SHA-256 `da3c4f0c8c46bf943fceea14d5c9886ca6f6b10aa06c7dbffe365bc184e9e63b`. Hashed workflows and `tests/conftest.py` remain identical to `b217ec3`.
- Current source manifest verify and deliberate-mismatch self-test: ok, n=95.
- Scientific validator: 23/23.
- Lightweight: 525 passed, 7 skipped, 30 deselected.
- Unit (`not integration`): 552 passed, 7 allowlisted skips. Integration: 3 passed.
- Skip policy: unit and integration passed. Smoke reproduce passed. Adversarial validator/restore tests: 23 passed.
- Final-build regressions: 10 passed, including historical pyproject hash, checkpoint graph/input/physics identity, and physical usable capacity.
- Release verifier: 156 checks passed.
- Native PNG, grayscale and print-proof pages inspected for A01–A07 and S01–S08.
- Working-tree historical manifest: 80 failures = 40 files × size and hash. All 40 restore after CRLF→LF. After commit, `--git` no longer reports a `pyproject.toml` blob mismatch.

## GitHub CI on `bea56f3`

- Lightweight: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/51710909106 — success, including historical manifest.
- Full reproducibility: https://github.com/ayoub-hanif-evrp/E-Track_Location_Routing/actions/runs/51710909115 — success, including unit, integration, skip policy, adversarial tests, validators, smoke and historical manifest.

## Still open for acceptance

- Windows working-tree historical manifest, classified as CRLF.
- Remaining research U cases listed above.
- Previous-geometry supplements S05/S06/S07.

## Resume

```powershell
git switch astra_review
python -m pip install -e ".[dev]"
python scripts/astra_review/run.py figures
python scripts/astra_review/build_release.py
python scripts/astra_review/verify_release.py
```

Do not run `prepare_mission` in parallel. Do not repeat unchanged timeouts. Do not run `all --resume` as a blanket campaign. Do not modify `paper/` or `results/final_evidence/`.
