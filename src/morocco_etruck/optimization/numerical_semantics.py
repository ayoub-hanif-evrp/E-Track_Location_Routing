"""Canonical numerical / certification semantics (Step 4).

Status, unit and identity helpers shared by producers, migrations and tests.
Does not invent energy-only evaluations or overwrite frozen historical digests.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

# Canonical certification categories (mutually distinguishable).
CERT_VERIFIED_FEASIBLE = "verified_feasible"
CERT_RESTRICTED_DISCRETE_INFEASIBLE = "restricted_discrete_infeasible"
CERT_FEASIBLE_INCUMBENT_VERIFIED = "feasible_incumbent_verified"
CERT_UNRESOLVED_LIMIT = "unresolved_limit"
CERT_REPLAY_FAILED = "replay_failed"
CERT_INPUT_FAILED = "input_failed"
CERT_NOT_EVALUATED = "not_evaluated"

# Historical aliases → canonical
CERT_ALIASES: dict[str, str] = {
    "limit_unresolved": CERT_UNRESOLVED_LIMIT,
    "LIMIT_UNRESOLVED": CERT_UNRESOLVED_LIMIT,
    "verified_feasible": CERT_VERIFIED_FEASIBLE,
    "restricted_discrete_infeasible": CERT_RESTRICTED_DISCRETE_INFEASIBLE,
    "feasible_incumbent_verified": CERT_FEASIBLE_INCUMBENT_VERIFIED,
    "unresolved_limit": CERT_UNRESOLVED_LIMIT,
    "replay_failed": CERT_REPLAY_FAILED,
    "input_failed": CERT_INPUT_FAILED,
    "INPUT_FAILED": CERT_INPUT_FAILED,
    "not_evaluated": CERT_NOT_EVALUATED,
    "NOT_EVALUATED": CERT_NOT_EVALUATED,
}


def canonicalize_certification(status: str | None) -> str:
    if status is None or status == "":
        return CERT_NOT_EVALUATED
    return CERT_ALIASES.get(str(status), str(status))


def energy_fields(*, evaluated: bool, feasible: bool | None = None) -> dict[str, Any]:
    """Nullable energy-only fields. SKIPPED ≠ infeasible."""
    if not evaluated:
        return {
            "energy_evaluated": False,
            "energy_status": "SKIPPED",
            "energy_feasible": None,
            "energy_feasible_energy_only": None,
        }
    return {
        "energy_evaluated": True,
        "energy_status": "EVALUATED",  # caller may overwrite with solver status
        "energy_feasible": bool(feasible),
        "energy_feasible_energy_only": bool(feasible),
    }


def energy_served_mask(row: Mapping[str, Any]) -> bool:
    """True only when energy-only was evaluated and reported feasible.

    Never treats SKIPPED / null as infeasible False for coverage counts.
    """
    if row.get("energy_evaluated") is False:
        return False
    status = str(row.get("energy_status") or "")
    if status in {"SKIPPED", "NOT_EVALUATED", ""}:
        # Legacy rows without energy_evaluated: SKIPPED must not count.
        if row.get("energy_evaluated") is None and status == "SKIPPED":
            return False
        if status == "SKIPPED":
            return False
    val = row.get("energy_feasible")
    if val is None:
        val = row.get("energy_feasible_energy_only")
    if val is None:
        return False
    if isinstance(val, float) and math.isnan(val):
        return False
    return bool(val) and str(val).lower() not in {"false", "0", "nan", ""}


def reserve_margins(
    *,
    min_soc: float,
    reserve_frac: float,
    usable_kwh: float,
) -> dict[str, float]:
    """Correct reserve margin units.

    Example: min_soc=0.118226345997, reserve=0.10, usable=600 →
      fraction=0.018226345997, pp=1.8226345997, kWh=10.9358075982
    """
    fraction = float(min_soc) - float(reserve_frac)
    return {
        "reserve_margin_fraction": fraction,
        "reserve_margin_pp": 100.0 * fraction,
        "reserve_margin_kwh": float(usable_kwh) * fraction,
    }


def diagnose_initial_energy(
    *,
    soc_frac: float,
    usable_kwh: float,
    quantum_kwh: int,
    effective_init_kwh: float | int | None = None,
) -> dict[str, Any]:
    """Nominal vs lattice init. Does not invent energy above declared SOC×usable.

    Historical optimistic path: ``int(round(soc*usable))`` then builder may keep
    that integer (e.g. 475×0.50 → 238). Corrected discrete protocol uses
    ``floor_q(soc*usable, q)`` (e.g. 236 at q=2) and never grants undeclared kWh.
    """
    from morocco_etruck.energy.battery_bounds import floor_q

    q = max(1, int(quantum_kwh))
    nominal = float(soc_frac) * float(usable_kwh)
    optimistic_round = int(round(nominal))
    corrected_floor_q = floor_q(nominal, q)
    effective = None if effective_init_kwh is None else int(effective_init_kwh)
    undeclared = None
    if effective is not None:
        undeclared = float(effective) - float(corrected_floor_q)
    return {
        "nominal_init_soc_frac": float(soc_frac),
        "nominal_init_kwh": nominal,
        "optimistic_round_init_kwh": optimistic_round,
        "corrected_floor_q_init_kwh": int(corrected_floor_q),
        "effective_init_kwh": effective,
        "init_quantum_kwh": q,
        "usable_kwh": float(usable_kwh),
        "undeclared_init_kwh_vs_floor_q": undeclared,
        "historical_rounding_policy": "int_round_soc_times_usable",
        "corrected_rounding_policy": "floor_q_soc_times_usable",
        "protocol_change_requires_step8": bool(
            effective is not None and int(effective) != int(corrected_floor_q)
        ),
    }
