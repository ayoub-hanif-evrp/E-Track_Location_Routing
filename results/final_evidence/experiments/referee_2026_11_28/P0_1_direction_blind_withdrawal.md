# P0.1 — Withdrawal of invalid direction-blind closure family

**Withdrawn artifacts (historical, non-authoritative for treatment claims):**
- `experiments/closure_2026_11_28/direction_blind_missions.csv`
- `tables/results/R-T27_direction_blind_missions.csv`
- `tables/results/R-T27b_direction_blind_coverage.csv`
- `tables/results/R-T27c_direction_blind_paired.csv`
- `figures/results/R-Figure13_direction_blind_coverage.*`

**Reason:** All 24 blind cells had empty `surrogate_sites` and
`installed_effective == installed_aware`. Identical coverage was an invalid
treatment comparison (no-op intervention), not a scientific negative.

**Topology-only accessibility matrix retained separately:**
`dataset/od_candidate_accessibility_long.csv` /
`R-T27d_direction_blind_od_site_matrix.csv` (access diagnostics ≠ mission outcomes).

**Authoritative replacement:** `referee_2026_11_28/direction_blind_missions_repaired.csv`
and regenerated R-T27* / R-Fig13 from effective station sets.
