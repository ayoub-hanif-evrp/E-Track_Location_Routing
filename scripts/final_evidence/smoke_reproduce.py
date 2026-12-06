#!/usr/bin/env python3
"""One-command small reproduction (Step 10, S10-02): tiny oracle + representative served case.

Not the full campaign. It runs:
  1. The Step-2 independent finite-state HOS oracle tests (tests/unit/test_stepwise_step2_hos_reference.py).
  2. One representative served primary case (eactros_600, casa_marrakech, I1_benguerir_ca, stressed,
     taken from the Step-8 served-key certification): rebuild the mission with the pinned
     protocol (prepare_mission, stored terrain, cool, 2-min), replay the stored action trace with
     continuous_replay_multiroute, and compare replay min SOC and trace digest with the panel.

Requires the pinned graph (run restore_multiroute_graph.py first) and the locked environment.
Writes a JSON log to artifacts/verification/ (git-ignored). Exit 0 only if every item passes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "scripts/final_evidence")]
CERT = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step8/STEP8_SERVED_KEY_CERTIFICATION.csv"
# Mutable run output goes to the git-ignored artifacts/ tree so that re-running
# never dirties a clean checkout. The committed Step-10 record is kept under
# results/final_evidence/experiments/referee_2026_12_03_stepwise/step10/ and is not overwritten.
LOG = ROOT / "artifacts/verification/SMOKE_REPRODUCTION_LOG.json"
TOL = 1e-6


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def oracle_step() -> dict:
    t0 = time.time()
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
           "tests/unit/test_stepwise_step2_hos_reference.py"]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    tail = (proc.stdout or "").strip().splitlines()[-1:] or [""]
    return {"item": "hos_oracle_step2", "command": " ".join(cmd), "returncode": proc.returncode,
            "summary": tail[0], "seconds": round(time.time() - t0, 2), "passed": proc.returncode == 0}


def representative_case() -> dict:
    from protocol_prepare import prepare_mission  # noqa: WPS433
    from morocco_etruck.optimization.multiroute_adapter import clone_physics_instance_for_subset
    from morocco_etruck.optimization.multiroute_replay import continuous_replay_multiroute
    from stepwise_step8_reconcile_evidence import _charge_nodes, _installed_set_from_infra, _load_actions

    t0 = time.time()
    cert = pd.read_csv(CERT)
    cand = cert[(cert.vehicle_key == "eactros_600") & (cert.od_id == "casa_marrakech")
                & (cert.infra_tag == "I1") & cert.cert_pass.astype(str).str.lower().eq("true")]
    if cand.empty:
        return {"item": "representative_case", "passed": False, "reason": "no certified representative row"}
    r = cand.iloc[0]
    tp = ROOT / str(r.trace_path)
    trace_digest_ok = _sha256(tp) == str(r.trace_sha256)
    actions = _load_actions(tp)
    pack = prepare_mission(
        vehicle_key=str(r.vehicle_key), od_id=str(r.od_id), payload=float(r.payload_kg), soc=float(r.soc_frac),
        q=2, time_step_min=2, apply_taper=True, speed_patch=True, refrigeration_on=True,
        weather_id="cool", soc_min=0.1, terrain_profile_version="stored", weather_points_mode="pilot",
    )
    mid = pack["meta"]["mission_id"]
    ctx = pack["context"]["prepared"][mid].ctx
    tmpl = pack["context"]["prepared"][mid].template
    active = _charge_nodes(actions) or _installed_set_from_infra(str(r.infra_tag))
    inst = clone_physics_instance_for_subset(tmpl, active_stations=active, name="smoke_repro")
    crep, extras = continuous_replay_multiroute(ctx, inst, actions, emit_trace=True)
    min_soc = float(getattr(extras, "min_soc"))
    panel_min = float(r.panel_min_soc)
    checks = {
        "trace_digest_matches_certification": trace_digest_ok,
        "replay_ok": bool(crep.ok),
        "replay_min_soc_matches_panel": abs(min_soc - panel_min) <= TOL,
    }
    return {
        "item": "representative_case",
        "case_id": str(r.case_id),
        "trace_path": str(r.trace_path),
        "protocol": "prepare_mission(q=2, 2-min, stored terrain, cool, soc_min=0.1); continuous_replay_multiroute",
        "replay_min_soc": min_soc,
        "panel_min_soc": panel_min,
        "abs_diff": abs(min_soc - panel_min),
        "checks": checks,
        "seconds": round(time.time() - t0, 2),
        "passed": all(checks.values()),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-oracle", action="store_true", help="for quick local iteration only (not for CI)")
    args = ap.parse_args()
    import numpy, pandas as _pd, networkx  # noqa: E401,WPS433
    env = {"python": platform.python_version(), "platform": platform.platform(),
           "numpy": numpy.__version__, "pandas": _pd.__version__, "networkx": networkx.__version__}
    items = []
    if not args.skip_oracle:
        items.append(oracle_step())
    items.append(representative_case())
    passed = all(i.get("passed") for i in items)
    log = {"script": "scripts/final_evidence/smoke_reproduce.py", "environment": env,
           "items": items, "passed": passed}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    LOG.write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(log, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
