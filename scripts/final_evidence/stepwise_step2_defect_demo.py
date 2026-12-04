"""Step 2 (referee 2026-12-03): reproduce the reference-solver HOS state-key defect.

Run BEFORE and AFTER the reference_solver fix:

    python scripts/final_evidence/stepwise_step2_defect_demo.py <output.json>

The script
  1. runs the *production* ``solve_reference`` and ``solve_mrls`` (both
     dominance modes) on three reachable diamond-merge fixtures; and
  2. runs a local Dijkstra harness over the production transitions with three
     pluggable visited-keys -- legacy (no HOS fields), partial
     (+drive_since_break/+daily_drive, no stationary_accum) and full
     (+stationary_accum) -- to attribute the defect to individual fields.

Each fixture has a unique hand-derived optimum (derived in the docstrings
below by exhaustive itinerary reasoning, not from any solver). The two labels
colliding at the merge node M coincide in the legacy visited key
(node, t, E_truck, E_trailer, can_charge) yet differ in exactly the HOS clock
that decides legality of the only deadline-feasible onward leg.

Design note: an earlier draft of these fixtures was *not* outcome-binding
(alternative itineraries bypassed the manufactured merge); the first run was
kept in the session log, the fixtures were redesigned so the merge is the
unique binding constraint, and the demo was rerun (still pre-fix code).
"""

from __future__ import annotations

import json
import subprocess
import sys
from heapq import heappop, heappush
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from morocco_etruck.optimization.label_setting import solve_mrls  # noqa: E402
from morocco_etruck.optimization.problem import ArcData, RoutingInstance, StationData  # noqa: E402
from morocco_etruck.optimization.reference_solver import solve_reference  # noqa: E402
from morocco_etruck.optimization.resource_transitions import (  # noqa: E402
    Label,
    apply_charge,
    apply_drive,
    apply_wait,
)


def _inst(name, nodes, arcs, **kw) -> RoutingInstance:
    base = dict(
        origin="O",
        destination="D",
        deadline_steps=58,
        E_truck_cap=100,
        E_truck_min=0,
        E_truck_init=100,
        E_trailer_cap=None,
        E_trailer_min=None,
        E_trailer_init=None,
        stations={},
        active_stations=set(),
        power_source="A",
        refrigeration_on=False,
        wait_max_steps=9,
        time_step_min=5,
        energy_quantum_kwh=1,
        apply_charge_taper=False,
    )
    base.update(kw)
    return RoutingInstance(name=name, nodes=nodes, arcs=arcs, **base)


def diamond_continuous(bad_first: bool, hos: bool = True) -> RoutingInstance:
    """ts=5 min. HOS limits: continuous 54 steps (270 min), break 9 (45 min).

    Merge node M at t=53 with (E=70, cost 15) via two reachable histories:
      H1 (via P): DRIVE 25 + DRIVE 28, no break -> drive clock 53 steps (265 min)
      H2 (via N): DRIVE 40, WAIT 9 at rest node N (qualifying break, clock
                  resets), DRIVE 4 -> drive clock 4 steps (20 min)
    Final leg M->D is 12 steps (60 min): legal only for H2 (4+12<=54;
    H1 gives 65 > 54). A break at M for H1 arrives at t=74 > deadline 65.
    Without the full 9-step break H2's clock at M is 44 steps (44+12=56 > 54),
    The optimum (cost 18, arrival 65) requires a qualifying break (taken at N
    or at M); H1 cannot use either within the deadline.
    Costs are swapped between the two variants to control which colliding
    label the legacy visited key retains first.
    """
    c_op, c_pm, c_on, c_nm = (1, 14, 11, 4) if bad_first else (13, 2, 1, 14)
    arcs = [
        ArcData("O", "P", dt_steps=25, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=c_op),
        ArcData("P", "M", dt_steps=28, dE_truck_kwh=20, dE_trailer_kwh=0, road_cost=c_pm),
        ArcData("O", "N", dt_steps=40, dE_truck_kwh=25, dE_trailer_kwh=0, road_cost=c_on),
        ArcData("N", "M", dt_steps=4, dE_truck_kwh=5, dE_trailer_kwh=0, road_cost=c_nm),
        ArcData("M", "D", dt_steps=12, dE_truck_kwh=10, dE_trailer_kwh=0, road_cost=3),
    ]
    return _inst(
        f"diamond_continuous_{'badfirst' if bad_first else 'goodfirst'}_hos{int(hos)}",
        ["O", "P", "N", "M", "D"],
        arcs,
        deadline_steps=65,
        hos_in_search=hos,
        hos_rest_nodes=frozenset({"N", "M"}),
    )


def diamond_daily(bad_first: bool) -> RoutingInstance:
    """ts=5 min. Daily cap 108 steps (540 min); continuous cap 54.

    Merge node M at t=135 with (E=100, cost 10) via:
      H_A: DRIVE 54, WAIT 9 (break), DRIVE 4, WAIT 9, WAIT 9, DRIVE 50
           -> daily_drive 108 steps (at cap), continuous clock 50 steps
      H_B: DRIVE 30, WAIT 9, DRIVE 30, WAIT 9, DRIVE 30, WAIT 9, WAIT 9, DRIVE 9
           -> daily_drive 99 steps, continuous clock 9 steps
    Every H_A itinerary reaches M with daily_drive=108 (breaks never reset the
    daily clock), so the final 4-step leg M->D always violates the daily cap
    (112 > 108) while its continuous check (50+4=54) passes exactly. H_B
    drives it legally, reaching M at t=117 (colliding with H_A's arrival
    there) and D at t=121.
    Hand-derived optimum: OPTIMAL cost 15, arrival t=121 (H_B itinerary).
    """
    a1, a2, a3, b1, b2, b3, b4 = (0, 0, 10, 5, 0, 0, 5) if bad_first else (5, 0, 5, 0, 0, 0, 10)
    arcs = [
        ArcData("O", "a1", dt_steps=54, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=a1),
        ArcData("a1", "a2", dt_steps=4, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=a2),
        ArcData("a2", "M", dt_steps=50, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=a3),
        ArcData("O", "b1", dt_steps=30, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b1),
        ArcData("b1", "b2", dt_steps=30, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b2),
        ArcData("b2", "b3", dt_steps=30, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b3),
        ArcData("b3", "M", dt_steps=9, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=b4),
        ArcData("M", "D", dt_steps=4, dE_truck_kwh=0, dE_trailer_kwh=0, road_cost=5),
    ]
    return _inst(
        f"diamond_daily_{'badfirst' if bad_first else 'goodfirst'}",
        ["O", "a1", "a2", "b1", "b2", "b3", "M", "D"],
        arcs,
        deadline_steps=139,
        hos_in_search=True,
        hos_rest_nodes=frozenset({"a1", "a2", "b1", "b2", "b3", "M"}),
    )


KEY_VARIANTS = {
    "legacy_no_hos": lambda l: (l.node, l.t, l.E_truck, l.E_trailer, l.can_charge),
    "partial_dsb_daily": lambda l: (
        l.node, l.t, l.E_truck, l.E_trailer, l.can_charge,
        l.drive_since_break_steps, l.daily_drive_steps,
    ),
    "full_with_accum": lambda l: (
        l.node, l.t, l.E_truck, l.E_trailer, l.can_charge,
        l.drive_since_break_steps, l.daily_drive_steps, l.stationary_accum_steps,
    ),
}


def solve_with_key(inst: RoutingInstance, key_fn) -> tuple[str, int | None, int | None]:
    """Dijkstra over production transitions with a pluggable visited key.

    Mirrors the reference solver's generation (full WAIT range, one charge
    burst via can_charge) so the only difference is the visited key.
    """
    labels: dict[int, Label] = {}
    best: dict[tuple, int] = {}
    nid = 0
    start = Label(
        node=inst.origin, t=0, E_truck=inst.E_truck_init,
        E_trailer=inst.E_trailer_init, cost=0, pred_id=None,
        action={"type": "START"}, label_id=nid,
        can_charge=inst.origin in inst.active_stations,
    )
    nid += 1
    labels[start.label_id] = start
    best[key_fn(start)] = 0
    heap = [(0, 0, start.label_id)]
    while heap:
        cost, _t, lid = heappop(heap)
        lab = labels[lid]
        if cost > best.get(key_fn(lab), cost):
            continue
        if lab.node == inst.destination:
            return "OPTIMAL", lab.cost, lab.t

        def push(nxt: Label) -> None:
            key = key_fn(nxt)
            prev = best.get(key)
            if prev is not None and prev <= nxt.cost:
                return
            best[key] = nxt.cost
            labels[nxt.label_id] = nxt
            heappush(heap, (nxt.cost, nxt.t, nxt.label_id))

        for arc in inst.outgoing(lab.node):
            r = apply_drive(inst, lab, arc, nid)
            if r.ok and r.label is not None:
                nid += 1
                push(r.label)
        if lab.can_charge and lab.node in inst.active_stations:
            q = max(1, int(inst.energy_quantum_kwh))
            for de in range(q, inst.E_truck_cap - lab.E_truck + 1, q):
                r = apply_charge(inst, lab, de, nid)
                if r.ok and r.label is not None:
                    nid += 1
                    push(r.label)
        for k in range(1, inst.wait_max_steps + 1):
            r = apply_wait(inst, lab, k, nid)
            if r.ok and r.label is not None:
                nid += 1
                push(r.label)
    return "INFEASIBLE", None, None


def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    cases = [
        ("diamond_continuous_badfirst", diamond_continuous(True), ("OPTIMAL", 18, 65)),
        ("diamond_continuous_goodfirst", diamond_continuous(False), ("OPTIMAL", 18, 65)),
        ("diamond_continuous_hosoff", diamond_continuous(True, hos=False), ("OPTIMAL", 18, 56)),
        ("diamond_daily_badfirst", diamond_daily(True), ("OPTIMAL", 15, 121)),
        ("diamond_daily_goodfirst", diamond_daily(False), ("OPTIMAL", 15, 121)),
    ]
    records = []
    for name, inst, expected in cases:
        ref = solve_reference(inst, max_expansions=2_000_000, max_seconds=120.0)
        m_on = solve_mrls(inst, use_dominance=True, max_expansions=2_000_000, max_seconds=120.0)
        m_off = solve_mrls(inst, use_dominance=False, max_expansions=2_000_000, max_seconds=120.0)
        variants = {vn: solve_with_key(inst, fn) for vn, fn in KEY_VARIANTS.items()}
        rec = {
            "case": name,
            "expected_hand_derived": {"status": expected[0], "objective": expected[1], "arrival_t": expected[2]},
            "production_reference": {
                "status": ref.status.value, "objective": ref.objective,
                "arrival_t": (ref.final_label.t if ref.final_label is not None else None),
            },
            "production_mrls_dominance_on": {
                "status": m_on.status.value, "objective": m_on.objective,
                "arrival_t": (m_on.final_label.t if m_on.final_label is not None else None),
            },
            "production_mrls_dominance_off": {
                "status": m_off.status.value, "objective": m_off.objective,
                "arrival_t": (m_off.final_label.t if m_off.final_label is not None else None),
            },
            "key_variants_harness": {
                vn: {"status": s, "objective": o, "arrival_t": t} for vn, (s, o, t) in variants.items()
            },
        }
        rec["reference_matches_expected"] = (
            rec["production_reference"]["status"] == expected[0]
            and rec["production_reference"]["objective"] == expected[1]
            and rec["production_reference"]["arrival_t"] == expected[2]
        )
        records.append(rec)
        print(json.dumps(rec, indent=None))
    payload = {"git_head": head, "cases": records}
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
