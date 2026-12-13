#!/usr/bin/env python3
"""PV residual: repair G1 provenance export and re-solve affected negatives.

Fixes:
  - Export resolved_physical_identity_sha256 / resolved_run_identity_sha256
  - Persist n_expansions + termination_reason from SolveResult stats
  - Evaluated-run identity includes installed IDs + attempt budgets
  - Fail-closed witness certification (never hos_ok default True)

Does not change production MRLS/dominance/physical models.
Reruns are required because expansion/termination evidence was not preserved.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts/final_evidence"))

from protocol_prepare import prepare_mission, evaluate_prepared  # noqa: E402
from resolved_input_provenance import (  # noqa: E402
    build_attempt_identity,
    build_full_run_identity,
    build_infrastructure_identity,
    digest_obj,
    graph_member_provenance,
)
from witness_certify_declared_infra import (  # noqa: E402
    certify_witness,
    installed_ids_for_infra,
)

FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
RES = PV / "residual_2026_12_13"
G1 = RES / "g1_identity_negative"
INV = PV / "g1_identity_negative" / "NEGATIVE_KEY_INVENTORY.csv"
OUT_CERT = G1 / "NEGATIVE_CERTIFICATION.csv"
OUT_SUM = G1 / "NEGATIVE_CERTIFICATION_SUMMARY.json"
OUT_BUDGET = RES / "RUN_BUDGET_ACCOUNTING.csv"
TRACE_DIR = G1 / "traces"
HIST_CERT = PV / "g1_identity_negative" / "NEGATIVE_CERTIFICATION.csv"


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def _append_budget(row: dict[str, Any]) -> None:
    OUT_BUDGET.parent.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(OUT_BUDGET) if OUT_BUDGET.is_file() else pd.DataFrame()
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    df.to_csv(OUT_BUDGET, index=False, lineterminator="\n")


def _disposition(status: str, *, replay_ok: bool | None, limit: bool) -> str:
    st = str(status).upper()
    if st in {"OPTIMAL", "FEASIBLE"} and replay_ok is True:
        return "verified_feasible_witness"
    if st in {"OPTIMAL", "FEASIBLE"} and replay_ok is not True:
        return "replay_failure"
    if st in {"INFEASIBLE"} and not limit:
        return "current_restricted_infeasible"
    if "LIMIT" in st or limit:
        return "UNRESOLVED_LIMIT"
    return "input_failure"


def _evaluated_run_identity(
    *,
    pack: dict[str, Any],
    installed: set[str],
    max_seconds: float,
    max_expansions: int,
) -> dict[str, Any]:
    """Run identity for the actual evaluated treatment (installed + budgets)."""
    meta = pack.get("meta") or {}
    content = meta.get("preparation_content_identity_json")
    physical = {}
    if content:
        try:
            blob = json.loads(content) if isinstance(content, str) else content
            physical = {
                "identity_schema_version": blob.get("identity_schema_version"),
                "identity_sha256": blob.get("resolved_physical_identity_sha256")
                or meta.get("resolved_physical_identity_sha256"),
            }
        except Exception:  # noqa: BLE001
            physical = {
                "identity_sha256": meta.get("resolved_physical_identity_sha256"),
            }
    else:
        physical = {"identity_sha256": meta.get("resolved_physical_identity_sha256")}

    # Declared installed treatment (canonical IDs), not the full OD station catalog.
    infra = build_infrastructure_identity(
        declared_station_ids=sorted(installed),
        effective_station_powers_kw={},  # powers resolved in prepare; IDs are the treatment delta
        hos_rest_nodes=[],
        installation_label=",".join(sorted(installed)) if installed else "I0_none",
    )
    attempt = build_attempt_identity(
        solver_name="mrls",
        time_limit_s=float(max_seconds),
        expansion_budget=int(max_expansions),
        seed=None,
        dominance_mode="conservative_energy_equality",
    )
    return build_full_run_identity(physical=physical, infrastructure=infra, attempt=attempt)


def run_one(
    *,
    vehicle_key: str,
    od_id: str,
    soc: float,
    payload: float,
    infra_tag: str,
    max_seconds: float,
    max_expansions: int,
    escalate: bool,
) -> dict[str, Any]:
    installed = installed_ids_for_infra(infra_tag)
    t0 = time.perf_counter()
    row: dict[str, Any] = {
        "vehicle_key": vehicle_key,
        "od_id": od_id,
        "soc_frac": float(soc),
        "payload_kg": float(payload),
        "infra_tag": infra_tag,
        "installed_ids": ",".join(sorted(installed)),
        "protocol_label": "pv_residual_g1_frozen_current_protocol_v2",
        "identity_note": (
            "new_frozen_protocol_result; evaluated_run_identity includes installed "
            "treatment + attempt budgets; not same-input historical recertification"
        ),
        "git_sha": _git_sha(),
        "max_seconds": float(max_seconds),
        "max_expansions": int(max_expansions),
        "escalation": bool(escalate),
    }
    try:
        pack = prepare_mission(
            vehicle_key=vehicle_key,
            od_id=od_id,
            payload=float(payload),
            soc=float(soc),
            q=2,
            time_step_min=2,
            apply_taper=True,
            speed_patch=True,
            refrigeration_on=True,
            weather_id="cool",
            soc_min=0.1,
            respiration_w=0.0,
            terrain_profile_version="stored",
            init_energy_policy="legacy_round",
        )
        meta = pack.get("meta") or {}
        row["preparation_fingerprint"] = meta.get("preparation_fingerprint_sha256")
        row["resolved_physical_identity_sha256"] = meta.get(
            "resolved_physical_identity_sha256"
        )
        row["prepare_run_identity_sha256"] = meta.get("resolved_run_identity_sha256")
        row["terrain_hash"] = meta.get("terrain_hash")
        wfix = meta.get("weather_fixture_sha256") or {}
        row["weather_fixture_digest"] = digest_obj(wfix) if wfix else None
        eval_id = _evaluated_run_identity(
            pack=pack,
            installed=set(installed),
            max_seconds=float(max_seconds),
            max_expansions=int(max_expansions),
        )
        row["resolved_run_identity_sha256"] = eval_id.get("run_identity_sha256")
        row["evaluated_run_identity_json"] = json.dumps(eval_id, sort_keys=True, default=str)
        try:
            gp = graph_member_provenance(require_present=True)
            row["graph_members_digest"] = digest_obj(gp.get("members") or gp)
        except Exception as exc:  # noqa: BLE001
            row["graph_members_digest"] = None
            row["graph_provenance_error"] = str(exc)

        if not row.get("resolved_physical_identity_sha256"):
            raise RuntimeError("missing resolved_physical_identity_sha256 after prepare")

        ev = evaluate_prepared(
            pack,
            installed=set(installed),
            max_seconds=float(max_seconds),
            max_expansions=int(max_expansions),
            include_energy_only=False,
        )
        row["wall_s"] = round(time.perf_counter() - t0, 3)
        row["status"] = str(ev.get("status") or ev.get("solver_status") or "UNKNOWN")
        row["objective"] = ev.get("objective", ev.get("cost"))
        row["min_soc"] = ev.get("min_soc")
        row["hos_ok"] = ev.get("hos_ok")  # may be None for non-OPTIMAL
        row["n_expansions"] = ev.get("n_expansions")
        row["n_labels_generated"] = ev.get("n_labels_generated")
        row["n_labels_dominated"] = ev.get("n_labels_dominated")
        row["termination_reason"] = ev.get("termination_reason")
        row["certification_status"] = ev.get("certification_status")
        # Prefer evaluate meta identity if present (should match prepare).
        if ev.get("resolved_physical_identity_sha256"):
            row["resolved_physical_identity_sha256"] = ev.get(
                "resolved_physical_identity_sha256"
            )

        limit = "LIMIT" in str(row["status"]).upper() or bool(
            ev.get("hit_limit") or ev.get("time_limit") or ev.get("expansion_limit")
        )
        row["hit_limit"] = bool(limit)

        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        stem = f"{vehicle_key}_{od_id}_{soc}_{infra_tag}".replace(".", "p")
        trace_path = TRACE_DIR / f"{stem}.json"
        actions = []
        if ev.get("action_trace_json"):
            raw = ev["action_trace_json"]
            actions = json.loads(raw) if isinstance(raw, str) else raw
        elif ev.get("solver_action_trace_json"):
            raw = ev["solver_action_trace_json"]
            actions = json.loads(raw) if isinstance(raw, str) else raw
        payload = {
            "row": {k: v for k, v in row.items() if k != "evaluated_run_identity_json"},
            "eval_keys": sorted(ev.keys()),
            "n_actions": len(actions) if actions else 0,
        }
        trace_path.write_text(
            json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
        )
        row["trace_path"] = str(trace_path.relative_to(ROOT).as_posix())

        # Fail-closed witness certification: never default hos_ok True.
        replay_ok = None
        if str(row["status"]).upper() in {"OPTIMAL", "FEASIBLE"}:
            if not actions:
                replay_ok = False
                row["replay_cert"] = {
                    "verified_feasible_witness": False,
                    "reason": "missing_actions_fail_closed",
                }
            else:
                cert = certify_witness(
                    pack=pack,
                    infra_tag=str(infra_tag),
                    actions=actions,
                    case_id=f"pv_res_g1_{vehicle_key}_{od_id}_{soc}_{infra_tag}",
                )
                # Require explicit verified_feasible_witness True — no ok fallback alone.
                replay_ok = cert.get("verified_feasible_witness") is True
                row["replay_cert"] = {
                    k: cert.get(k)
                    for k in (
                        "station_authorization_ok",
                        "continuous_replay_ok",
                        "discrete_replay_ok_current",
                        "hos_audit_ok_current",
                        "verified_feasible_witness",
                    )
                }
                row["charged_at_nodes"] = cert.get("charged_at_nodes")
                row["permitted_stations"] = cert.get("effective_permitted_stations")
        row["replay_ok"] = replay_ok
        row["disposition"] = _disposition(row["status"], replay_ok=replay_ok, limit=limit)
        # Completeness gate for authoritative residual records
        missing = []
        for req in (
            "resolved_physical_identity_sha256",
            "resolved_run_identity_sha256",
            "termination_reason",
            "n_expansions",
        ):
            if row.get(req) is None or (isinstance(row.get(req), float) and pd.isna(row.get(req))):
                missing.append(req)
        row["provenance_complete"] = len(missing) == 0
        row["provenance_missing"] = "|".join(missing)
        row["ok"] = True
    except Exception as exc:  # noqa: BLE001
        row["wall_s"] = round(time.perf_counter() - t0, 3)
        row["ok"] = False
        row["status"] = "INPUT_OR_SOFTWARE_FAILURE"
        row["error"] = str(exc)
        row["traceback"] = traceback.format_exc()[-2000:]
        row["disposition"] = "input_failure"
        row["hit_limit"] = False
        row["provenance_complete"] = False
        row["provenance_missing"] = "exception"
        row["replay_ok"] = False
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-solves", type=int, default=39)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    G1.mkdir(parents=True, exist_ok=True)
    if not INV.is_file():
        print("REFUSE: missing NEGATIVE_KEY_INVENTORY.csv", file=sys.stderr)
        return 2

    inv = pd.read_csv(INV).sort_values(
        ["priority", "vehicle_key", "od_id", "soc_frac", "infra_tag"]
    )
    done: set[str] = set()
    results: list[dict[str, Any]] = []
    if args.resume and OUT_CERT.is_file():
        prior = pd.read_csv(OUT_CERT)
        done = set(prior["physical_key"].astype(str))
        results = prior.to_dict(orient="records")

    # Document that historical export lacked digests/expansions (not recovered from bytes).
    hist_note = {
        "historical_cert_path": str(HIST_CERT.relative_to(ROOT).as_posix()),
        "historical_missing_fields": [
            "resolved_physical_identity_sha256",
            "resolved_run_identity_sha256",
            "termination_reason",
            "n_expansions",
        ],
        "recovery_policy": (
            "Digests/expansions were not persisted in historical traces/CSV. "
            "Rerun under identical frozen protocol; do not invent hashes from partial rows."
        ),
    }
    (G1 / "HISTORICAL_EXPORT_GAP.json").write_text(
        json.dumps(hist_note, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    n_new = 0
    for r in inv.itertuples(index=False):
        if n_new >= int(args.max_solves):
            break
        pk = str(r.physical_key)
        if pk in done:
            continue
        if args.dry_run:
            print(f"DRY {pk}")
            n_new += 1
            continue
        print(f"[RES-G1] {pk}", flush=True)
        row = run_one(
            vehicle_key=str(r.vehicle_key),
            od_id=str(r.od_id),
            soc=float(r.soc_frac),
            payload=float(r.payload_kg),
            infra_tag=str(r.infra_tag),
            max_seconds=300.0,
            max_expansions=1_000_000,
            escalate=False,
        )
        row["physical_key"] = pk
        row["inventory_priority"] = int(r.priority)
        row["inventory_sources"] = str(r.sources)
        if row.get("disposition") == "UNRESOLVED_LIMIT":
            print(f"[RES-G1] escalate {pk}", flush=True)
            esc = run_one(
                vehicle_key=str(r.vehicle_key),
                od_id=str(r.od_id),
                soc=float(r.soc_frac),
                payload=float(r.payload_kg),
                infra_tag=str(r.infra_tag),
                max_seconds=600.0,
                max_expansions=5_000_000,
                escalate=True,
            )
            esc["physical_key"] = pk
            esc["inventory_priority"] = int(r.priority)
            esc["inventory_sources"] = str(r.sources)
            _append_budget(
                {
                    "package": "residual_g1_negative_repair",
                    "physical_key": pk,
                    "invocation_kind": "escalation",
                    "max_seconds": 600.0,
                    "max_expansions": 5_000_000,
                    "wall_s": esc.get("wall_s"),
                    "status": esc.get("status"),
                    "git_sha": _git_sha(),
                    "ts_utc": datetime.now(timezone.utc).isoformat(),
                }
            )
            row = esc
            n_new += 1
        results.append(row)
        _append_budget(
            {
                "package": "residual_g1_negative_repair",
                "physical_key": pk,
                "invocation_kind": "standard",
                "max_seconds": row.get("max_seconds"),
                "max_expansions": row.get("max_expansions"),
                "wall_s": row.get("wall_s"),
                "status": row.get("status"),
                "git_sha": _git_sha(),
                "ts_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        n_new += 1
        done.add(pk)
        pd.DataFrame(results).to_csv(OUT_CERT, index=False, lineterminator="\n")

    df = pd.DataFrame(results)
    if len(df):
        df.to_csv(OUT_CERT, index=False, lineterminator="\n")
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "n_certified_rows": int(len(df)),
        "n_new_solves_this_run": int(n_new),
        "n_provenance_complete": int(df["provenance_complete"].sum())
        if len(df) and "provenance_complete" in df.columns
        else 0,
        "disposition_counts": df["disposition"].value_counts().to_dict()
        if len(df) and "disposition" in df.columns
        else {},
        "fail_closed_witness": True,
        "cap": int(args.max_solves),
    }
    OUT_SUM.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))
    return 0 if summary.get("n_provenance_complete", 0) == summary.get("n_certified_rows", -1) else 1


if __name__ == "__main__":
    raise SystemExit(main())
