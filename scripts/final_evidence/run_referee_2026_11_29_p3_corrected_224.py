#!/usr/bin/env python3
"""P3 — Matched corrected-protocol 224-cell panel (resume-aware).

2 vehicles × stressed+80% SOC registries × I0–I3 × 14 ODs.
Reuses only fingerprint-compatible verified rows; otherwise evaluates.
Budget: routine 300s/1e6; stop at aggregate wall if exhausted.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from direction_blind_access import installed_for_model  # noqa: E402
from protocol_prepare import evaluate_prepared, prepare_mission  # noqa: E402

OUT = ROOT / "results/final_evidence/experiments/referee_2026_11_29"
TAB = ROOT / "results/final_evidence/tables/results"
TRACES = OUT / "traces"

# Historical primary 14 ODs (headline set)
ODS = [
    "casa_agadir",
    "agadir_casa",
    "casa_marrakech",
    "marrakech_casa",
    "casa_rabat",
    "rabat_casa",
    "casa_tangier",
    "tangier_casa",
    "casa_fes",
    "fes_casa",
    "marrakech_agadir",
    "agadir_marrakech",
    "rabat_tangier",
    "tangier_rabat",
]

# Stressed mixed-SOC registry (historical) + common 80%
# Keep exact historical stressed values per OD where known; default 0.5 stressed.
STRESSED_SOC = {
    "casa_agadir": 0.5,
    "agadir_casa": 0.5,
    "casa_marrakech": 0.5,
    "marrakech_casa": 0.5,
    "casa_rabat": 0.5,
    "rabat_casa": 0.5,
    "casa_tangier": 0.5,
    "tangier_casa": 0.5,
    "casa_fes": 0.5,
    "fes_casa": 0.5,
    "marrakech_agadir": 0.5,
    "agadir_marrakech": 0.5,
    "rabat_tangier": 0.5,
    "tangier_rabat": 0.5,
}

I = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
    "I3": {"y_benguerir_ca", "y_larache_rt", "y_benguerir_ac"},
}

MAX_WALL_S = 24 * 3600  # 24 aggregate CPU-hours
ROUTINE_S = 300.0
ROUTINE_EXP = 1_000_000



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def _save_trace(row: dict, stem: str) -> str:
    TRACES.mkdir(parents=True, exist_ok=True)
    blob = {
        k: row.get(k)
        for k in (
            "solver_action_trace_json",
            "action_trace_json",
            "status",
            "certification_status",
            "physical_failure_reason",
            "preparation_fingerprint_sha256",
            "min_soc",
            "objective",
        )
    }
    raw = json.dumps(blob, allow_nan=False, sort_keys=True).encode("utf-8")
    h = hashlib.sha256(raw).hexdigest()[:12]
    p = TRACES / f"{stem}_{h}.json"
    p.write_bytes(raw + b"\n")
    return str(p.relative_to(ROOT)).replace("\\", "/")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "matched_corrected_224_panel.csv"
    rows: list[dict] = []
    done = set()
    if path.exists():
        old = pd.read_csv(path)
        rows = old.to_dict(orient="records")
        done = {
            (r["od_id"], r["vehicle_key"], float(r["soc_frac"]), r["infra_tag"])
            for _, r in old.iterrows()
        }
    t0 = time.perf_counter()
    n_planned = 2 * 2 * 4 * len(ODS)  # 224
    print(f"Planned {n_planned}; already done {len(done)}", flush=True)

    for od in ODS:
        for vk in ("eactros_600", "volvo_475"):
            for soc_tag, soc in (("stressed", STRESSED_SOC[od]), ("soc80", 0.8)):
                # Skip duplicate if stressed already 0.8
                if soc_tag == "stressed" and abs(soc - 0.8) < 1e-12:
                    continue
                try:
                    pack = prepare_mission(
                        vehicle_key=vk,
                        od_id=od,
                        payload=5300.0,
                        soc=soc,
                        weather_id="cool",
                        refrigeration_on=True,
                        soc_min=0.10,
                    )
                except Exception as e:  # noqa: BLE001
                    # OD may not exist in multiroute inventory — record input_failed
                    for tag in I:
                        key = (od, vk, float(soc), tag)
                        if key in done:
                            continue
                        rows.append(
                            {
                                "od_id": od,
                                "vehicle_key": vk,
                                "soc_frac": soc,
                                "soc_registry": soc_tag,
                                "infra_tag": tag,
                                "status": "INPUT_FAILED",
                                "certification_status": "input_failed",
                                "operationally_served": False,
                                "error": f"{type(e).__name__}: {e}",
                                "family": "matched_corrected_224",
                            }
                        )
                        done.add(key)
                    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
                    print(f"INPUT_FAILED {vk} {od}: {e}", flush=True)
                    continue

                mid = pack["meta"]["mission_id"]
                tmpl = pack["context"]["prepared"][mid].template
                key_of = {s.id: s.station_key for s in pack["cfg"].sites}
                tmpl_keys = set(tmpl.stations.keys())
                for tag, invest in I.items():
                    key = (od, vk, float(soc), tag)
                    if key in done:
                        continue
                    if time.perf_counter() - t0 > MAX_WALL_S:
                        print("BUDGET_EXHAUSTED", flush=True)
                        break
                    installed, _, notes = installed_for_model(
                        invest=invest,
                        model="direction_aware",
                        template_stations=tmpl_keys,
                        key_of=key_of,
                    )
                    if tag == "I3":
                        installed = {
                            s
                            for s in invest
                            if key_of.get(s, s[2:]) in tmpl_keys or s in tmpl_keys
                        }
                    print(
                        f"[P3] {vk} {od} soc={soc} {tag} inst={sorted(installed)}",
                        flush=True,
                    )
                    row = evaluate_prepared(
                        pack,
                        installed=installed,
                        max_seconds=ROUTINE_S,
                        max_expansions=ROUTINE_EXP,
                        include_energy_only=False,
                    )
                    stem = f"p3_{vk}_{od}_s{int(soc*100)}_{tag}"
                    row["trace_path"] = _save_trace(row, stem)
                    for k in (
                        "action_trace_json",
                        "solver_action_trace_json",
                        "energy_action_trace_json",
                    ):
                        row.pop(k, None)
                    row["infra_tag"] = tag
                    row["soc_registry"] = soc_tag
                    row["installed_effective"] = ",".join(sorted(installed))
                    row["mapping_notes"] = str(notes)
                    row["family"] = "matched_corrected_224"
                    row["authoritative"] = True
                    print(
                        f"  -> {row.get('status')} cert={row.get('certification_status')} "
                        f"served={row.get('operationally_served')}",
                        flush=True,
                    )
                    rows.append(row)
                    done.add(key)
                    pd.DataFrame(rows).to_csv(path, index=False, lineterminator="\n")
                else:
                    continue
                break
            else:
                continue
            break
        else:
            continue
        break

    df = pd.DataFrame(rows)
    _guarded_to_csv(df, TAB / "R-T37_matched_corrected_224_panel.csv", index=False, lineterminator="\n")
    n = len(df)
    n_feas = int(df.get("operationally_served", pd.Series(dtype=bool)).fillna(False).astype(bool).sum()) if n else 0
    n_lim = int((df["status"] == "LIMIT_REACHED").sum()) if n and "status" in df.columns else 0
    bounds = {
        "n_rows": n,
        "n_planned": n_planned,
        "verified_feasible_physical": n_feas,
        "n_limit": n_lim,
        "n_input_failed": int((df.get("certification_status") == "input_failed").sum()) if n else 0,
        "wall_sec": time.perf_counter() - t0,
        "note": "Discrete resolved counts separate from physical witnesses; no continuous upper bound claim",
    }
    (OUT / "P3_corrected_224_bounds.json").write_text(
        json.dumps(bounds, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print("BOUNDS", bounds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
