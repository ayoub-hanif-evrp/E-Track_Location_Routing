#!/usr/bin/env python3
"""Nine-site portfolio enumeration with local-equivalence reuse."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import itertools
import json
import time
from collections import defaultdict
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import case_identity, load_ckpt, prepare_protocol, read_csv, replay_actions, save_ckpt, solve_installed, write_csv
from astra_review.ops_instance import operational_instance
from astra_review.paths import FE, PRIMARY_GEOMETRY, ROOT, RUN, panel_index_csv, primary_panel_csv
from astra_review.session import load_solver_actions, prepared_parts
from morocco_etruck.optimization.multiroute_placement_evaluation import active_keys_for_installed
from astra_review.declared_infra import I_MAP, NINE_SITE_IDS, installed_ids_for_declared, installed_ids_for_infra

SITES = sorted(NINE_SITE_IDS)


def all_subsets(ids: list[str]) -> list[frozenset[str]]:
    out = []
    for k in range(len(ids) + 1):
        for comb in itertools.combinations(ids, k):
            out.append(frozenset(comb))
    return out


def subset_id(s: frozenset[str]) -> str:
    return "empty" if not s else "+".join(sorted(s))


def keyset(local_keys: str) -> frozenset[str]:
    return frozenset(filter(None, (local_keys or "").split(",")))


def ckpt_stem(vehicle: str, od: str, soc: float, local: frozenset[str]) -> str:
    local_txt = ",".join(sorted(local)) or "none"
    return f"{vehicle}_{od}_{soc}_{local_txt}".replace("|", "_").replace(",", "-")


def save_actions(path: Path, solved: dict) -> str | None:
    raw = solved.get("solver_action_trace_json")
    if not raw:
        return None
    path.write_text(
        json.dumps({"solver_action_trace_json": raw}, default=str),
        encoding="utf-8",
    )
    return str(path)


def actions_from_record(rec: dict, index_rows: list[dict], pack: dict, installed_lookup) -> list[dict] | None:
    action_path = rec.get("action_path")
    if action_path and Path(action_path).is_file():
        return load_solver_actions(Path(action_path))
    tag = rec.get("reuse_tag")
    if tag:
        match = next(
            (
                r
                for r in index_rows
                if r["vehicle_key"] == rec["vehicle_key"]
                and r["od_id"] == rec["od_id"]
                and float(r["soc_frac"]) == float(rec["soc_frac"])
                and r["infra_tag"] == tag
                and r.get("evidence_path")
            ),
            None,
        )
        if match:
            return load_solver_actions(ROOT / match["evidence_path"])
    return None


def recover_actions(rec: dict, pack: dict, members_by_local: dict, ckpt: Path, index_rows: list[dict]) -> list[dict] | None:
    existing = actions_from_record(rec, index_rows, pack, None)
    if existing:
        return existing
    local = keyset(rec.get("local_keys") or "")
    members = members_by_local.get(local)
    if not members or rec.get("disposition") != "F":
        return None
    installed = installed_ids_for_declared(members[0])
    solved = solve_installed(pack, installed, refrigeration_on=True)
    if solved.get("disposition") != "F":
        return None
    ap = ckpt / f"{ckpt_stem(rec['vehicle_key'], rec['od_id'], float(rec['soc_frac']), local)}.actions.json"
    rec["action_path"] = save_actions(ap, solved)
    rec["min_soc"] = solved.get("min_soc")
    return actions_from_record(rec, index_rows, pack, None)


def nested_witness(pack, installed, local: frozenset[str], prior: list[dict], index_rows, ckpt, members_by_local) -> dict | None:
    candidates = [
        r
        for r in prior
        if r.get("disposition") == "F" and keyset(r.get("local_keys") or "") <= local and keyset(r.get("local_keys") or "")
    ]
    candidates.sort(key=lambda r: len(keyset(r.get("local_keys") or "")), reverse=True)
    for rec in candidates:
        actions = recover_actions(rec, pack, members_by_local, ckpt, index_rows)
        if not actions:
            continue
        fx = replay_actions(
            pack,
            installed,
            actions,
            refrigeration_on=True,
            name=f"nested|{rec['local_id']}",
        )
        if fx.get("replay_ok") and fx.get("charge_ok") is True and fx.get("hos_ok") is True:
            return {
                "disposition": "F",
                "reason": f"nested_witness_from:{rec['local_id']}",
                "evidence_level": "fresh_replay",
                "min_soc": fx.get("min_soc"),
                "nested_from": rec["local_id"],
                "charge_ok": fx.get("charge_ok"),
                "hos_ok": fx.get("hos_ok"),
                "discrete_ok": fx.get("discrete_ok"),
                "continuous_ok": fx.get("continuous_ok"),
            }
    return None


def main() -> int:
    out = RUN / "phase3" / "portfolio"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    panel = read_csv(primary_panel_csv())
    index_rows = read_csv(panel_index_csv())
    cases = sorted({(r["vehicle_key"], r["od_id"], float(r["soc_frac"])) for r in panel})
    keys_csv = {r["od_id"]: set(filter(None, (r["station_keys_on_union"] or "").split(","))) for r in read_csv(FE / "dataset/od_station_keys_on_union.csv")}
    subsets = all_subsets(SITES)
    assert len(subsets) == 512

    local_rows = []
    map_rows = []
    n_prep = n_solve = n_reuse = n_replay = n_nested = 0
    t0 = time.perf_counter()
    primary_local = {}

    for vehicle, od, soc in cases:
        pack = prepare_protocol(vehicle_key=vehicle, od_id=od, soc=soc, geometry_version=PRIMARY_GEOMETRY)
        n_prep += 1
        ctx, tmpl, cfg, meta = prepared_parts(pack)
        csv_keys = keys_csv.get(od, set())
        template_keys = set(tmpl.stations)
        if csv_keys - template_keys:
            raise RuntimeError(f"CSV keys missing from template for {od}: {csv_keys - template_keys}")
        for tag in ("I0", "I1", "I2", "I3"):
            inst, permitted = operational_instance(pack, installed=installed_ids_for_infra(tag), name=f"map|{tag}")
            primary_local[(vehicle, od, soc, tag)] = frozenset(permitted)
        groups: dict[frozenset[str], list[frozenset[str]]] = defaultdict(list)
        for sub in subsets:
            installed = installed_ids_for_declared(sub)
            permitted = frozenset(active_keys_for_installed(list(cfg.sites), set(installed), tmpl))
            groups[permitted].append(sub)
            map_rows.append(
                {
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "soc_frac": soc,
                    "portfolio_id": subset_id(sub),
                    "n_sites": len(sub),
                    "local_keys": ",".join(sorted(permitted)),
                    "n_local_keys": len(permitted),
                }
            )
        prior: list[dict] = []
        for local, members in sorted(groups.items(), key=lambda kv: (len(kv[0]), ",".join(sorted(kv[0])))):
            reuse_tag = None
            for tag in ("I0", "I1", "I2", "I3"):
                if primary_local[(vehicle, od, soc, tag)] == local:
                    reuse_tag = tag
                    break
            local_id = f"{vehicle}|{od}|{soc}|{','.join(sorted(local)) or 'none'}"
            stem = ckpt_stem(vehicle, od, soc, local)
            cpath = ckpt / f"{stem}.json"
            ident = case_identity(
                case_key=local_id,
                settings={
                    "payload": 5300.0,
                    "q": 2,
                    "time_step_min": 2,
                    "soc_min": 0.10,
                    "weather_id": "cool",
                    "refrigeration_on": True,
                    "geometry": PRIMARY_GEOMETRY,
                    "local_keys": ",".join(sorted(local)),
                },
            )
            cached = load_ckpt(cpath, ident)
            installed = installed_ids_for_declared(members[0])
            if cached and cached.get("disposition") in {"F", "I"}:
                rec = cached
            elif reuse_tag is not None:
                prow = next(r for r in panel if r["vehicle_key"] == vehicle and r["od_id"] == od and float(r["soc_frac"]) == soc and r["infra_tag"] == reuse_tag)
                rec = {
                    "local_id": local_id,
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "soc_frac": soc,
                    "local_keys": ",".join(sorted(local)),
                    "disposition": prow["disposition"],
                    "reason": f"reused_primary_{reuse_tag}",
                    "evidence_level": "proven_equivalent_reuse",
                    "min_soc": prow.get("min_soc"),
                    "n_portfolios": len(members),
                    "reuse_tag": reuse_tag,
                    "charge_ok": prow.get("charge_ok"),
                    "hos_ok": prow.get("hos_ok"),
                    "geometry": prow.get("geometry") or PRIMARY_GEOMETRY,
                }
                n_reuse += 1
                save_ckpt(cpath, rec, ident)
            else:
                nested = nested_witness(pack, installed, local, prior, index_rows, ckpt, groups)
                if nested is not None:
                    n_nested += 1
                    n_replay += 1
                    rec = {
                        "local_id": local_id,
                        "vehicle_key": vehicle,
                        "od_id": od,
                        "soc_frac": soc,
                        "local_keys": ",".join(sorted(local)),
                        "n_portfolios": len(members),
                        "representative": subset_id(members[0]),
                        "reuse_tag": None,
                        **nested,
                    }
                    save_ckpt(cpath, rec, ident)
                    print(rec["disposition"], local_id, rec["reason"], flush=True)
                elif cached and cached.get("disposition") == "U":
                    # Do not repeat an unchanged timeout. Keep the unresolved bound.
                    rec = cached
                    print("U", local_id, rec.get("reason"), "kept", flush=True)
                else:
                    solved = solve_installed(pack, installed, refrigeration_on=True)
                    n_solve += 1
                    rec = {
                        "local_id": local_id,
                        "vehicle_key": vehicle,
                        "od_id": od,
                        "soc_frac": soc,
                        "local_keys": ",".join(sorted(local)),
                        "disposition": solved["disposition"],
                        "reason": solved["reason"],
                        "evidence_level": solved["evidence_level"],
                        "min_soc": solved.get("min_soc"),
                        "objective": solved.get("objective"),
                        "solver_status": solved.get("solver_status"),
                        "termination_reason": solved.get("termination_reason"),
                        "n_expansions": solved.get("n_expansions"),
                        "n_portfolios": len(members),
                        "representative": subset_id(members[0]),
                        "reuse_tag": None,
                        "charge_ok": solved.get("charge_ok"),
                        "hos_ok": solved.get("hos_ok"),
                        "discrete_ok": solved.get("discrete_ok"),
                        "continuous_ok": solved.get("continuous_ok"),
                    }
                    if solved.get("disposition") == "F":
                        rec["action_path"] = save_actions(ckpt / f"{stem}.actions.json", solved)
                    save_ckpt(cpath, rec, ident)
                    print(rec["disposition"], local_id, rec["reason"], flush=True)
            local_rows.append(rec)
            prior.append(rec)

    write_csv(out / "portfolio_map.csv", map_rows)
    write_csv(out / "local_settings.csv", local_rows)

    local_index = {(r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["local_keys"]): r for r in local_rows}
    map_index = {(r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["portfolio_id"]): r["local_keys"] for r in map_rows}
    scores = []
    for sub in subsets:
        pid = subset_id(sub)
        served = unresolved = 0
        for vehicle, od, soc in cases:
            loc = local_index[(vehicle, od, soc, map_index[(vehicle, od, soc, pid)])]
            if loc["disposition"] == "F":
                served += 1
            elif loc["disposition"] == "U":
                unresolved += 1
        scores.append(
            {
                "portfolio_id": pid,
                "n_sites": len(sub),
                "served_of_34": served,
                "unresolved_of_34": unresolved,
                "coverage_lo": served / 34,
                "coverage_hi": (served + unresolved) / 34,
                "is_original_I0": sub == I_MAP["I0"],
                "is_original_I1": sub == I_MAP["I1"],
                "is_original_I2": sub == I_MAP["I2"],
                "is_original_I3": sub == I_MAP["I3"],
            }
        )
    write_csv(out / "portfolio_scores.csv", scores)
    triples = [r for r in scores if r["n_sites"] == 3]
    triples_sorted = sorted(triples, key=lambda r: (-r["served_of_34"], r["unresolved_of_34"], r["portfolio_id"]))
    best = triples_sorted[0]["served_of_34"] if triples_sorted else None
    orig = next(r for r in triples if r["is_original_I3"])
    rank = 1 + sum(1 for r in triples if r["served_of_34"] > orig["served_of_34"])
    ties = [r["portfolio_id"] for r in triples if r["served_of_34"] == orig["served_of_34"]]
    write_csv(out / "three_site_comparison.csv", triples_sorted)
    summary = {
        "n_global_subsets": 512,
        "n_cases": len(cases),
        "n_local_settings": len(local_rows),
        "n_prepare": n_prep,
        "n_reuse": n_reuse,
        "n_solve": n_solve,
        "n_replay": n_replay,
        "n_nested_witness": n_nested,
        "n_local_U": sum(1 for r in local_rows if r["disposition"] == "U"),
        "expanded_evaluations": 512 * len(cases),
        "original_I3_served": orig["served_of_34"],
        "original_I3_unresolved": orig["unresolved_of_34"],
        "original_I3_rank_among_triples": rank,
        "original_I3_ties": ties,
        "best_triple_served": best,
        "n_best_triples": sum(1 for r in triples if r["served_of_34"] == best),
        "wall_s": time.perf_counter() - t0,
        "note": "Expanded rows are not independent optimizations. Nested witnesses establish feasibility only.",
    }
    (out / "portfolio_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
