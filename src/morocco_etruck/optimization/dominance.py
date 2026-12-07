"""Conservative same-(node, time) dominance for discrete MRLS."""

from __future__ import annotations

from morocco_etruck.optimization.resource_transitions import Label, label_state_key


def _same_resources(a: Label, b: Label) -> bool:
    """Exact resource identity (state key without node/time)."""
    return (
        a.E_truck == b.E_truck
        and a.E_trailer == b.E_trailer
        and a.can_charge == b.can_charge
        and a.drive_since_break_steps == b.drive_since_break_steps
        and a.daily_drive_steps == b.daily_drive_steps
        and a.stationary_accum_steps == b.stationary_accum_steps
    )


def dominates(a: Label, b: Label, *, compare_energy: bool = False) -> bool:
    """
    Return True if label a dominates label b.

    Requires same node and same time. a is better-or-equal in cost and in every
    compared resource, with at least one strict improvement.

    Energy monotonicity (``compare_energy=True``) is **unsafe** whenever a
    successor CHARGE quantum may be admissible for the lower-energy label but
    not the higher-energy one (headroom / energy-quantum interaction), and also
    under SOC-dependent charge taper (higher SOC can make the same ΔE slower).
    Default ``compare_energy=False`` therefore requires energy equality and only
    dominates on cost / charge-opportunity / HOS clocks / stationary accumulation.
    Exactness claims are scoped to this conservative rule. Callers that enable
    ``compare_energy`` must do so only through ``solve_mrls(..., diagnostic_mode=True)``.
    """
    if a.node != b.node or a.t != b.t:
        return False
    cost_ok = a.cost <= b.cost
    # Remaining charge opportunity is a resource (True better than False)
    charge_ok = a.can_charge or (not b.can_charge)
    charge_strict = a.can_charge and (not b.can_charge)
    # Less accumulated continuous / daily driving is weakly better
    hos_ok = a.drive_since_break_steps <= b.drive_since_break_steps
    hos_strict = a.drive_since_break_steps < b.drive_since_break_steps
    daily_ok = a.daily_drive_steps <= b.daily_drive_steps
    daily_strict = a.daily_drive_steps < b.daily_drive_steps
    # More stationary accumulation toward a break is weakly better (closer to reset)
    stat_ok = a.stationary_accum_steps >= b.stationary_accum_steps
    stat_strict = a.stationary_accum_steps > b.stationary_accum_steps

    if compare_energy:
        truck_ok = a.E_truck >= b.E_truck
        truck_strict = a.E_truck > b.E_truck
        if a.E_trailer is None and b.E_trailer is None:
            trailer_ok = True
            trailer_strict = False
        elif a.E_trailer is not None and b.E_trailer is not None:
            trailer_ok = a.E_trailer >= b.E_trailer
            trailer_strict = a.E_trailer > b.E_trailer
        else:
            return False
    else:
        # Conservative: energies must match (no unproved energy order).
        if a.E_truck != b.E_truck:
            return False
        if a.E_trailer != b.E_trailer:
            return False
        truck_ok = True
        truck_strict = False
        trailer_ok = True
        trailer_strict = False

    if not (cost_ok and truck_ok and trailer_ok and charge_ok and hos_ok and daily_ok and stat_ok):
        return False
    strict = (
        (a.cost < b.cost)
        or truck_strict
        or trailer_strict
        or charge_strict
        or hos_strict
        or daily_strict
        or stat_strict
    )
    return strict


class DominanceStore:
    """Pareto archive keyed by (node, t).

    Always skips exact duplicate states at equal cost (safe under
    ``label_state_key`` completeness). Optional Pareto dominance uses the
    conservative rule unless ``compare_energy=True``.
    """

    def __init__(self, enabled: bool = True, *, compare_energy: bool = False) -> None:
        self.enabled = enabled
        self.compare_energy = bool(compare_energy)
        self._store: dict[tuple[str, int], list[Label]] = {}
        self.dominated_count = 0

    def accept(self, lab: Label) -> bool:
        """
        Insert lab if not dominated; remove labels that lab dominates.
        Returns True if lab should be expanded / kept.
        """
        key = (lab.node, lab.t)
        bucket = self._store.setdefault(key, [])

        # Exact state+cost skip (dominance on or off). Equal labels under
        # label_state_key have identical successors; keeping the first is safe.
        for existing in bucket:
            if existing.cost == lab.cost and _same_resources(existing, lab):
                self.dominated_count += 1
                return False

        if not self.enabled:
            bucket.append(lab)
            return True

        for existing in list(bucket):
            if dominates(existing, lab, compare_energy=self.compare_energy):
                self.dominated_count += 1
                return False
        kept: list[Label] = []
        for existing in bucket:
            if dominates(lab, existing, compare_energy=self.compare_energy):
                self.dominated_count += 1
            else:
                kept.append(existing)
        kept.append(lab)
        self._store[key] = kept
        return True
