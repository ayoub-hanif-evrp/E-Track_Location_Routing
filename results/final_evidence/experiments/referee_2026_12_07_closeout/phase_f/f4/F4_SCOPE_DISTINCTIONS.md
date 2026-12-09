# F4 scientific scope distinctions

Source: `prompts/2026-12-07_final_referee_closeout_stepwise.md` §F4.  
These distinctions bind every active claim in `FINAL_CLAIM_TO_EVIDENCE_LEDGER.csv`.

1. **Constructed OD panel, not freight representativeness**  
   Evidence uses **14 constructed directional ODs** and equally weighted scenarios. It is **not** real freight-flow coverage, probabilities, or national representativeness (C01, C06).

2. **Primary coverage is protocol-conditional**  
   Served coverage is conditional on **stored terrain**, selected weather, vehicle packs, **5.3 t** cargo, reserve, numerical grid, and restricted routes/actions. There is **no robust 14/14 guarantee** across profiles (C01, C08).

3. **Terrain power failures are modeled sensitivities**  
   Agadir peak-power failures are conditional on the tested DEM profile and power/speed assumptions. **No real-road physical impossibility** claim without adequate pavement/vehicle evidence (C04, C07, C28; C2 unresolved).

4. **Finite-instance method validation, not general optimality**  
   Method checks (HOS oracle, nonlinear fixtures, dominance gates) validate **declared finite instances**. They are **not** unqualified continuous optimality, a novel general algorithm claim, or universal HOS compliance (C16, C17; B4 `optimality_proven_current=0`).

5. **Historical witnesses ≠ newly optimized costs**  
   Replayed historical witnesses and panel `OPTIMAL` labels are **not** current certificates of optimality. Use **explicit current certificates only** (B3 witnesses; B4 semantics; C02 = `VERIFIED_PHYSICAL_WITNESS`, not `CURRENT_FINITE_MODEL_OPTIMUM`).

6. **Hypothetical installations, not certified sites or global investment optima**  
   Chargers are **hypothetical** selected configurations. Evidence does **not** certify operational facilities or globally optimal investment selection (C05, C19, C26, C27).

7. **Modeled steady refrigeration electricity, not cold-chain quality**  
   TRU load is a **steady respiration electricity** term. It is **not** measured cargo temperature/quality/compliance or confirmed ePTO. Weather work is **limited sensitivity**, not annual reliability (C14, C15).

8. **Engineering plausibility ≠ matched field calibration**  
   Parameter sensitivities and plausibility tables are **not** matched Moroccan truck/TRU field calibration. Unavailable vehicle, road, TRU, legal-access, or grid data remain documented even when computational gates pass (C25, D4).
