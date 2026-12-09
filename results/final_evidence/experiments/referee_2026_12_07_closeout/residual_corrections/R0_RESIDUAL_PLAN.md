# Residual acceptance corrections (post-635c08c audit)

Focused fixes only — no new geography, algorithms, or `paper/` edits.

1. **B2 T11** — Agreement now requires status+objective+arrival+replay; LIMIT never AGREE. T11 arcs `dE_truck` aligned to quantum 10 (was half-quantum → `off_grid_after_wait`). Added **T13** binding taper/charge-required fixture.
2. **B3 HOS** — Removed `getattr(drep, "hos_ok", True)`. Independent physical continuous/daily clocks via `validate_schedule_from_replay_trace` + `propose_chronological_hos_plan`; clocks persisted; witness fails closed without them.
3. **C4 matching** — Fail-closed exact infra/installed identity; no broad vehicle/od/soc fallback; ambiguous matches unresolved.
4. **39 infeas** — Identity audit script `run_residual_r4_infeas_identity_audit.py`.
5. **Validators** — Primary cert = B3; added V17 (B2), V18 (C4), V19 (D1).
6. **Figures / sync** — After evidence re-runs.
