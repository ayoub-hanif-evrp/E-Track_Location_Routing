#!/usr/bin/env python3
"""PV G1 — fresh negative-key evaluation under frozen current protocol.

Re-solves material negatives (unlock predecessors + I3 unserved first), then
remaining historical negatives up to the Section 9 cap (39). Each run persists
termination reason, expansion counts, hashes and certification-level disposition.

Does NOT change production defaults. Results are new frozen-protocol certificates
when historical resolved terrain/weather files cannot be reconstructed.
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
    graph_member_provenance,
    digest_obj,
)
from witness_certify_declared_infra import (  # noqa: E402
    installed_ids_for_infra,
    certify_witness,
)

FE = ROOT / "results/final_evidence"
PV = FE / "experiments/publication_validation_2026_12_13"
G1 = PV / "g1_identity_negative"
INV = G1 / "NEGATIVE_KEY_INVENTORY.csv"
OUT_CERT = G1 / "NEGATIVE_CERTIFICATION.csv"
OUT_SUM = G1 / "NEGATIVE_CERTIFICATION_SUMMARY.json"
OUT_BUDGET = PV / "RUN_BUDGET_ACCOUNTING.csv"
TRACE_DIR = G1 / "traces"


def _git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def _load_budget() -> pd.DataFrame:
    if OUT_BUDGET.is_file():
        return pd.read_csv(OUT_BUDGET)
    return pd.DataFrame(
        columns=[
            "package",
            "physical_key",
            "invocation_kind",
            "max_seconds",
            "max_expansions",
            "wall_s",
            "status",
            "git_sha",
            "ts_utc",
        ]
    )


def _append_budget(row: dict[str, Any]) -> None:
    df = _load_budget()
    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
    OUT_BUDGET.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_BUDGET, index=False, lineterminator="\n")


def _disposition(status: str, *, replay_ok: bool | None, limit: bool) -> str:
    st = str(status).upper()
    if st in {"OPTIMAL", "FEASIBLE"} and replay_ok:
        return "verified_feasible_witness"
    if st in {"OPTIMAL", "FEASIBLE"} and replay_ok is False:
        return "replay_failure"
    if st in {"INFEASIBLE"} and not limit:
        return "current_restricted_infeasible"
    if "LIMIT" in st or limit:
        return "UNRESOLVED_LIMIT"
    return "input_failure"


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
        "protocol_label": "pv_g1_frozen_current_protocol_v1",
        "identity_note": (
            "new_frozen_protocol_result; historical terrain/weather digests absent "
            "so not same-input historical recertification"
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
        row["preparation_fingerprint"] = meta.get("preparation_fingerprint_sha256") or meta.get(
            "preparation_fingerprint"
        )
        row["resolved_input_digest"] = meta.get("resolved_input_digest") or meta.get(
            "physical_identity_digest"
        )
        try:
            gp = graph_member_provenance(require_present=True)
            row["graph_members_digest"] = digest_obj(gp.get("members") or gp)
        except Exception as exc:  # noqa: BLE001
            row["graph_members_digest"] = None
            row["graph_provenance_error"] = str(exc)

        ev = evaluate_prepared(
            pack,
            installed=set(installed),
            max_seconds=float(max_seconds),
            max_expansions=int(max_expansions),
            include_energy_only=False,
        )
        wall = time.perf_counter() - t0
        row["wall_s"] = round(wall, 3)
        for k in (
            "status",
            "objective",
            "arrival_t",
            "min_soc",
            "n_expansions",
            "n_labels",
            "termination_reason",
            "hos_ok",
            "frontier_exhausted",
        ):
            if k in ev:
                row[k] = ev[k]
        # Common alternate field names
        row["status"] = str(ev.get("status") or ev.get("solver_status") or "UNKNOWN")
        row["objective"] = ev.get("objective", ev.get("cost"))
        row["n_expansions"] = ev.get("n_expansions", ev.get("expansions"))
        row["termination_reason"] = ev.get(
            "termination_reason", ev.get("stop_reason", ev.get("limit_reason"))
        )
        limit = "LIMIT" in str(row["status"]).upper() or bool(
            ev.get("hit_limit") or ev.get("time_limit") or ev.get("expansion_limit")
        )
        row["hit_limit"] = bool(limit)

        # Persist lightweight trace stub
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        stem = (
            f"{vehicle_key}_{od_id}_{soc}_{infra_tag}".replace(".", "p").replace("|", "_")
        )
        trace_path = TRACE_DIR / f"{stem}.json"
        trace_payload = {
            "row": {k: row[k] for k in row if k != "actions"},
            "eval_keys": sorted(ev.keys()),
            "actions": ev.get("actions") or ev.get("action_trace") or ev.get("solver_action_trace"),
        }
        # Drop huge blobs if present
        for heavy in ("actions",):
            if heavy in trace_payload and trace_payload[heavy] is not None:
                try:
                    if len(json.dumps(trace_payload[heavy])) > 2_000_000:
                        trace_payload[heavy] = {"omitted": "too_large"}
                except Exception:  # noqa: BLE001
                    pass
        trace_path.write_text(json.dumps(trace_payload, indent=2, default=str) + "\n", encoding="utf-8")
        row["trace_path"] = str(trace_path.relative_to(ROOT).as_posix())

        replay_ok = None
        if str(row["status"]).upper() in {"OPTIMAL", "FEASIBLE"}:
            try:
                # Prefer declared-infra certification when actions exist
                actions = ev.get("actions") or ev.get("action_trace") or []
                if not actions and ev.get("action_trace_json"):
                    raw = ev.get("action_trace_json")
                    actions = json.loads(raw) if isinstance(raw, str) else raw
                if not actions and ev.get("solver_action_trace_json"):
                    raw = ev.get("solver_action_trace_json")
                    actions = json.loads(raw) if isinstance(raw, str) else raw
                if actions:
                    cert = certify_witness(
                        pack=pack,
                        infra_tag=str(infra_tag),
                        actions=actions,
                        case_id=f"pv_g1_{vehicle_key}_{od_id}_{soc}_{infra_tag}",
                    )
                    # Fail-closed: only explicit verified_feasible_witness True counts.
                    # Never treat missing hos_ok / generic ok as a verified witness.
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
                else:
                    # Fail closed: missing actions never certify a feasible witness.
                    replay_ok = False
                    row["replay_cert"] = {
                        "verified_feasible_witness": False,
                        "reason": "missing_actions_fail_closed",
                    }
            except Exception as exc:  # noqa: BLE001
                replay_ok = False
                row["replay_error"] = str(exc)
        row["replay_ok"] = replay_ok
        row["disposition"] = _disposition(row["status"], replay_ok=replay_ok, limit=limit)
        row["ok"] = True
    except Exception as exc:  # noqa: BLE001
        row["wall_s"] = round(time.perf_counter() - t0, 3)
        row["ok"] = False
        row["status"] = "INPUT_OR_SOFTWARE_FAILURE"
        row["error"] = str(exc)
        row["traceback"] = traceback.format_exc()[-2000:]
        row["disposition"] = "input_failure"
        row["hit_limit"] = False
    return row


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-solves", type=int, default=39)
    ap.add_argument("--priority-only", action="store_true", help="Only priority=1 material negatives")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--resume", action="store_true", help="Skip keys already in NEGATIVE_CERTIFICATION.csv")
    args = ap.parse_args()

    if not INV.is_file():
        print("REFUSE: missing NEGATIVE_KEY_INVENTORY.csv; run run_pv_g0_g2_inventories.py first", file=sys.stderr)
        return 2

    inv = pd.read_csv(INV)
    if args.priority_only:
        inv = inv[inv["priority"] == 1].copy()
    inv = inv.sort_values(["priority", "vehicle_key", "od_id", "soc_frac", "infra_tag"])

    done_keys: set[str] = set()
    prior_rows: list[dict[str, Any]] = []
    if args.resume and OUT_CERT.is_file():
        prior = pd.read_csv(OUT_CERT)
        done_keys = set(prior["physical_key"].astype(str)) if "physical_key" in prior.columns else set()
        prior_rows = prior.to_dict(orient="records")

    results = list(prior_rows)
    n_new = 0
    for r in inv.itertuples(index=False):
        if n_new >= int(args.max_solves):
            break
        pk = str(r.physical_key)
        if pk in done_keys:
            continue
        if args.dry_run:
            print(f"DRY {pk}")
            n_new += 1
            continue
        print(f"[G1] solve {pk} priority={r.priority}", flush=True)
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
        # One escalation if LIMIT and still unresolved
        if row.get("disposition") == "UNRESOLVED_LIMIT":
            print(f"[G1] escalate {pk}", flush=True)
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
                    "package": "negative_key_recertification",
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
            row = esc  # keep escalated result as authoritative for this key
            n_new += 1  # count escalation as additional invocation
        results.append(row)
        _append_budget(
            {
                "package": "negative_key_recertification",
                "physical_key": pk,
                "invocation_kind": "standard" if not row.get("escalation") else "escalation_final",
                "max_seconds": row.get("max_seconds"),
                "max_expansions": row.get("max_expansions"),
                "wall_s": row.get("wall_s"),
                "status": row.get("status"),
                "git_sha": _git_sha(),
                "ts_utc": datetime.now(timezone.utc).isoformat(),
            }
        )
        n_new += 1
        done_keys.add(pk)
        # Persist after each solve for crash-safety
        pd.DataFrame(results).to_csv(OUT_CERT, index=False, lineterminator="\n")

    df = pd.DataFrame(results)
    if len(df):
        df.to_csv(OUT_CERT, index=False, lineterminator="\n")
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": _git_sha(),
        "n_certified_rows": int(len(df)),
        "n_new_solves_this_run": int(n_new),
        "disposition_counts": df["disposition"].value_counts().to_dict() if len(df) and "disposition" in df.columns else {},
        "identity_policy": "new_frozen_protocol_result when historical digests missing",
        "cap": int(args.max_solves),
    }
    G1.mkdir(parents=True, exist_ok=True)
    OUT_SUM.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
