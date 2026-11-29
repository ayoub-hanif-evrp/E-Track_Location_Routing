# Referee issue → correction matrix (living)

| Referee issue | Correction | Tests | Numerical change | Artifacts | Remaining limitation |
|---|---|---|---|---|---|
| Direction-blind no-op | Map invested CA→route AC when CA off-template | `test_direction_blind_access.py`; Agadir→Casa positive control | **48 cells; 8 exposed; 2 unlocks** (Agadir→Casa eActros I1/I2) | repaired CSV; R-T27*; R-Fig13; withdrawal note | Surrogate ≠ legal access; zero-transfer optimistic |
| Refrigeration post-prepare mutation | Pass `refrigeration_on` into demand cfg before physics | fingerprint split; E_refrig off=0 on>0 | **6 rebuilt cells; 6 distinct fps** | rebuilt CSV; R-T17; withdrawal note | Tomato 9°C research load, not cargo compliance |
| LIMIT collapsed / witness gaps | Separate statuses; escalate central only | P0.3 runner | **5/5 central keys OPTIMAL at ≤600s** (60/70/80% were false LIMIT @120s) | `limit_witness_escalation.csv`; R-T29 | Peripheral LIMIT at short budget retained unresolved |
| HOS physical vs discrete | Floor/ceil preserved; independent clock not deployed unproven | existing hos tests | disposition: keep conservative + witnesses | `P0_4_hos_clock_disposition.md` | Art.19 split breaks out of scope |
| HGV / facility access | Edge+site audit; unknown≠permission; hypothetical chargers | audit script | class counts documented | `P1_1_*`; `D-T_hgv_*`; site_access_audit | No legal certification |
| Weather validity | Sparse pilot disposition; no invented obs | config verify | pilot retained | `P1_2_weather_disposition.md` | Expanded ERA5 deferred |
| DEM / terrain | No unjustified global clip; DSM≠survey | DEM-vs-flat retained | sensitivity labeled | `P1_3_dem_sensitivity_notes.md`; R-T09* | Surveyed grades unavailable |
| Parameter provenance / benchmarks | Tables + plausibility notes | YAML provenance | no tuned “validation” | R-T15/T16/T30; `P2_1_*` | Measured prediction error unresolved |
| Charging envelopes | Opt/nominal/conservative families frozen | taper unit tests | Volvo 20–80 nominal ≈54.7 min | R-T33; `P2_2_*` | Not OEM curve ID |
| Thermal / refrigeration params | UA/COP/respiration derivation | P0.2 rebuild + P2.4 family | ~235 W respiration @5.3 t | `P2_3_*`; R-T17; R-T35 | Not ATP compliance |
| Matched corrected panel | Protocol freeze + matched subset (≤64) not silent 224 rewrite | fingerprints | subset + bounds | PROTOCOL_FREEZE; R-T31 | Full 224 corrected deferred if capped |
| Catalog path errors | Rebuild R-T00 to actual filenames | catalog builder | 29/30 present (R-T31 pending run) | FIGURE_TABLE_CATALOG.md; R-T00 | Regenerate after subset completes |
| Freight context | Constructed case studies table | — | no invented trip weights | R-T32 | Aggregate ADM weights not assigned |
