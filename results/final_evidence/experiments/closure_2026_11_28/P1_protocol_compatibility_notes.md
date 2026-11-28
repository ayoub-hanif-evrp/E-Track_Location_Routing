# P1 — Protocol compatibility

Journal refrigeration, battery-capacity, and unpatched heavier-payload CSVs are
**historical / non-authoritative** for cross-family comparisons.

Authoritative new work uses `protocol_prepare.py`:
speed patch + q=2 + ts=2 + floor/ceil HOS + explicit taper flag in cache keys.

Historical ts=5 coverage ladder (`R-T02`) is preserved and labeled.
