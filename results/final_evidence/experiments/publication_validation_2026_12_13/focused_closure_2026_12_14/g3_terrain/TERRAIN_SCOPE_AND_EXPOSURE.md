# Terrain scope and exposure (FC5)

## Preserved residual correction
Fixed-itinerary matrix = STEP6 cross-profile replay (**not** three-profile reoptimization).
Reopt intersection kept separate in `TERRAIN_MATCHED_REOPT.csv`.

## Counts
- Fixed replay cells: 18 (replay_ok True/False = {False: 10, True: 8})
- Unique underlying stored traces / plan identities (approx): 9
- Do **not** count 18 cells as 18 independent optimized plans.

## Critical arcs (DEM sensitivity, not surveyed pavement)
- Agadir arcs `4cdd8ccfa29a6839` and `de460fd517a844be` remain modeled DEM exposures.
- Model-power violation under DEM ≠ real-road impossibility.

## Unresolved
`UNRESOLVED_PAVEMENT_GRADE` — no independent surveyed alignment/chainage acquired in this closeout.
