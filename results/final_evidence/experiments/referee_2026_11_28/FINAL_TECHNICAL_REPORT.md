# Referee campaign — final technical report (evidence, not manuscript)

**Campaign root:** `results/final_evidence/experiments/referee_2026_11_28/`  
**Protocol:** `PROTOCOL_FREEZE.md`  
**Issue matrix:** `REFEREE_ISSUE_RESOLUTION_MATRIX.md`  
**Claim ledger:** `validation/claim_to_evidence_ledger_referee.csv`

## What was corrected (P0)

1. **Direction-blind** now maps off-template CA investment to route-accessible AC surrogate (and reverse). Positive control: Agadir→Casa. Repaired 48-cell family: 8 exposed, 2 unlocks. Invalid no-op family withdrawn.
2. **Refrigeration** passed into prepare **before** drive-table construction. Rebuilt cells show distinct fingerprints and E_refrig>0 when on. Invalid identical on/off records withdrawn.
3. **LIMIT honesty:** central Casa–Agadir 10 t SOC 60/70/80% recover OPTIMAL at ≤600 s; short-budget LIMIT ≠ infeasible. Witnesses and statuses separated.
4. **HOS:** floor/ceil policy retained; independent physical-second search resource **not** deployed unproven.

## Dataset / physics strengthening (P1–P2)

- HGV audit: missing tags dominant; no legal inference; hypothetical facilities.
- Weather: sparse pilot frozen; expanded ERA5 deferred without invented data.
- DEM: DSM uncertainty documented; no unjustified global grade clip.
- Provenance tables + external benchmark **plausibility** (measured cycle error unresolved).
- Charging envelopes frozen: Volvo 20–80 nominal ≈54.7 min vs advertised ~65; conservative ≈64.3 min.
- Thermal derivation: UA=80 W/K; respiration ≈235 W @5.3 t (190–280 band); COP assumed.

## Authoritative results (P3)

- Historical 224-cell ts=5 panel **preserved** with historical labels.
- Corrected evidence = **matched subset** under frozen protocol (`R-T31`), with lower/upper feasibility bounds — not a silent overwrite of 224.
- Direction-aware Agadir→Casa: CA-only investments do not install on northbound template; I3 AC required (mechanism consistent with blind surrogate unlocks).

## Figures / validation (P4–P5)

- Catalog paths corrected to actual filenames (`R-T00`, `FIGURE_TABLE_CATALOG.md`).
- R-Fig13/14 rebuilt from valid treatments; LIMIT plotted distinctly from infeasible.
- Executable validation + LF remanifest remain mandatory before release claims.

## Matched subset bounds (P3)

64 cells under frozen protocol: **37 verified feasible / 27 infeasible / 0 LIMIT** (lower=upper=37). Historical 224 unchanged. Agadir→Casa direction-aware requires AC (I3); CA-only invest is empty on northbound template.

## Remaining limitations (explicit)

- No national demand weights; 14 ODs are constructed case studies.
- No OEM charging-curve calibration; research taper only.
- No cargo-temperature compliance / ATP certification.
- Independent HOS clock undeployed.
- Expanded weather network not acquired.
- Full corrected 224 deferred — matched subset + bounds are the corrected authoritative layer.
- Warm-weather refrigeration family: OPTIMAL without physical replay — unresolved; not a feasibility claim.
- Adverse 15% reserve post-prepare mutation incomplete; do not claim reserve robustness.

## Stop rule

Essential invalid treatments repaired; inputs frozen; matched corrected evidence and documentation produced. No manuscript drafting. No further experiments to force coverage.
