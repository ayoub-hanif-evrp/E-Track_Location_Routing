# Time-discretization notes (updated 2026-11-28)

## Baseline preserved

Authoritative **historical** headline coverage remains the **5-minute** panel
(`R-T02` / `primary_i0_i3_summary.csv`) under the **historical `round` HOS**
policy. Do not silently merge corrected-ts results into that table.

## Corrected HOS policy (new experiments)

See `hos_policy_notes.md`: `floor` drive caps, `ceil` break steps.
Casa–Tangier waiting interpretation: see
`closure_2026_11_28/casa_tangier_hos_witness/P0_2_casa_tangier_waiting_notes.md`.

## Volvo Marrakech→Agadir @ 80% (preserved witness)

Physical drive 265.62 min; discrete 285/270/268 at ts=5/2/1; recovers without
charging across I0–I3 at finer grids. This is ceil-inflation, not infrastructure need.

## Casa–Tangier (corrected)

Physical drive ≈266.15 min < 270. WAIT-stripped physical schedule validates;
search under corrected ts=2 still inserts ~36 min WAIT (OPTIMAL); ts=1 LIMIT_REACHED.
Do not claim legally mandatory waiting from coarse search alone.
