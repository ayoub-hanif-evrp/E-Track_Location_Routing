# P1.2 — Corridor weather dataset disposition

## Current pilot (retained, labeled sparse)

- Three sampling locations; dates 2025-01-15 / 2025-07-15.
- Nearest-neighbor assignment in pilot configs.
- **Not** national weather validation.

## Expansion requirements (if acquired)

- Representative points covering principal routes (north/east, elevation transitions, service areas).
- One reanalysis consistently (ERA5 via Open-Meteo archive); document grid (~25 km), units, timezone, hashes.
- Cache raw responses; no invented observations.
- Nominal cool/warm + ≤1–2 stress days selected **independently** of optimization outcomes.

## Campaign decision

If expanded acquisition is not completed in this campaign window, **preserve existing cool/warm pilot scenarios as explicitly sparse pilot weather**. Do not claim seasonal robustness from two dates. Matched old/new weather comparisons deferred until data are cached with provenance.
