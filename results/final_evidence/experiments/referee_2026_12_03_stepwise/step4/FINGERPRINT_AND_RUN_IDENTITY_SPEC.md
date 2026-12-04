# Step 4 — Preparation fingerprint and run identity

## Preparation identity (`preparation_fingerprint_sha256`)

Full SHA-256 over a canonical JSON blob containing:

1. **Treatment vector:** vehicle_key, od_id, payload, soc, q, time_step_min, speed_patch, apply_taper, refrigeration_on, weather_id, soc_min, charge derate / respiration / typed overrides, weather_points_mode, terrain_profile_version, hos_rounding.
2. **Content identity block** (required for new prepares):
   - Vehicle YAML bytes SHA-256 and effective vehicle-params digest
   - Fridge YAML bytes SHA-256 and effective fridge-params digest
   - Weather fixture paths + per-file SHA-256; effective weather points; weather_assumed
   - Effective `E_truck_init/min/cap`, usable_kwh
   - Station powers (kW) at prepared stations
   - HOS rest nodes and step limits; deadline_steps
   - Terrain profile version + terrain_hash when available
   - Route-mask hash (sorted allowed arc ids)
   - Speed-policy digest
   - Code identity: SHA-256 of physics/prep/solver module files (no self-referential commit hash)

Null/default meanings are normalized in JSON (`null` vs omitted forbidden inside the blob; floats are explicit). Scenario names alone are **not** content identity.

Display prefix `protocol_fp` = first 16 hex chars of the full digest.

## Run identity (separate)

A run is not identified by preparation alone. Run identity must include:

- Installed directional site IDs and effective accessible/surrogate set
- Objective mode and tie policy
- Solver settings: max_seconds, max_expansions, dominance on/off, `compare_energy`, action/WAIT policy
- Seed / attempt id
- Trace digest (hash of solver + physical action traces)
- Source attempt id (never overwrite old runs by label key alone)

Same physical preparation under different budgets ⇒ distinct runs. A compatible independently verified witness may supply a **feasibility lower bound** under LIMIT; optimality requires matching full optimization semantics.

## Registry reuse policy

`load_physical()` indexes by `(od, vehicle, soc, infra, preparation_fingerprint_sha256)`.

- Fingerprint present → `registry_compatibility=fingerprint_matched`
- Fingerprint missing (legacy) → `compatibility_uncertain`; must not be silently promoted to canonical corrected evidence for a new protocol
- Label-only reuse without fingerprint is a documented defect of pre–Step-4 registries

## Trace contract

Every **new** served cell (and LIMIT incumbent witness) must persist a replayable solver+physical trace whose content hashes into the run identity. Legacy records missing digests: classify compatibility uncertain; do not silently remanifest until Step 10.
