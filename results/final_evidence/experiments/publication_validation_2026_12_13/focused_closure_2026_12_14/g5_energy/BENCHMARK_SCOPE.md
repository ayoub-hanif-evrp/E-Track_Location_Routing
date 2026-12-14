# Benchmark scope (FC3)

## What was executed
Independent analytical road-load implementation with **no imports** of production
`compute_forces` / regen / replay energy modules. Parameters read from the same YAML packs
(`eactros_600.yaml`, `volvo_fh_electric_4x2_540kwh.yaml` for `volvo_475`).

## What it is not
- Not Level A measured telemetry.
- Not Level B matched FASTSim (UNAVAILABLE).
- Not calibration to the OEM 1.03 kWh/km tour (Level C only; eActros context, not Volvo).
- Refrigeration excluded from this analytical boundary unless separately stated.

## Prior residual correction
The residual flat-road file is an **internal consistency** estimate, not independent physics.
Volvo pack resolution is corrected here.
