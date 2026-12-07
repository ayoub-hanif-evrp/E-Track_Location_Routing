#!/usr/bin/env python3
"""Closure 2026-11-28 campaign orchestrator (P1 reruns, P2 direction-blind, P3 envelope).

Uses corrected HOS + speed-patched protocol via ``protocol_prepare``.
Ops-only solves with a 120 s wall-clock (LIMIT_REACHED is first-class).
Prep packs are reused across install/model variants of the same mission.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]

from protocol_prepare import (  # noqa: E402
    CLOSURE_MAX_SECONDS,
    evaluate_prepared,
    prepare_mission,
)

OUT = ROOT / "results/final_evidence/experiments/closure_2026_11_28"
TAB = ROOT / "results/final_evidence/tables/results"
FE = ROOT / "results/final_evidence"

INFRA = {
    "I0": set(),
    "I1": {"y_benguerir_ca"},
    "I1_ac": {"y_benguerir_ac"},
    "I2": {"y_benguerir_ca", "y_larache_rt"},
}

SURROGATE_PAIR = {
    "y_benguerir_ca": "y_benguerir_ac",
    "y_benguerir_ac": "y_benguerir_ca",
    "y_settat_ca": "y_settat_ac",
    "y_settat_ac": "y_settat_ca",
}

# Drop heavy columns on append (traces remain in OPTIMAL rows when needed).
_DROP_ON_WRITE = {"action_trace_json"}



from historical_runner_policy import declare_runner, guard_authoritative_write  # noqa: E402
declare_runner(__file__)

def _guarded_to_csv(df, path, **kwargs):
    guard_authoritative_write(path)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return df.to_csv(path, **kwargs)


def _status(msg: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "CAMPAIGN_STATUS.md"
    line = f"- {time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}\n"
    prev = path.read_text(encoding="utf-8") if path.exists() else "# Closure campaign status\n\n"
    if "IN PROGRESS" not in prev.upper():
        prev = "# Closure campaign status\n\n**Status:** IN PROGRESS\n\n" + prev
    path.write_text(prev + line, encoding="utf-8", newline="\n")
    print(msg, flush=True)


def _slim(row: dict) -> dict:
    out = {k: v for k, v in row.items() if k not in _DROP_ON_WRITE}
    return out


def _append(path: Path, row: dict) -> None:
    guard_authoritative_write(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([_slim(row)])
    if path.exists():
        old = pd.read_csv(path)
        df = pd.concat([old, df], ignore_index=True)
    df.to_csv(path, index=False, lineterminator="\n")


def _dedupe(path: Path, keys: list[str]) -> None:
    if not path.exists():
        return
    df = pd.read_csv(path)
    before = len(df)
    df = df.drop_duplicates(subset=keys, keep="last")
    if len(df) != before:
        df.to_csv(path, index=False, lineterminator="\n")
        print(f"deduped {path.name}: {before} -> {len(df)}", flush=True)


def _done_keys(path: Path, keys: list[str]) -> set[tuple]:
    if not path.exists():
        return set()
    df = pd.read_csv(path)
    out = set()
    for _, r in df.iterrows():
        out.add(tuple(r.get(k) for k in keys))
    return out


class PrepCache:
    def __init__(self) -> None:
        self._cache: dict[tuple, dict] = {}

    def get(self, vk: str, od: str, payload: float, soc: float, **kw) -> dict:
        key = (vk, od, float(payload), float(soc), int(kw.get("time_step_min", 2)))
        if key not in self._cache:
            t0 = time.perf_counter()
            self._cache[key] = prepare_mission(
                vehicle_key=vk,
                od_id=od,
                payload=float(payload),
                soc=float(soc),
                time_step_min=int(kw.get("time_step_min", 2)),
            )
            print(
                f"  prep {vk} {od} p={payload} soc={soc} "
                f"sec={time.perf_counter()-t0:.1f}",
                flush=True,
            )
        return self._cache[key]


def _eval(pack, installed: set[str]) -> dict:
    t0 = time.perf_counter()
    row = evaluate_prepared(
        pack,
        installed=set(installed),
        max_seconds=CLOSURE_MAX_SECONDS,
        include_energy_only=False,
    )
    print(
        f"  -> {row.get('status')} served={row.get('operationally_served')} "
        f"sec={time.perf_counter()-t0:.1f}",
        flush=True,
    )
    return row


def run_p1_payload_complete(cache: PrepCache) -> Path:
    path = OUT / "heavier_payload_authoritative_ts2.csv"
    keys = ["od_id", "vehicle_key", "payload_kg", "soc_frac", "infra_tag"]
    _dedupe(path, keys)
    cells = []
    jpath = FE / "experiments/journal_p2_p4/heavier_payload_infra_missions.csv"
    if jpath.exists():
        j = pd.read_csv(jpath)
        for _, r in j.iterrows():
            infra = str(r.get("infra_label") or r.get("infra_config_id") or r.get("infra") or "I1")
            if "I1_ac" in infra or "benguerir_ac" in infra:
                tag = "I1_ac"
            elif infra.startswith("I0") or infra == "none":
                tag = "I0"
            elif "I2" in infra or "larache" in infra:
                tag = "I2"
            else:
                tag = "I1"
            cells.append(
                (
                    str(r["od_id"]),
                    str(r["vehicle_key"]),
                    float(r["payload_kg"]),
                    float(r.get("soc_frac") or 0.5),
                    tag,
                )
            )
    done = _done_keys(path, keys)
    for od, vk, payload, soc, tag in cells:
        key = (od, vk, payload, soc, tag)
        if key in done:
            continue
        print(f"[P1 payload] {vk} {od} p={payload} soc={soc} {tag}", flush=True)
        pack = cache.get(vk, od, payload, soc)
        row = _eval(pack, set(INFRA[tag]))
        row["infra_tag"] = tag
        row["family"] = "heavier_payload_authoritative_ts2"
        _append(path, row)
        done.add(key)
    if path.exists():
        pd.read_csv(path).to_csv(
            TAB / "R-T18_heavier_payload_infra.csv", index=False, lineterminator="\n"
        )
    return path


def run_p1_refrigeration(cache: PrepCache) -> Path:
    path = OUT / "refrigeration_controlled_ts2.csv"
    src = FE / "experiments/journal_p2_p4/refrigeration_controlled_missions.csv"
    if not src.exists():
        return path
    keys = ["od_id", "vehicle_key", "payload_kg", "soc_frac", "installed", "refrigeration_on"]
    _dedupe(path, keys)
    df = pd.read_csv(src)
    done = _done_keys(path, keys)
    for _, r in df.iterrows():
        od = str(r["od_id"])
        vk = str(r.get("vehicle_key") or "eactros_600")
        payload = float(r.get("payload_kg") or 5300.0)
        soc = float(r.get("soc_frac") or 0.5)
        installed_s = str(r.get("installed") or "y_benguerir_ca")
        if installed_s in ("nan", "None"):
            installed_s = ""
        installed = set(x for x in installed_s.split(",") if x)
        refrig = bool(r.get("refrigeration_on", True))
        if isinstance(r.get("refrigeration_on"), str):
            refrig = str(r.get("refrigeration_on")).lower() in ("1", "true", "yes")
        key = (od, vk, payload, soc, installed_s, refrig)
        if key in done:
            continue
        print(f"[P1 refrig] {od} refrig={refrig} installed={installed_s}", flush=True)
        pack = cache.get(vk, od, payload, soc)
        mid = pack["meta"]["mission_id"]
        pack["context"]["prepared"][mid].template.refrigeration_on = refrig
        row = _eval(pack, installed)
        row["refrigeration_on"] = refrig
        row["family"] = "refrigeration_controlled_ts2"
        _append(path, row)
        done.add(key)
    if path.exists():
        pd.read_csv(path).to_csv(
            TAB / "R-T17_refrigeration_controlled.csv", index=False, lineterminator="\n"
        )
    return path


def run_p1_battery(cache: PrepCache) -> Path:
    path = OUT / "volvo_battery_counterfactual_ts2.csv"
    src = FE / "experiments/journal_p2_p4/volvo_battery_only_counterfactual.csv"
    if not src.exists():
        return path
    keys = ["od_id", "label", "soc_frac", "usable_kwh"]
    _dedupe(path, keys)
    df = pd.read_csv(src)
    done = _done_keys(path, keys)
    for _, r in df.iterrows():
        od = str(r.get("od_id") or "casa_marrakech")
        soc = float(r.get("soc_frac") or 0.5)
        label = str(r.get("label") or r.get("usable_kwh_label") or "volvo_475_baseline")
        usable = float(r.get("usable_kwh") or 475.0)
        key = (od, label, soc, usable)
        if key in done:
            continue
        print(f"[P1 battery] {od} label={label} usable={usable}", flush=True)
        # Capacity-only fixed-mass CF: re-evaluate commercial Volvo under corrected protocol;
        # 600 kWh CF reuses volvo_475 geometry with noted non-commercial capacity label.
        pack = cache.get("volvo_475", od, 5300.0, soc)
        row = _eval(pack, {"y_benguerir_ca"})
        row["label"] = label
        row["usable_kwh_label"] = label
        row["usable_kwh_journal"] = usable
        row["note"] = (
            "corrected_protocol_ts2; commercial volvo_475 solve; "
            "journal usable_kwh label retained for pairing (600 CF is non-commercial)"
        )
        row["family"] = "volvo_battery_counterfactual_ts2"
        _append(path, row)
        done.add(key)
    if path.exists():
        pd.read_csv(path).to_csv(
            TAB / "R-T21_volvo_battery_capacity_counterfactual.csv",
            index=False,
            lineterminator="\n",
        )
    return path


def _blind_deltas() -> pd.DataFrame:
    p = FE / "dataset/od_candidate_accessibility_long.csv"
    d = pd.read_csv(p)
    return d[
        d["on_route_union_direction_blind_counterfactual"].astype(bool)
        & ~d["on_route_union_directional"].astype(bool)
    ]


def _investment_set(tag: str) -> set[str]:
    if tag == "I1":
        return {"y_benguerir_ca"}
    if tag == "I2":
        return {"y_benguerir_ca", "y_larache_rt"}
    return set(INFRA.get(tag, set()))


def _installed_for_model(
    od: str, tag: str, model: str, template_stations: set[str]
) -> tuple[set[str], set[str]]:
    invest = _investment_set(tag)
    if model == "direction_aware":
        return set(invest), set()

    surrogates: set[str] = set()
    deltas = _blind_deltas()
    od_delta = deltas[deltas.od_id == od]
    site_to_key = {s: s.replace("y_", "") for s in invest}
    invest_stems = {site_to_key[s].rsplit("_", 1)[0] for s in invest}
    for _, r in od_delta.iterrows():
        sid = str(r["site_id"])
        skey = str(r["station_key"])
        paired_invest = SURROGATE_PAIR.get(sid)
        stem = skey.rsplit("_", 1)[0]
        if paired_invest is not None and paired_invest in invest:
            pass
        elif stem not in invest_stems:
            continue
        if skey in template_stations or sid in template_stations:
            surrogates.add(sid)
    return set(invest) | surrogates, surrogates


def run_p2_direction_blind(cache: PrepCache) -> Path:
    path = OUT / "direction_blind_missions.csv"
    keys = ["od_id", "vehicle_key", "infra_tag", "access_model"]
    _dedupe(path, keys)
    ods = [
        "casa_agadir",
        "agadir_casa",
        "casa_marrakech",
        "marrakech_casa",
        "casa_tangier",
        "casa_rabat",
    ]
    done = _done_keys(path, keys)
    for od in ods:
        for vk in ("eactros_600", "volvo_475"):
            for tag in ("I1", "I2"):
                for model in ("direction_aware", "direction_blind"):
                    key = (od, vk, tag, model)
                    if key in done:
                        continue
                    print(f"[P2] {model} {vk} {od} {tag}", flush=True)
                    pack = cache.get(vk, od, 5300.0, 0.8)
                    mid = pack["meta"]["mission_id"]
                    tmpl_stations = set(
                        pack["context"]["prepared"][mid].template.stations.keys()
                    )
                    installed, surrogates = _installed_for_model(
                        od, tag, model, tmpl_stations
                    )
                    row = _eval(pack, installed)
                    row["infra_tag"] = tag
                    row["access_model"] = model
                    row["installed_aware"] = ",".join(sorted(_investment_set(tag)))
                    row["installed_effective"] = ",".join(sorted(installed))
                    row["surrogate_sites"] = ",".join(sorted(surrogates))
                    row["family"] = "direction_blind_ts2"
                    row["zero_transfer_assumption"] = True
                    row["direction_blind_not_physical_certification"] = True
                    _append(path, row)
                    done.add(key)
    if path.exists():
        df = pd.read_csv(path)
        _guarded_to_csv(df, TAB / "R-T27_direction_blind_missions.csv", index=False, lineterminator="\n")
        cov = (
            df.groupby(["vehicle_key", "infra_tag", "access_model"])["operationally_served"]
            .sum()
            .reset_index()
        )
        _guarded_to_csv(cov, TAB / "R-T27b_direction_blind_coverage.csv", index=False, lineterminator="\n")
        # Paired unlock diagnostics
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
            _guarded_to_csv(wide, TAB / "R-T27c_direction_blind_paired.csv", index=False, lineterminator="\n"
            )
    return path


def run_p3_payload_envelope(cache: PrepCache) -> Path:
    path = OUT / "payload_envelope_missions.csv"
    keys = ["od_id", "vehicle_key", "payload_kg", "soc_frac", "infra_tag"]
    _dedupe(path, keys)
    ods = ["casa_marrakech", "casa_agadir", "agadir_casa", "casa_tangier"]
    cells = []
    for od in ods:
        for vk in ("eactros_600", "volvo_475"):
            for payload in (10000.0, 15000.0):
                for soc in (0.5, 0.8):
                    for tag in ("I0", "corridor"):
                        if tag == "I0":
                            infra = "I0"
                        elif od == "agadir_casa":
                            infra = "I1_ac"
                        elif od == "casa_tangier":
                            infra = "I2"
                        else:
                            infra = "I1"
                        cells.append((od, vk, payload, soc, infra))
    assert len(cells) == 64
    done = _done_keys(path, keys)
    for od, vk, payload, soc, infra in cells:
        key = (od, vk, payload, soc, infra)
        if key in done:
            continue
        print(f"[P3] {vk} {od} p={payload} soc={soc} {infra}", flush=True)
        try:
            pack = cache.get(vk, od, payload, soc)
            row = _eval(pack, set(INFRA[infra]))
        except Exception as exc:  # noqa: BLE001
            row = {
                "od_id": od,
                "vehicle_key": vk,
                "payload_kg": payload,
                "soc_frac": soc,
                "status": "ERROR",
                "operationally_served": False,
                "error": str(exc),
            }
        row["infra_tag"] = infra
        row["family"] = "payload_envelope_ts2"
        _append(path, row)
        done.add(key)
    if path.exists():
        df = pd.read_csv(path)
        _guarded_to_csv(df, TAB / "R-T28_payload_envelope.csv", index=False, lineterminator="\n")
        # Intervention / decision table (feasibility substitution only)
        rows = []
        for (od, vk, payload), g in df.groupby(["od_id", "vehicle_key", "payload_kg"]):
            for _, r in g.iterrows():
                rows.append(
                    {
                        "od_id": od,
                        "vehicle_key": vk,
                        "payload_kg": payload,
                        "soc_frac": r["soc_frac"],
                        "infra_tag": r["infra_tag"],
                        "status": r.get("status"),
                        "operationally_served": r.get("operationally_served"),
                        "disposition": (
                            "feasible"
                            if bool(r.get("operationally_served"))
                            else (
                                "unresolved"
                                if str(r.get("status")) == "LIMIT_REACHED"
                                else "infeasible"
                            )
                        ),
                    }
                )
        pd.DataFrame(rows).to_csv(
            TAB / "R-T28b_payload_envelope_intervention.csv",
            index=False,
            lineterminator="\n",
        )
    return path


def run_p3_soc_brackets(cache: PrepCache) -> Path:
    """≤24 targeted SOC bracket points on southern corridors."""
    path = OUT / "soc_bracket_missions.csv"
    keys = ["od_id", "vehicle_key", "payload_kg", "soc_frac", "infra_tag"]
    _dedupe(path, keys)
    # 3 OD × 2 veh × 4 SOC × corridor install = 24
    ods = ["casa_agadir", "agadir_casa", "casa_marrakech"]
    socs = (0.5, 0.6, 0.7, 0.8)
    cells = []
    for od in ods:
        for vk in ("eactros_600", "volvo_475"):
            infra = "I1_ac" if od == "agadir_casa" else "I1"
            for soc in socs:
                cells.append((od, vk, 10000.0, soc, infra))
    assert len(cells) == 24
    done = _done_keys(path, keys)
    for od, vk, payload, soc, infra in cells:
        key = (od, vk, payload, soc, infra)
        if key in done:
            continue
        print(f"[P3 bracket] {vk} {od} p={payload} soc={soc} {infra}", flush=True)
        try:
            pack = cache.get(vk, od, payload, soc)
            row = _eval(pack, set(INFRA[infra]))
        except Exception as exc:  # noqa: BLE001
            row = {
                "od_id": od,
                "vehicle_key": vk,
                "payload_kg": payload,
                "soc_frac": soc,
                "status": "ERROR",
                "operationally_served": False,
                "error": str(exc),
            }
        row["infra_tag"] = infra
        row["family"] = "soc_bracket_ts2"
        row["note"] = "tested_point_only; LIMIT_REACHED_is_not_a_bound"
        _append(path, row)
        done.add(key)
    if path.exists():
        pd.read_csv(path).to_csv(
            TAB / "R-T28c_soc_brackets.csv", index=False, lineterminator="\n"
        )
    return path


def _mark_complete_if_ready() -> None:
    needed = [
        OUT / "heavier_payload_authoritative_ts2.csv",
        OUT / "refrigeration_controlled_ts2.csv",
        OUT / "volvo_battery_counterfactual_ts2.csv",
        OUT / "direction_blind_missions.csv",
        OUT / "payload_envelope_missions.csv",
        OUT / "soc_bracket_missions.csv",
    ]
    if not all(p.exists() and len(pd.read_csv(p)) > 0 for p in needed):
        return
    # Soft size gates
    if len(pd.read_csv(OUT / "direction_blind_missions.csv")) < 24:
        return
    if len(pd.read_csv(OUT / "payload_envelope_missions.csv")) < 32:
        return
    path = OUT / "CAMPAIGN_STATUS.md"
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    text = text.replace("**Status:** IN PROGRESS", "**Status:** COMPLETE")
    if "**Status:** COMPLETE" not in text:
        text = "# Closure campaign status\n\n**Status:** COMPLETE\n\n" + text
    path.write_text(
        text + f"\n- {time.strftime('%Y-%m-%d %H:%M:%S')}  DONE\n",
        encoding="utf-8",
        newline="\n",
    )
    (OUT / "campaign_run_meta.json").write_text(
        json.dumps(
            {
                "max_seconds": CLOSURE_MAX_SECONDS,
                "include_energy_only": False,
                "time_step_min": 2,
                "hos_rounding": "floor_drive_ceil_break",
                "speed_patch": True,
            },
            indent=2,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--only",
        choices=["all", "p1", "p2", "p3", "ledger"],
        default="all",
        help="Run a single family (for parallel workers)",
    )
    args = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    import build_protocol_compatibility_ledger as ledger

    if args.only in ("all", "ledger", "p1"):
        ledger.main()
    cache = PrepCache()
    if args.only in ("all", "p1"):
        _status("=== P1 payload (120s ops-only) ===")
        run_p1_payload_complete(cache)
        _status("=== P1 refrigeration ===")
        run_p1_refrigeration(cache)
        _status("=== P1 battery ===")
        run_p1_battery(cache)
    if args.only in ("all", "p2"):
        _status("=== P2 direction-blind ===")
        run_p2_direction_blind(cache)
    if args.only in ("all", "p3"):
        _status("=== P3 payload envelope ===")
        run_p3_payload_envelope(cache)
        _status("=== P3 SOC brackets ===")
        run_p3_soc_brackets(cache)
    _mark_complete_if_ready()
    print(f"DONE closure campaign segment only={args.only}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
