#!/usr/bin/env python3
"""Evaluate the original triple and tied leading triples under alternative terrain/speed."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import json
import time
from collections import defaultdict
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.eval_ops import (  # noqa: E402
    case_identity,
    load_ckpt,
    prepare_protocol,
    read_csv,
    replay_actions,
    save_ckpt,
    solve_installed,
    write_csv,
)
from astra_review.paths import PRIMARY_GEOMETRY, RUN, family_table, primary_panel_csv  # noqa: E402
from astra_review.session import parse_action_blob  # noqa: E402
from astra_review.declared_infra import installed_ids_for_declared  # noqa: E402

SLICES = [
    ("stored", False, "prescribed"),
    ("glo30_ma90", True, "peak"),
]
ORIGINAL = "y_benguerir_ac+y_benguerir_ca+y_larache_rt"


def subset_from_id(pid: str) -> set[str]:
    if pid == "empty":
        return set()
    return set(pid.split("+"))


def keyset(local_keys: str) -> frozenset[str]:
    return frozenset(filter(None, (local_keys or "").split(",")))


def cell_stem(cell: str) -> str:
    return cell.replace("|", "_").replace(",", "-")


def actions_path(ckpt: Path, cell: str) -> Path:
    return ckpt / f"{cell_stem(cell)}.actions.json"


def ident_for(cell: str, terrain: str, speed: str, local_keys: str):
    return case_identity(
        case_key=cell,
        settings={
            "payload": 5300.0,
            "q": 2,
            "time_step_min": 2,
            "soc_min": 0.10,
            "weather_id": "cool",
            "refrigeration_on": True,
            "geometry": PRIMARY_GEOMETRY,
            "terrain": terrain,
            "speed": speed,
            "local_keys": local_keys,
        },
    )


def save_actions(path: Path, solved: dict) -> str | None:
    raw = solved.get("solver_action_trace_json")
    if not raw:
        return None
    path.write_text(json.dumps({"solver_action_trace_json": raw}, default=str), encoding="utf-8")
    return str(path)


def load_saved_actions(rec: dict) -> list[dict] | None:
    raw = rec.get("solver_action_trace_json")
    if raw:
        acts = parse_action_blob(raw)
        return acts or None
    ap = rec.get("action_path")
    if ap and Path(ap).is_file():
        blob = json.loads(Path(ap).read_text(encoding="utf-8"))
        acts = parse_action_blob(blob.get("solver_action_trace_json"))
        return acts or None
    return None


def recover_actions(
    rec: dict,
    pack: dict,
    members_by_local: dict[str, list[str]],
    ckpt: Path,
    ident,
) -> list[dict] | None:
    existing = load_saved_actions(rec)
    if existing:
        return existing
    if rec.get("disposition") != "F":
        return None
    local_keys = rec.get("local_keys") or ""
    members = members_by_local.get(local_keys)
    if not members:
        return None
    installed = installed_ids_for_declared(subset_from_id(members[0]))
    solved = solve_installed(pack, installed, refrigeration_on=True)
    if solved.get("disposition") != "F":
        return None
    ap = actions_path(ckpt, rec["local_id"])
    rec["action_path"] = save_actions(ap, solved)
    rec["min_soc"] = solved.get("min_soc") if rec.get("min_soc") in (None, "") else rec.get("min_soc")
    rec["charge_ok"] = solved.get("charge_ok")
    rec["hos_ok"] = solved.get("hos_ok")
    rec["solver_action_trace_json"] = solved.get("solver_action_trace_json")
    save_ckpt(ckpt / f"{cell_stem(rec['local_id'])}.json", rec, ident)
    return load_saved_actions(rec)


def nested_witness(
    pack: dict,
    installed: set[str],
    local_keys: str,
    prior: list[dict],
    members_by_local: dict[str, list[str]],
    ckpt: Path,
) -> dict | None:
    local = keyset(local_keys)
    candidates = [
        r
        for r in prior
        if r.get("disposition") == "F" and keyset(r.get("local_keys") or "") < local and keyset(r.get("local_keys") or "")
    ]
    candidates.sort(key=lambda r: len(keyset(r.get("local_keys") or "")), reverse=True)
    for rec in candidates:
        ident = ident_for(rec["local_id"], rec["terrain"], rec["speed_label"], rec.get("local_keys") or "")
        actions = recover_actions(rec, pack, members_by_local, ckpt, ident)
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
                "evidence_level": "nested_witness_feasibility",
                "min_soc": fx.get("min_soc"),
                "nested_from": rec["local_id"],
                "solver_action_trace_json": json.dumps(actions),
                "charge_ok": fx.get("charge_ok"),
                "hos_ok": fx.get("hos_ok"),
                "discrete_ok": fx.get("discrete_ok"),
                "continuous_ok": fx.get("continuous_ok"),
            }
    return None


def main() -> int:
    port = RUN / "phase3" / "portfolio"
    summary_path = port / "portfolio_summary.json"
    if not summary_path.is_file():
        print("portfolio summary missing under the versioned run; recompute portfolio first", flush=True)
        return 1
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    triples = list(summary["original_I3_ties"])
    if ORIGINAL not in triples:
        triples = [ORIGINAL] + triples
    panel = read_csv(primary_panel_csv())
    cases = sorted({(r["vehicle_key"], r["od_id"], float(r["soc_frac"])) for r in panel})
    terrain = read_csv(family_table("terrain", "terrain_speed_panel.csv"))
    terrain_idx = {
        (r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r.get("terrain"), r.get("speed"), r.get("infra_tag")): r
        for r in terrain
    }
    pmap = read_csv(port / "portfolio_map.csv")
    map_index = {
        (r["vehicle_key"], r["od_id"], float(r["soc_frac"]), r["portfolio_id"]): r["local_keys"] for r in pmap
    }
    ladder_local = {}
    scores = read_csv(port / "portfolio_scores.csv")
    flag_id = {}
    for r in scores:
        for tag, field in (("I0", "is_original_I0"), ("I1", "is_original_I1"), ("I2", "is_original_I2"), ("I3", "is_original_I3")):
            if str(r.get(field)).lower() in {"true", "1"}:
                flag_id[tag] = r["portfolio_id"]
    for vehicle, od, soc in cases:
        for tag, pid in flag_id.items():
            ladder_local[(vehicle, od, soc, tag)] = map_index.get((vehicle, od, soc, pid))

    out = RUN / "phase3" / "portfolio_terrain"
    ckpt = out / "checkpoints"
    ckpt.mkdir(parents=True, exist_ok=True)
    rows = []
    local_rows = []
    n_prep = n_solve = n_reuse = n_replay = n_nested = 0
    t0 = time.perf_counter()
    for terrain_name, speed_patch, speed_label in SLICES:
        for vehicle, od, soc in cases:
            needed: dict[str, list[str]] = defaultdict(list)
            for pid in triples:
                needed[map_index[(vehicle, od, soc, pid)]].append(pid)
            members_by_local = {local_keys: members for local_keys, members in needed.items()}
            pack = None
            local_disp = {}
            prior: list[dict] = []
            for local_keys, members in sorted(
                needed.items(),
                key=lambda kv: (len([k for k in kv[0].split(",") if k]), kv[0]),
            ):
                cell = f"{terrain_name}|{speed_label}|{vehicle}|{od}|{soc}|{local_keys or 'none'}"
                path = ckpt / f"{cell_stem(cell)}.json"
                ident = ident_for(cell, terrain_name, speed_label, local_keys)
                cached = load_ckpt(path, ident)
                installed = installed_ids_for_declared(subset_from_id(members[0]))

                def ensure_pack():
                    nonlocal pack, n_prep
                    if pack is None:
                        pack = prepare_protocol(
                            vehicle_key=vehicle,
                            od_id=od,
                            soc=soc,
                            terrain_profile_version=terrain_name,
                            speed_patch=speed_patch,
                            geometry_version=PRIMARY_GEOMETRY,
                        )
                        n_prep += 1
                    return pack

                if cached and cached.get("disposition") in {"F", "I"}:
                    local_disp[local_keys] = cached
                    local_rows.append(cached)
                    prior.append(cached)
                    continue

                reuse = None
                for tag in ("I0", "I1", "I2", "I3"):
                    if ladder_local.get((vehicle, od, soc, tag)) == local_keys:
                        hit = terrain_idx.get((vehicle, od, soc, terrain_name, speed_label, tag))
                        if hit and hit["disposition"] in {"F", "I"}:
                            if hit["disposition"] == "F" and not (
                                str(hit.get("charge_ok")).lower() == "true" and str(hit.get("hos_ok")).lower() == "true"
                            ):
                                break
                            reuse = hit
                            break
                if reuse is not None:
                    rec = {
                        "local_id": cell,
                        "vehicle_key": vehicle,
                        "od_id": od,
                        "soc_frac": soc,
                        "terrain": terrain_name,
                        "speed_label": speed_label,
                        "local_keys": local_keys,
                        "disposition": reuse["disposition"],
                        "reason": f"reused_terrain_{reuse['infra_tag']}_panel",
                        "evidence_level": "proven_equivalent_reuse",
                        "min_soc": reuse.get("min_soc"),
                        "representative": members[0],
                        "geometry": PRIMARY_GEOMETRY,
                        "charge_ok": reuse.get("charge_ok"),
                        "hos_ok": reuse.get("hos_ok"),
                    }
                    n_reuse += 1
                    save_ckpt(path, rec, ident)
                    local_disp[local_keys] = rec
                    local_rows.append(rec)
                    prior.append(rec)
                    continue

                nested = nested_witness(ensure_pack(), installed, local_keys, prior, members_by_local, ckpt)
                if nested is not None:
                    n_nested += 1
                    n_replay += 1
                    rec = {
                        "local_id": cell,
                        "vehicle_key": vehicle,
                        "od_id": od,
                        "soc_frac": soc,
                        "terrain": terrain_name,
                        "speed_label": speed_label,
                        "local_keys": local_keys,
                        "representative": members[0],
                        "geometry": PRIMARY_GEOMETRY,
                        **nested,
                    }
                    save_ckpt(path, rec, ident)
                    local_disp[local_keys] = rec
                    local_rows.append(rec)
                    prior.append(rec)
                    print(rec["disposition"], cell, rec["reason"], flush=True)
                    continue

                if cached and cached.get("disposition") == "U":
                    rec = cached
                    local_disp[local_keys] = rec
                    local_rows.append(rec)
                    prior.append(rec)
                    print("U", cell, rec.get("reason"), "kept", flush=True)
                    continue

                solved = solve_installed(ensure_pack(), installed, refrigeration_on=True)
                n_solve += 1
                rec = {
                    "local_id": cell,
                    "vehicle_key": vehicle,
                    "od_id": od,
                    "soc_frac": soc,
                    "terrain": terrain_name,
                    "speed_label": speed_label,
                    "local_keys": local_keys,
                    "disposition": solved["disposition"],
                    "reason": solved["reason"],
                    "evidence_level": solved["evidence_level"],
                    "min_soc": solved.get("min_soc"),
                    "n_expansions": solved.get("n_expansions"),
                    "termination_reason": solved.get("termination_reason"),
                    "representative": members[0],
                    "action_path": save_actions(actions_path(ckpt, cell), solved),
                    "geometry": PRIMARY_GEOMETRY,
                    "charge_ok": solved.get("charge_ok"),
                    "hos_ok": solved.get("hos_ok"),
                    "discrete_ok": solved.get("discrete_ok"),
                    "continuous_ok": solved.get("continuous_ok"),
                    "solver_action_trace_json": solved.get("solver_action_trace_json"),
                }
                save_ckpt(path, rec, ident)
                local_disp[local_keys] = rec
                local_rows.append(rec)
                prior.append(rec)
                print(rec["disposition"], cell, rec["reason"], flush=True)
            for pid in triples:
                loc = local_disp[map_index[(vehicle, od, soc, pid)]]
                rows.append(
                    {
                        "portfolio_id": pid,
                        "vehicle_key": vehicle,
                        "od_id": od,
                        "soc_frac": soc,
                        "terrain": terrain_name,
                        "speed_label": speed_label,
                        "local_keys": loc["local_keys"],
                        "disposition": loc["disposition"],
                        "reason": loc["reason"],
                        "evidence_level": loc["evidence_level"],
                        "min_soc": loc.get("min_soc"),
                        "geometry": loc.get("geometry") or PRIMARY_GEOMETRY,
                    }
                )

    write_csv(out / "leading_triples_terrain_local.csv", local_rows)
    write_csv(out / "leading_triples_terrain.csv", rows)
    scores_out = []
    for terrain_name, _sp, speed_label in SLICES:
        for pid in triples:
            group = [r for r in rows if r["portfolio_id"] == pid and r["terrain"] == terrain_name and r["speed_label"] == speed_label]
            scores_out.append(
                {
                    "portfolio_id": pid,
                    "terrain": terrain_name,
                    "speed_label": speed_label,
                    "served_of_34": sum(1 for r in group if r["disposition"] == "F"),
                    "unresolved_of_34": sum(1 for r in group if r["disposition"] == "U"),
                    "N": len(group),
                    "is_original_I3": pid == ORIGINAL or set(subset_from_id(pid)) == set(subset_from_id(ORIGINAL)),
                }
            )
    write_csv(out / "leading_triples_terrain_scores.csv", scores_out)
    n_u = sum(1 for r in local_rows if r.get("disposition") == "U")
    summary_out = {
        "n_triples": len(triples),
        "n_rows": len(rows),
        "n_local": len(local_rows),
        "n_prepare": n_prep,
        "n_solve": n_solve,
        "n_replay": n_replay,
        "n_nested": n_nested,
        "n_reuse": n_reuse,
        "n_local_U": n_u,
        "wall_s": time.perf_counter() - t0,
        "slices": [f"{a}|{c}" for a, _b, c in SLICES],
        "scores": scores_out,
        "geometry": PRIMARY_GEOMETRY,
        "note": "Local keys reuse the primary portfolio map. Terrain/speed change physics, not station accessibility. A verified subset witness is replayed on a larger local set before a new search. Unchanged timeouts are kept if nesting fails.",
    }
    (out / "leading_triples_terrain_summary.json").write_text(json.dumps(summary_out, indent=2), encoding="utf-8")
    print(json.dumps({k: summary_out[k] for k in summary_out if k != "scores"}, indent=2))
    return 2 if n_u else 0


if __name__ == "__main__":
    raise SystemExit(main())
