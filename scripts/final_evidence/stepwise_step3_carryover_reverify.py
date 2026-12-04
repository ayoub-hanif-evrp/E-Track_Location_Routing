"""Step 3: re-verify Step-2 carryover fixtures under corrected dominance/LIMIT."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.optimization.independent_oracle import solve_oracle  # noqa: E402
from morocco_etruck.optimization.label_setting import solve_mrls  # noqa: E402
from morocco_etruck.optimization.problem import ArcData, RoutingInstance, StationData  # noqa: E402
from morocco_etruck.optimization.reference_solver import solve_reference  # noqa: E402

IN_PATH = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step2/STEP3_CARRYOVER_FIXTURES.json"
OUT_PATH = ROOT / "results/final_evidence/experiments/referee_2026_12_03_stepwise/step3/CARRYOVER_REVERIFY.json"


def inst_from_spec(spec: dict) -> RoutingInstance:
    hos = spec["hos"]
    stations = {
        sid: StationData(sid, float(st["power_kw"]), float(st["eta"]), int(st["price"]))
        for sid, st in spec["stations"].items()
    }
    arcs = [
        ArcData(
            a["u"], a["v"], int(a["dt"]), int(a["dE_truck"]), int(a["dE_trailer"]),
            int(a["cost"]), power_ok=bool(a["power_ok"]),
            arc_id=(a["arc_id"] if a.get("arc_id") else None),
        )
        for a in spec["arcs"]
    ]
    kw: dict = {}
    if spec.get("terminal"):
        term = spec["terminal"]
        kw.update(
            objective_mode="energy_replenishment_cost",
            terminal_target_truck_kwh=term["target_truck"],
            terminal_target_trailer_kwh=term["target_trailer"],
            terminal_price_cents_per_grid_kwh=term["price"],
            terminal_eta=term["eta"],
        )
    return RoutingInstance(
        name=str(spec["name"]),
        nodes=list(spec["nodes"]),
        arcs=arcs,
        origin=spec["origin"],
        destination=spec["destination"],
        deadline_steps=int(spec["deadline"]),
        E_truck_cap=int(spec["E_truck_cap"]),
        E_truck_min=int(spec["E_truck_min"]),
        E_truck_init=int(spec["E_truck_init"]),
        E_trailer_cap=spec["E_trailer_cap"],
        E_trailer_min=spec["E_trailer_min"],
        E_trailer_init=spec["E_trailer_init"],
        stations=stations,
        active_stations=set(spec["active_stations"]),
        power_source=spec["power_source"],
        refrigeration_on=bool(spec["refrigeration_on"]),
        aux_kwh_per_step=int(spec["aux_kwh_per_step"]),
        tru_kwh_per_step=int(spec["tru_kwh_per_step"]),
        aux_w=float(spec["aux_w"]),
        tru_mean_w=float(spec["tru_mean_w"]),
        wait_max_steps=int(spec["wait_max_steps"]),
        time_step_min=int(spec["time_step_min"]),
        energy_quantum_kwh=int(spec["energy_quantum_kwh"]),
        hos_in_search=bool(hos["enabled"]),
        hos_max_continuous_driving_steps=int(hos["max_cont_steps"]),
        hos_min_break_steps=int(hos["min_break_steps"]),
        hos_max_daily_driving_steps=int(hos["max_daily_steps"]),
        hos_rest_nodes=(frozenset(hos["rest_nodes"]) if hos["rest_nodes"] is not None else None),
        apply_charge_taper=False,
        **kw,
    )


def main() -> int:
    data = json.loads(IN_PATH.read_text(encoding="utf-8"))
    rows = []
    for item in data:
        spec = item["spec"]
        inst = inst_from_spec(spec)
        o = solve_oracle(spec, wait_policy="restricted", max_states=300_000)
        ref = solve_reference(inst, max_expansions=1_000_000, max_seconds=15.0)
        m_off = solve_mrls(inst, use_dominance=False, max_expansions=400_000, max_seconds=12.0)
        m_on = solve_mrls(inst, use_dominance=True, max_expansions=200_000, max_seconds=10.0)
        row = {
            "case_id": item["case_id"],
            "prior_classification": item["classification"],
            "oracle": [o["status"], o["objective"], o["arrival_t"]],
            "reference": [ref.status.value, ref.objective, ref.final_label.t if ref.final_label else None],
            "mrls_off": [m_off.status.value, m_off.objective, m_off.final_label.t if m_off.final_label else None],
            "mrls_on": [m_on.status.value, m_on.objective, m_on.final_label.t if m_on.final_label else None],
            "mrls_on_stats": {
                "expanded": m_on.stats.get("labels_expanded"),
                "dominated": m_on.stats.get("labels_dominated"),
                "runtime_s": round(float(m_on.stats.get("runtime_s", 0.0)), 3),
            },
        }
        agree = (
            row["oracle"][0] != "UNRESOLVED_LIMIT"
            and row["reference"][:2] == row["oracle"][:2]
            and row["mrls_off"][:2] == row["oracle"][:2]
            and row["mrls_on"][:2] == row["oracle"][:2]
        )
        row["agree_identical_universe"] = agree
        row["mrls_on_still_limit"] = m_on.status.value == "LIMIT_REACHED"
        rows.append(row)
        print(item["case_id"], "agree" if agree else "DIFF", m_on.status.value, flush=True)

    summary = {
        "n": len(rows),
        "n_agree": sum(1 for r in rows if r["agree_identical_universe"]),
        "n_mrls_on_limit": sum(1 for r in rows if r["mrls_on_still_limit"]),
        "n_disagree": sum(1 for r in rows if not r["agree_identical_universe"]),
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
