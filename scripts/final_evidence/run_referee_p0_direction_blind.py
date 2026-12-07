#!/usr/bin/env python3
"""Referee P0.1 — repaired direction-blind matched family (≤48 + ≤8 clarifying)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from direction_blind_access import installed_for_model  # noqa: E402
from protocol_prepare import CLOSURE_MAX_SECONDS, evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"
HIST = ROOT / "results/final_evidence/experiments/closure_2026_11_28"

INFRA = {
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
}



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def _append(path: Path, row: dict) -> None:
    guard_authoritative_write(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    slim = {k: v for k, v in row.items() if k != "action_trace_json"}
    # Keep hash-linked traces separately when present
    trace = row.get("action_trace_json")
    df = pd.DataFrame([slim])
    if path.exists():
        df = pd.concat([pd.read_csv(path), df], ignore_index=True)
    df.to_csv(path, index=False, lineterminator="\n")
    if trace:
        tdir = OUT / "traces"
        tdir.mkdir(parents=True, exist_ok=True)
        tid = (
            f"{row.get('od_id')}_{row.get('vehicle_key')}_{row.get('infra_tag')}_"
            f"{row.get('access_model')}"
        )
        (tdir / f"{tid}.json").write_text(
            json.dumps(json.loads(trace) if isinstance(trace, str) else trace),
            encoding="utf-8",
            newline="\n",
        )


def _done(path: Path) -> set[tuple]:
    if not path.exists():
        return set()
    df = pd.read_csv(path)
    return {
        (r.od_id, r.vehicle_key, r.infra_tag, r.access_model)
        for _, r in df.iterrows()
    }


def withdraw_invalid_historical() -> None:
    note = OUT / "P0_1_direction_blind_withdrawal.md"
    note.write_text(
        """# P0.1 — Withdrawal of invalid direction-blind closure family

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
""",
        encoding="utf-8",
        newline="\n",
    )
    # Label historical CSV
    hist = HIST / "direction_blind_missions.csv"
    if hist.exists():
        df = pd.read_csv(hist)
        df["authoritative"] = False
        df["withdrawn_reason"] = "invalid_noop_blind_treatment_p0_1"
        df.to_csv(
            HIST / "direction_blind_missions_WITHDRAWN_invalid_treatment.csv",
            index=False,
            lineterminator="\n",
        )


def run_positive_control() -> dict:
    """Agadir→Casa, I1 Benguerir CA: aware empty vs blind AC surrogate."""
    pack = prepare_mission(
        vehicle_key="eactros_600", od_id="agadir_casa", payload=5300.0, soc=0.8
    )
    mid = pack["meta"]["mission_id"]
    tmpl = set(pack["context"]["prepared"][mid].template.stations.keys())
    key_of = {s.id: s.station_key for s in pack["cfg"].sites}
    invest = INFRA["I1"]
    aware, _, n_a = installed_for_model(
        invest=invest, model="direction_aware", template_stations=tmpl, key_of=key_of
    )
    blind, sur, n_b = installed_for_model(
        invest=invest, model="direction_blind", template_stations=tmpl, key_of=key_of
    )
    assert aware != blind, (aware, blind, tmpl, n_a, n_b)
    assert "y_benguerir_ac" in blind
    assert sur == {"y_benguerir_ac"}
    # Active station keys after mapping
    def active(installed):
        return {key_of[i] for i in installed if i in key_of} & tmpl

    assert active(aware) == set()
    assert active(blind) == {"benguerir_ac"}
    ctrl = {
        "od_id": "agadir_casa",
        "invest": sorted(invest),
        "template_stations": sorted(tmpl),
        "aware_installed": sorted(aware),
        "blind_installed": sorted(blind),
        "surrogates": sorted(sur),
        "aware_active_keys": sorted(active(aware)),
        "blind_active_keys": sorted(active(blind)),
        "notes_aware": n_a,
        "notes_blind": n_b,
        "passed": True,
    }
    (OUT / "P0_1_positive_control.json").write_text(
        json.dumps(ctrl, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print("POSITIVE CONTROL PASSED", ctrl)
    return ctrl


def run_family() -> Path:
    path = OUT / "direction_blind_missions_repaired.csv"
    ods = [
        "casa_agadir",
        "agadir_casa",
        "casa_marrakech",
        "marrakech_casa",
        "casa_tangier",
        "casa_rabat",
    ]
    done = _done(path)
    cache: dict[tuple, dict] = {}
    for od in ods:
        for vk in ("eactros_600", "volvo_475"):
            for tag in ("I1", "I2"):
                for model in ("direction_aware", "direction_blind"):
                    key = (od, vk, tag, model)
                    if key in done:
                        continue
                    print(f"[P0.1] {model} {vk} {od} {tag}", flush=True)
                    ck = (vk, od, 5300.0, 0.8)
                    if ck not in cache:
                        cache[ck] = prepare_mission(
                            vehicle_key=vk, od_id=od, payload=5300.0, soc=0.8
                        )
                    pack = cache[ck]
                    mid = pack["meta"]["mission_id"]
                    tmpl = set(pack["context"]["prepared"][mid].template.stations.keys())
                    key_of = {s.id: s.station_key for s in pack["cfg"].sites}
                    installed, surrogates, notes = installed_for_model(
                        invest=INFRA[tag],
                        model=model,
                        template_stations=tmpl,
                        key_of=key_of,
                    )
                    t0 = time.perf_counter()
                    row = evaluate_prepared(
                        pack,
                        installed=installed,
                        max_seconds=max(float(CLOSURE_MAX_SECONDS), 300.0),
                        max_expansions=1_000_000,
                        include_energy_only=False,
                    )
                    print(
                        f"  installed={sorted(installed)} sur={sorted(surrogates)} "
                        f"-> {row.get('status')} served={row.get('operationally_served')} "
                        f"sec={time.perf_counter()-t0:.1f}",
                        flush=True,
                    )
                    row["infra_tag"] = tag
                    row["access_model"] = model
                    row["installed_invest"] = ",".join(sorted(INFRA[tag]))
                    row["installed_effective"] = ",".join(sorted(installed))
                    row["surrogate_sites"] = ",".join(sorted(surrogates))
                    row["template_stations"] = ",".join(sorted(tmpl))
                    row["mapping_notes"] = json.dumps(notes)
                    row["treatment_changed"] = sorted(installed) != sorted(
                        installed_for_model(
                            invest=INFRA[tag],
                            model="direction_aware",
                            template_stations=tmpl,
                            key_of=key_of,
                        )[0]
                    )
                    row["family"] = "direction_blind_repaired_ts2"
                    row["zero_transfer_assumption"] = True
                    row["direction_blind_not_physical_certification"] = True
                    row["authoritative"] = True
                    _append(path, row)
                    done.add(key)
    return path


def write_tables(path: Path) -> None:
    df = pd.read_csv(path)
    _guarded_to_csv(df, TAB / "R-T27_direction_blind_missions.csv", index=False, lineterminator="\n")
    cov = (
        df.groupby(["vehicle_key", "infra_tag", "access_model"])["operationally_served"]
        .sum()
        .reset_index()
    )
    _guarded_to_csv(cov, TAB / "R-T27b_direction_blind_coverage.csv", index=False, lineterminator="\n")
    wide = df.pivot_table(
        index=["od_id", "vehicle_key", "infra_tag"],
        columns="access_model",
        values="operationally_served",
        aggfunc="first",
    ).reset_index()
    if "direction_aware" in wide.columns and "direction_blind" in wide.columns:
        wide["unlocked_by_blind"] = (~wide["direction_aware"].astype(bool)) & (
            wide["direction_blind"].astype(bool)
        )
        wide["treatment_exposed"] = df.groupby(["od_id", "vehicle_key", "infra_tag"])[
            "treatment_changed"
        ].max().reindex(
            pd.MultiIndex.from_frame(wide[["od_id", "vehicle_key", "infra_tag"]])
        ).to_numpy()
        _guarded_to_csv(wide, TAB / "R-T27c_direction_blind_paired.csv", index=False, lineterminator="\n")
    # Exposure summary
    n_exposed = int(df[df.access_model == "direction_blind"]["treatment_changed"].sum())
    summary = {
        "n_cells": len(df),
        "n_blind_treatments": int((df.access_model == "direction_blind").sum()),
        "n_blind_with_changed_access": n_exposed,
        "n_surrogate_nonempty": int(
            (df["surrogate_sites"].fillna("").astype(str).str.len() > 0).sum()
        ),
        "n_unlocked": int(wide["unlocked_by_blind"].sum()) if "unlocked_by_blind" in wide else None,
    }
    (OUT / "P0_1_direction_blind_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print("SUMMARY", summary)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    withdraw_invalid_historical()
    run_positive_control()
    path = run_family()
    write_tables(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
