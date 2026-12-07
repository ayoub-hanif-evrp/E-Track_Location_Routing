#!/usr/bin/env python3
"""P3 — matched corrected subset (not full 224) under frozen protocol.

Focus: ODs where P0 treatments change interpretation (esp. agadir_casa) plus
controls. Full 224 remains historical; this is a labeled corrected subset.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from direction_blind_access import installed_for_model  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"

# I0–I3 directional investments (aware mapping only for primary coverage)
I = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}

# Matched corrected subset: 2 vehicles × 2 SOC × 4 infra × 4 ODs = 64 ≤ 224
ODS = ["casa_agadir", "agadir_casa", "casa_marrakech", "casa_rabat"]
SOCS = (0.5, 0.8)



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "matched_corrected_primary_subset.csv"
    done = set()
    rows = []
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {
            (r["od_id"], r["vehicle_key"], float(r["soc_frac"]), r["infra_tag"])
            for _, r in old.iterrows()
        }
    cache: dict = {}
    for od in ODS:
        for vk in ("eactros_600", "volvo_475"):
            for soc in SOCS:
                ck = (vk, od, soc)
                if ck not in cache:
                    cache[ck] = prepare_mission(
                        vehicle_key=vk, od_id=od, payload=5300.0, soc=soc
                    )
                pack = cache[ck]
                mid = pack["meta"]["mission_id"]
                tmpl = set(pack["context"]["prepared"][mid].template.stations.keys())
                key_of = {s.id: s.station_key for s in pack["cfg"].sites}
                for tag, invest in I.items():
                    key = (od, vk, soc, tag)
                    if key in done:
                        continue
                    # Primary panel uses direction-aware effective install
                    installed, _, notes = installed_for_model(
                        invest=invest,
                        model="direction_aware",
                        template_stations=tmpl,
                        key_of=key_of,
                    )
                    # I3 explicitly includes AC — keep if on template
                    if tag == "I3":
                        installed = {s for s in invest if key_of.get(s, s[2:]) in tmpl or s in tmpl}
                    print(f"[P3 subset] {vk} {od} soc={soc} {tag} inst={sorted(installed)}", flush=True)
                    row = evaluate_prepared(
                        pack,
                        installed=installed,
                        max_seconds=300.0,
                        max_expansions=1_000_000,
                        include_energy_only=False,
                    )
                    row.pop("action_trace_json", None)
                    row["infra_tag"] = tag
                    row["installed_effective"] = ",".join(sorted(installed))
                    row["mapping_notes"] = str(notes)
                    row["family"] = "matched_corrected_primary_subset_ts2"
                    row["panel_role"] = "corrected_subset_not_full_224"
                    row["authoritative"] = True
                    print(f"  -> {row.get('status')} served={row.get('operationally_served')}", flush=True)
                    rows.append(row)
                    done.add(key)
                    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T31_matched_corrected_primary_subset.csv", index=False, lineterminator="\n")
    # Bounds
    n = len(df)
    n_feas = int(df.operationally_served.sum())
    n_lim = int((df.status == "LIMIT_REACHED").sum())
    bounds = {
        "n": n,
        "verified_feasible_lower": n_feas,
        "possible_upper_feasible_plus_limit": n_feas + n_lim,
        "n_limit": n_lim,
        "n_infeasible": int((df.status == "INFEASIBLE").sum()),
        "note": "Corrected matched subset; historical 224 remains separate",
    }
    import json

    (OUT / "P3_matched_subset_bounds.json").write_text(
        json.dumps(bounds, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print("BOUNDS", bounds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
