#!/usr/bin/env python3
"""Replay accepted witnesses through the corrected physical charge auditor.

Does not restart the experimental campaign. Family-specific witnesses are
recovered first. A primary (2 kWh, 2 min) trace is never substituted for a
different grid, reserve, cooling or local-portfolio witness. Missing F
witnesses are re-solved once. Charge-audit U rows are rechecked from saved
actions when those actions still exist.
"""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath

_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import argparse
import json
from collections import defaultdict
from pathlib import Path

from astra_review.bootstrap import ensure_paths

ensure_paths()

from astra_review.declared_infra import installed_ids_for_declared, installed_ids_for_infra
from astra_review.eval_ops import prepare_protocol, read_csv, replay_actions, solve_installed, write_csv
from astra_review.paths import FE, PRIMARY_GEOMETRY, ROOT, RUN, panel_index_csv
from astra_review.session import load_solver_actions, parse_action_blob


TIMEOUT_REASONS = {
    "max_seconds",
    "kept_unresolved_transition_timeout",
    "timeout",
}


def _actions_from_blob(raw) -> list[dict] | None:
    if not raw:
        return None
    try:
        acts = parse_action_blob(raw)
    except Exception:  # noqa: BLE001
        return None
    return acts or None


def _load_actions_file(path: Path) -> list[dict] | None:
    if not path.is_file():
        return None
    try:
        return load_solver_actions(path)
    except Exception:  # noqa: BLE001
        try:
            blob = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return None
        if isinstance(blob, list):
            return blob or None
        return _actions_from_blob(
            blob.get("solver_action_trace_json") or blob.get("solver_actions") or blob.get("actions")
        )


def recover_primary_actions(index: dict[str, dict], key: str) -> list[dict] | None:
    rec = index.get(key) or {}
    evid = rec.get("evidence_path")
    if evid and (ROOT / evid).is_file():
        return _load_actions_file(ROOT / evid)
    return None


def recover_historical_balanced(row: dict) -> list[dict] | None:
    soc = "s50" if float(row["soc_frac"]) < 0.65 else "s80"
    folder = FE / "experiments" / "referee_2026_11_29" / "traces"
    hits = sorted(folder.glob(f"p3_{row['vehicle_key']}_{row['od_id']}_{soc}_{row['infra_tag']}_*.json"))
    for path in hits:
        acts = _load_actions_file(path)
        if acts:
            return acts
    return None


def installed_for(row: dict) -> set[str]:
    if row.get("infra_tag") in {"I0", "I1", "I2", "I3"} and not row.get("local_keys"):
        return installed_ids_for_infra(row["infra_tag"])
    raw = row.get("installed") or row.get("local_keys") or ""
    if isinstance(raw, str) and raw.startswith("["):
        raw = json.loads(raw)
    if isinstance(raw, str):
        parts = [p for p in raw.replace("+", ",").split(",") if p and p != "none"]
        ids = [p if p.startswith("y_") else f"y_{p}" for p in parts]
        return installed_ids_for_declared(ids) if ids else set()
    return installed_ids_for_declared(list(raw))


def portfolio_stem(row: dict) -> str:
    local = row.get("local_keys") or "none"
    return f"{row['vehicle_key']}_{row['od_id']}_{float(row['soc_frac'])}_{local}".replace("|", "_").replace(",", "-")


def recover_portfolio_actions(row: dict, by_id: dict[str, dict], index_rows: list[dict], ckpt: Path) -> list[dict] | None:
    ap = row.get("action_path")
    if ap:
        acts = _load_actions_file(Path(ap) if Path(ap).is_file() else ROOT / ap)
        if acts:
            return acts
    acts = _load_actions_file(ckpt / f"{portfolio_stem(row)}.actions.json")
    if acts:
        return acts
    tag = row.get("reuse_tag") or ""
    if tag.startswith("I"):
        match = next(
            (
                r
                for r in index_rows
                if r["vehicle_key"] == row["vehicle_key"]
                and r["od_id"] == row["od_id"]
                and float(r["soc_frac"]) == float(row["soc_frac"])
                and r["infra_tag"] == tag
            ),
            None,
        )
        if match:
            return recover_primary_actions({match["physical_key"]: match}, match["physical_key"])
    reason = str(row.get("reason") or "")
    nested = row.get("nested_from") or (reason.split(":", 1)[1] if reason.startswith("nested_witness_from:") else "")
    if nested and nested in by_id and nested != row.get("local_id"):
        return recover_portfolio_actions(by_id[nested], by_id, index_rows, ckpt)
    return None


def recover_numerical_actions(row: dict, index: dict[str, dict]) -> tuple[list[dict] | None, str]:
    reason = str(row.get("reason") or "")
    key = row["physical_key"]
    if reason == "primary_witness_replays_on_1kwh_1min":
        return recover_primary_actions(index, key), "primary_witness_on_1_1"
    if reason == "i3_witness_legal_under_i2":
        path = RUN / "phase3" / "numerical" / "u5_i3_actions.json"
        return _load_actions_file(path), "u5_i3_witness"
    dedicated = {
        "volvo_475|rabat_tangier|0.8|I0": RUN / "phase3" / "numerical" / "volvo_rabat_tangier_I0_11_actions.json",
        "volvo_475|rabat_tangier|0.8|I1": RUN / "phase3" / "numerical" / "volvo_rabat_tangier_I1_11_actions.json",
    }
    if key in dedicated:
        acts = _load_actions_file(dedicated[key])
        if acts:
            return acts, "saved_1_1_witness"
    ckpt = RUN / "phase3" / "numerical_panel" / "checkpoints" / f"{key.replace('|', '_')}.json"
    acts = _load_actions_file(ckpt)
    if acts:
        return acts, "numerical_checkpoint"
    recovered = RUN / "charge_revalidate" / "actions" / f"numerical_{key.replace('|', '_')}.json"
    acts = _load_actions_file(recovered)
    if acts:
        return acts, "recovered_actions"
    return None, "missing"


def as_bool(value) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--families", default="balanced_extra,numerical,cooling_off,portfolio,thermal,terrain")
    parser.add_argument("--seed", default=str(RUN / "charge_revalidate" / "seed_completed.csv"))
    args = parser.parse_args()
    wanted = {p.strip() for p in args.families.split(",") if p.strip()}

    out = RUN / "charge_revalidate"
    actions_dir = out / "actions"
    out.mkdir(parents=True, exist_ok=True)
    actions_dir.mkdir(parents=True, exist_ok=True)
    index_rows = read_csv(panel_index_csv())
    index = {r["physical_key"]: r for r in index_rows}
    packs: dict[tuple, dict] = {}
    reports: list[dict] = []
    n_prep = n_replay = n_solve = 0

    seed_path = Path(args.seed)
    if seed_path.is_file():
        reports.extend(read_csv(seed_path))

    def pack_for(vehicle, od, soc, **kwargs):
        nonlocal n_prep
        key = (vehicle, od, float(soc), tuple(sorted((k, str(v)) for k, v in kwargs.items())))
        if key not in packs:
            packs[key] = prepare_protocol(
                vehicle_key=vehicle,
                od_id=od,
                soc=float(soc),
                geometry_version=PRIMARY_GEOMETRY,
                **kwargs,
            )
            n_prep += 1
        return packs[key]

    def record(rec: dict) -> None:
        reports.append(rec)
        write_csv(out / "charge_revalidate.partial.csv", reports)
        print(
            f"{rec['family']} {rec['key']} {rec['old_disposition']}->{rec['new_disposition']} "
            f"charge={rec.get('charge_ok')} {rec.get('reason')} source={rec.get('source')}",
            flush=True,
        )

    def certify(fx: dict, *, reserve15: bool = False) -> tuple[bool, str | None]:
        ok = bool(fx.get("replay_ok") and fx.get("charge_ok") is True and fx.get("hos_ok") is True)
        if reserve15 and ok:
            ok = fx.get("min_soc") is not None and float(fx["min_soc"]) + 1e-12 >= 0.15
        reason = None if ok else (fx.get("first_violation") or fx.get("reason") or "charge_revalidate_failed")
        return ok, reason

    def save_solved_actions(family: str, key: str, solved: dict) -> None:
        raw = solved.get("solver_action_trace_json")
        if not raw:
            return
        path = actions_dir / f"{family}_{key.replace('|', '_')}.json"
        path.write_text(json.dumps({"solver_action_trace_json": raw}, default=str), encoding="utf-8")

    def revalidate_row(
        *,
        family: str,
        row: dict,
        key: str,
        pack,
        actions: list[dict] | None,
        source: str,
        refrigeration_on: bool,
        reserve15: bool = False,
        allow_solve: bool = True,
    ) -> None:
        nonlocal n_replay, n_solve
        disp = row.get("disposition")
        fx = None
        if actions:
            fx = replay_actions(
                pack,
                installed_for(row),
                actions,
                refrigeration_on=refrigeration_on,
                name=f"reval|{family}|{key}",
            )
            n_replay += 1
        elif disp == "F" and allow_solve:
            solved = solve_installed(pack, installed_for(row), refrigeration_on=refrigeration_on)
            n_solve += 1
            save_solved_actions(family, key, solved)
            source = "fresh_solve_missing_witness"
            fx = {
                "replay_ok": solved.get("disposition") == "F",
                "charge_ok": solved.get("charge_ok"),
                "hos_ok": solved.get("hos_ok"),
                "min_soc": solved.get("min_soc"),
                "first_violation": solved.get("reason"),
                "reason": solved.get("reason"),
            }
        elif disp == "U" and allow_solve and "charge" in str(row.get("reason") or ""):
            solved = solve_installed(pack, installed_for(row), refrigeration_on=refrigeration_on)
            n_solve += 1
            save_solved_actions(family, key, solved)
            source = "fresh_solve_missing_charge_u_witness"
            fx = {
                "replay_ok": solved.get("disposition") == "F",
                "charge_ok": solved.get("charge_ok"),
                "hos_ok": solved.get("hos_ok"),
                "min_soc": solved.get("min_soc"),
                "first_violation": solved.get("reason"),
                "reason": solved.get("reason"),
            }
        else:
            record(
                {
                    "family": family,
                    "key": key,
                    "old_disposition": disp,
                    "new_disposition": "U",
                    "charge_ok": False,
                    "hos_ok": None,
                    "replay_ok": False,
                    "min_soc": None,
                    "reason": "missing_witness_for_charge_recheck",
                    "source": "missing",
                }
            )
            return
        ok, reason = certify(fx, reserve15=reserve15)
        record(
            {
                "family": family,
                "key": key,
                "old_disposition": disp,
                "new_disposition": "F" if ok else "U",
                "charge_ok": fx.get("charge_ok"),
                "hos_ok": fx.get("hos_ok"),
                "replay_ok": fx.get("replay_ok"),
                "min_soc": fx.get("min_soc"),
                "reason": reason,
                "source": source,
            }
        )

    if "balanced_extra" in wanted:
        balanced = read_csv(RUN / "phase3" / "departure_balanced" / "balanced_panel.csv")
        for row in balanced:
            if row.get("disposition") != "F" or str(row.get("in_primary")) == "True":
                continue
            pack = pack_for(row["vehicle_key"], row["od_id"], float(row["soc_frac"]))
            actions = recover_historical_balanced(row)
            source = "historical_balanced_trace" if actions else "missing"
            if actions:
                fx = replay_actions(
                    pack,
                    installed_for(row),
                    actions,
                    refrigeration_on=True,
                    name=f"reval|balanced_extra|{row['physical_key']}",
                )
                n_replay += 1
                ok, _reason = certify(fx)
                if not ok:
                    actions = None
            revalidate_row(
                family="balanced",
                row=row,
                key=row["physical_key"],
                pack=pack,
                actions=actions,
                source=source if actions else "missing",
                refrigeration_on=True,
            )

    if "numerical" in wanted:
        numerical = read_csv(RUN / "phase3" / "numerical_panel" / "numerical_panel.csv")
        for row in numerical:
            disp = row.get("disposition")
            charge_u = disp == "U" and "charge" in str(row.get("reason") or "")
            if disp != "F" and not charge_u:
                continue
            pack = pack_for(row["vehicle_key"], row["od_id"], float(row["soc_frac"]), q=1, time_step_min=1)
            actions, source = recover_numerical_actions(row, index)
            if actions is None and charge_u:
                # The original (1,1) solve trace was not stored. Retry the primary witness
                # on the finer grid before a new search.
                actions = recover_primary_actions(index, row["physical_key"])
                source = "primary_witness_retry_on_1_1" if actions else "missing"
                if actions:
                    fx = replay_actions(
                        pack,
                        installed_for(row),
                        actions,
                        refrigeration_on=True,
                        name=f"reval|numerical|{row['physical_key']}|primary",
                    )
                    n_replay += 1
                    ok, _ = certify(fx)
                    if not ok:
                        actions = None
            revalidate_row(
                family="numerical",
                row=row,
                key=row["physical_key"],
                pack=pack,
                actions=actions,
                source=source,
                refrigeration_on=True,
            )

    if "cooling_off" in wanted:
        cooling = read_csv(RUN / "phase3" / "thermal_panel" / "cooling_off_panel.csv")
        for row in cooling:
            if row.get("disposition") != "F":
                continue
            pack = pack_for(row["vehicle_key"], row["od_id"], float(row["soc_frac"]), refrigeration_on=False)
            actions = recover_primary_actions(index, row["physical_key"])
            revalidate_row(
                family="cooling_off",
                row=row,
                key=row["physical_key"],
                pack=pack,
                actions=actions,
                source="cooling_on_witness" if actions else "missing",
                refrigeration_on=False,
            )

    if "portfolio" in wanted:
        portfolio = read_csv(RUN / "phase3" / "portfolio" / "local_settings.csv")
        by_id = {r["local_id"]: r for r in portfolio}
        ckpt = RUN / "phase3" / "portfolio" / "checkpoints"
        for row in portfolio:
            disp = row.get("disposition")
            reason = str(row.get("reason") or "")
            charge_u = disp == "U" and "charge" in reason
            if disp != "F" and not charge_u:
                continue
            if reason in TIMEOUT_REASONS:
                continue
            pack = pack_for(row["vehicle_key"], row["od_id"], float(row["soc_frac"]))
            actions = recover_portfolio_actions(row, by_id, index_rows, ckpt)
            revalidate_row(
                family="portfolio",
                row=row,
                key=row["local_id"],
                pack=pack,
                actions=actions,
                source="saved_witness" if actions else "missing",
                refrigeration_on=True,
            )

    if "thermal" in wanted:
        thermal = read_csv(RUN / "phase3" / "thermal" / "thermal_cells.csv")
        ckpt = RUN / "phase3" / "thermal" / "checkpoints"
        for row in thermal:
            disp = row.get("disposition")
            charge_u = disp == "U" and "charge" in str(row.get("reason") or "")
            if disp != "F" and not charge_u:
                continue
            kwargs = {
                "refrigeration_on": as_bool(row.get("refrigeration_on")),
                "weather_id": row.get("weather_id") or "cool",
                "time_step_min": int(float(row.get("time_step_min") or 2)),
            }
            if row.get("respiration_w") not in {None, ""}:
                kwargs["respiration_w"] = float(row["respiration_w"])
            pack = pack_for(row["vehicle_key"], row["od_id"], float(row["soc_frac"]), **kwargs)
            trace = row.get("trace_path")
            actions = _load_actions_file(Path(trace)) if trace else None
            if actions is None:
                actions = _load_actions_file(ckpt / f"{row['cell_id'].replace('|', '_')}.actions.json")
            revalidate_row(
                family="thermal",
                row=row,
                key=row["cell_id"],
                pack=pack,
                actions=actions,
                source="saved_witness" if actions else "missing",
                refrigeration_on=as_bool(row.get("refrigeration_on")),
            )

    if "terrain" in wanted:
        terrain_rows = read_csv(RUN / "phase3" / "terrain" / "terrain_speed_panel.csv")
        ckpt = RUN / "phase3" / "terrain" / "checkpoints"
        by_setup = defaultdict(list)
        for row in terrain_rows:
            if row["disposition"] != "F":
                continue
            if row.get("reason") == "reused_primary_panel":
                continue
            by_setup[(row["vehicle_key"], row["od_id"], float(row["soc_frac"]), row["terrain"], row["speed"])].append(row)
        from astra_review.experiment_terrain import SLICES, cell_id, ckpt_path

        def speed_patch(terrain: str, speed: str) -> bool:
            for t, patch, label in SLICES:
                if t == terrain and label == speed:
                    return patch
            raise KeyError((terrain, speed))

        for setup, group in by_setup.items():
            vehicle, od, soc, terrain, speed = setup
            pack = pack_for(
                vehicle,
                od,
                soc,
                speed_patch=speed_patch(terrain, speed),
                terrain_profile_version=terrain,
            )
            for row in group:
                cid = cell_id(row["physical_key"], terrain, speed)
                actions = _load_actions_file(ckpt_path(ckpt, cid))
                if actions is None:
                    actions = _actions_from_blob(row.get("solver_action_trace_json"))
                revalidate_row(
                    family="terrain",
                    row=row,
                    key=cid,
                    pack=pack,
                    actions=actions,
                    source="saved_witness" if actions else "missing",
                    refrigeration_on=True,
                )

    write_csv(out / "charge_revalidate.csv", reports)
    changed = [r for r in reports if r.get("old_disposition") != r.get("new_disposition")]
    summary = {
        "n_rows": len(reports),
        "n_changed": len(changed),
        "n_prep": n_prep,
        "n_replay": n_replay,
        "n_solve": n_solve,
        "changed": changed,
        "geometry": PRIMARY_GEOMETRY,
        "families": sorted(wanted),
        "seed": str(seed_path) if seed_path.is_file() else None,
    }
    (out / "charge_revalidate_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("n_rows", "n_changed", "n_prep", "n_replay", "n_solve")}, indent=2))
    return 0 if not changed else 2


if __name__ == "__main__":
    raise SystemExit(main())
