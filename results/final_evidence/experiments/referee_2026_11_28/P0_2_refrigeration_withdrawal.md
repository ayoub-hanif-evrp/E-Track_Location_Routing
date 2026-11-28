# P0.2 — Withdrawal of invalid refrigeration_controlled_ts2 records

**Withdrawn:** `closure_2026_11_28/refrigeration_controlled_ts2.csv` (4 rows) and
`R-T17_refrigeration_controlled.csv` derived from them.

**Reason:** Runner mutated `template.refrigeration_on` *after* preparation.
Drive tables / `ctx.refrigeration_on` were built independently; on/off pairs share
identical `protocol_fp`, SOC, objective and times — a no-op treatment.

**Replacement:** `referee_2026_11_28/refrigeration_controlled_rebuilt.csv` prepared with
`refrigeration_on` passed into `_temp_demand_cfg` / `_prepare_one` before physics build.
