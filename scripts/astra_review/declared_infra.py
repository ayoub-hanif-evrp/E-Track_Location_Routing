"""ASTRA installation-ID interface. Frozen I0–I3 lookup stays unchanged."""
from __future__ import annotations

import sys
from pathlib import Path

_FE = Path(__file__).resolve().parents[1] / "final_evidence"
if str(_FE) not in sys.path:
    sys.path.insert(0, str(_FE))

from witness_certify_declared_infra import I_MAP  # noqa: E402

__all__ = [
    "I_MAP",
    "NINE_SITE_IDS",
    "installed_ids_for_declared",
    "installed_ids_for_infra",
]

NINE_SITE_IDS = frozenset(
    {
        "y_settat_ca",
        "y_benguerir_ca",
        "y_amskroud_ca",
        "y_settat_ac",
        "y_benguerir_ac",
        "y_bouznika_cr",
        "y_bouznika_rc",
        "y_larache_rt",
        "y_assilah_tr",
    }
)


def installed_ids_for_infra(infra_tag: str) -> set[str]:
    key = str(infra_tag)
    if key not in I_MAP:
        raise ValueError(f"unknown infra_tag {infra_tag!r}; expected I0–I3")
    return set(I_MAP[key])


def installed_ids_for_declared(installed: set[str] | list[str] | tuple[str, ...]) -> set[str]:
    """Explicit global installation IDs. Unknown ``y_*`` labels are rejected."""
    known = set(NINE_SITE_IDS)
    out = {str(x) for x in installed if str(x)}
    unknown = sorted(x for x in out if x not in known)
    if unknown:
        raise ValueError(f"unknown installation ids: {unknown}")
    return out
