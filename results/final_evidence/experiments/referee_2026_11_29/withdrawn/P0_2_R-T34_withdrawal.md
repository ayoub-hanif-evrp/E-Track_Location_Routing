# Withdrawal: R-T34 / joint_adverse_uncertainty (invalid treatment)

**Disposition:** `withdrawn` / `invalid_treatment`

## Root cause

`run_referee_p2_envelope_uncertainty.py` mutated `pack["cfg"].vehicle.soc_min=0.15` **after** preparation under `try/except: pass`. Drive tables and discrete energy floors were already built at 10% reserve. All four alleged adverse rows retained unchanged preparation fingerprints and physical min SOC values still near the 10% floor (11.8–14.5%), proving the treatment never reached physics.

## Action

- Preserve CSV under `withdrawn/` with this note.
- Exclude from authoritative summaries, figures, and paper-facing tables.
- Replace with P1.1 typed pre-prepare reserve 10%/15% comparison.
