# ASTRA review progress

**Branch:** `astra_review`  
**HEAD:** `5551922255625fe65481abc5046ee661999a17c5`  
**Base tip:** `b217ec370e509928e494a627c1a9ada25efeacc5`  
**Run:** `artifacts/astra_review/final_v1`  
**Spec:** `prompts/ASTRA_FINAL_PROMPT.md` with `prompts/ASTRA_REVIEW_REPO.md`  
**Status:** local follow-up packaged. Nothing committed or pushed. Not declared ready. GitHub CI on a new SHA remains pending.

## Delivery

- Gallery: `artifacts/astra_review/release/index.html`
- Review pack: `artifacts/astra_review/astra_review_review_pack.zip`
- Release ZIP: `artifacts/astra_review/astra_review_release.zip`
- Print proof: `artifacts/astra_review/release/print_proof.pdf`
- Key results: `artifacts/astra_review/release/key_results.csv`

- Release ZIP: 17988559 bytes, SHA-256 `d2e334cdb0898bc9bfadf6a39249e62656d1388d4d1b5a817f4f723acf0187c3`
- Review pack: 9903921 bytes, SHA-256 `a0139c8a4c16a07370704b3561ffd86029ab5d09b05977631bf4ae848a93da55`

## Verified current-physics results

- Primary 136-key panel, geometry `astra_atan2_horizontal`: F=97, I=39, U=0. I0–I3 = 20/24/26/27 of 34. Nesting holds. All 97 F have `charge_ok` and `hos_ok`. Minimum F `min_soc` is 0.113027.
- Historical 39 negatives: reuse stayed U because legacy `asin` physics changed. Later fresh solves exhausted all 39 as I. See `negative_audit_after_solve.csv`.
- Balanced 224-key design: F=121, I=103, U=0. The 136 common keys agree with the primary panel. Extra 88 non-primary keys: F=24, I=64.
- Six matched cases: 50% 0/6→2/6; 80% 4/6→6/6. Volvo Casa–Agadir 50% remains never served.
- Zero-delay reserve: 3/7 reach 15%; 6/7 gain; 7/7 same arrival within 1 s.
- Delay: U1, U4 and U6 reach 15% with allowance; U3 stays at 0.13848 through 20 min.
- 15% reserve after charge audit: F=80, I=53, U=3. I0 18/34; I1 19–20/34; I2 21–22/34; I3 22–23/34.
- Grade compare on stored arc `de460fd517a844be`: energy +0.200 MJ, time +2.53 s, grade-work delta ~0, `physics_changed=true`.
- Terrain/speed, 816 keys, U=0. I0→I3: stored peak 20→27; stored prescribed 17→22; MA30 peak 8→10; MA30 prescribed 1→1; MA90 peak 17→19; MA90 prescribed 5→6. All 316 F have charge and HOS flags after witness replay.
- Thermal cohort: both=18, neither=8. Cooling-off panel: both=97, neither=39. Cooling-off changes no primary feasibility. One hot respiration cell remains U.
- Numerical (1,1) panel: F=96, I=37, U=3. U5 I3 witness at q=1 / t=1 is legal under I2 (`min_soc=0.11320`). Volvo Rabat→Tangier 80% I0/I1 are F at (1,1); the same actions fail the (2,2) tractor floor.
- Portfolio: original I3 27/34 with 4 ties. 49 triples and 384 portfolios remain unresolved. Verified best 27 is not a unique optimum.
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
- Portfolio stored-peak local U: `eactros_600|casa_agadir|0.8|settat_ca`, `|amskroud_ca,settat_ca`; `volvo_475|casa_agadir|0.5|benguerir_ca,settat_ca`, `|amskroud_ca,benguerir_ca,settat_ca`; `volvo_475|casa_tangier|0.8|bouznika_cr`, `|bouznika_cr,larache_rt`. These can change ranking if a U local is actually F.
- Portfolio-terrain: 8 `max_seconds` locals on `benguerir_ca,settat_ca`. These can change stored-prescribed and MA90 scores for `y_benguerir_ca+y_larache_rt+y_settat_ca`.
- HOS-off search optimality remains unresolved by relaxation. Pavement grade without surveyed alignment; no field telemetry.
- GitHub CI on a new SHA: push not authorized.

Identical timeouts and charge-audit failures were not repeated.

## Checks run locally

- Graph pin check: 3 members OK.
- Fixture CLI rc 2, single-case replay of `eactros_600|casa_agadir|0.8|I1`.
- `import astra_review` succeeds after `pip install -e ".[dev]"` with no custom `PYTHONPATH`.
- Frozen five working-tree sources match `b217ec3`. HEAD blobs of those five still differ from the historical manifest because HEAD is `5551922`.
- Current source manifest verify and deliberate-mismatch self-test.
- Scientific validator: 23/23.
- Unit: 549 passed, 7 allowlisted skips. Integration: 3 passed. Lightweight: 522 passed, 7 skipped.
- Skip policy: unit and integration passed. Smoke reproduce passed. Adversarial validator/restore tests: 23 passed.
- Offline figure rebuild: plot-data hashes unchanged, 24/24.
- Release verifier: 154 checks passed after the latest packaging.
- Working-tree historical manifest: 82 failures = 41 files × size and hash. 40 files restore after CRLF→LF. Remaining mismatch is `pyproject.toml`. Frozen evidence was not rewritten.
- Clean venv lightweight workflow: 522 passed, 7 skipped; skip policy passed; historical manifest failed 82.
- Clean venv full workflow: unit 549/7, integration 3, skip policies passed, adversarial 23, validator 23/23, smoke passed, historical manifest failed 82.

## Still open for acceptance

- GitHub CI on a new SHA.
- Windows working-tree historical manifest, classified as CRLF plus the permitted `pyproject.toml` difference.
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
