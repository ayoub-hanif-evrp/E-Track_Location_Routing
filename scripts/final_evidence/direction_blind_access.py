#!/usr/bin/env python3
"""Direction-aware vs direction-blind installed-set mapping (referee P0.1).

Blind treatment maps a paid directional investment to the opposite-direction
route-accessible station at the same place when the invested carriageway is
not on the OD template. Does not invent road edges or a second capacity resource.
"""
from __future__ import annotations

from typing import Iterable

# Opposite carriageway / approach pairs (site ids).
SURROGATE_PAIR: dict[str, str] = {
    "y_benguerir_ca": "y_benguerir_ac",
    "y_benguerir_ac": "y_benguerir_ca",
    "y_settat_ca": "y_settat_ac",
    "y_settat_ac": "y_settat_ca",
}


def site_to_station_key(site_id: str, key_of: dict[str, str] | None = None) -> str:
    if key_of and site_id in key_of:
        return str(key_of[site_id])
    return site_id[2:] if site_id.startswith("y_") else site_id


def station_on_template(station_key: str, site_id: str, template_stations: set[str]) -> bool:
    return station_key in template_stations or site_id in template_stations


def installed_for_model(
    *,
    invest: Iterable[str],
    model: str,
    template_stations: set[str],
    key_of: dict[str, str] | None = None,
) -> tuple[set[str], set[str], dict[str, str]]:
    """Return (effective_installed site ids, surrogate_ids, mapping notes).

    direction_aware
        Keep investment sites whose station_key exists on this OD template.
        Wrong-way investments yield an empty effective set (no teleport).

    direction_blind
        For each investment not on-template, activate the opposite CA/AC
        counterpart when that counterpart's station_key is on the template.
        Optimistic zero-transfer place-level access; surrogate ≠ new charger.
    """
    invest_set = {str(s) for s in invest}
    notes: dict[str, str] = {}
    if model == "direction_aware":
        effective: set[str] = set()
        for sid in invest_set:
            skey = site_to_station_key(sid, key_of)
            if station_on_template(skey, sid, template_stations):
                effective.add(sid)
                notes[sid] = "on_template"
            else:
                notes[sid] = "invested_not_on_template"
        return effective, set(), notes

    if model != "direction_blind":
        raise ValueError(f"unknown access model: {model}")

    effective = set()
    surrogates: set[str] = set()
    for sid in invest_set:
        skey = site_to_station_key(sid, key_of)
        if station_on_template(skey, sid, template_stations):
            effective.add(sid)
            notes[sid] = "on_template"
            # Optimistic place-level: also activate opposite if present on template.
            opp = SURROGATE_PAIR.get(sid)
            if opp is not None:
                opp_key = site_to_station_key(opp, key_of)
                if station_on_template(opp_key, opp, template_stations):
                    effective.add(opp)
                    surrogates.add(opp)
                    notes[opp] = f"blind_pair_of_{sid}"
            continue
        opp = SURROGATE_PAIR.get(sid)
        if opp is None:
            notes[sid] = "invested_not_on_template_no_pair"
            continue
        opp_key = site_to_station_key(opp, key_of)
        if station_on_template(opp_key, opp, template_stations):
            effective.add(opp)
            surrogates.add(opp)
            notes[sid] = f"mapped_to_surrogate_{opp}"
            notes[opp] = f"surrogate_for_{sid}"
        else:
            notes[sid] = "invested_not_on_template_pair_also_missing"
    return effective, surrogates, notes
