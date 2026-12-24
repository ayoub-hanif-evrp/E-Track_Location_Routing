"""Explicit speed-mode preparation. Defaults keep the primary peak-adaptive protocol."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

from contextlib import contextmanager
from typing import Any, Iterator

from astra_review.bootstrap import ensure_paths

ensure_paths()

import run_high_impact_realism_sprint as realism  # noqa: E402
import run_stage_c_hos_national as stage_c  # noqa: E402
from protocol_prepare import prepare_mission  # noqa: E402


@contextmanager
def _patched_speed(*, adapt_peak: bool, adapt_cont: bool, min_adapt_kmh: float = 40.0) -> Iterator[None]:
    orig = stage_c._patch_realistic_speed_policy

    def wrapped(*_a, **_k):
        return realism._patch_realistic_speed_policy(
            adapt_peak=adapt_peak,
            adapt_cont=adapt_cont,
            min_adapt_kmh=min_adapt_kmh,
        )

    stage_c._patch_realistic_speed_policy = wrapped  # type: ignore[assignment]
    try:
        yield
    finally:
        stage_c._patch_realistic_speed_policy = orig  # type: ignore[assignment]


def prepare_speed_mode(mode: str, **kwargs: Any) -> dict[str, Any]:
    """Prepare a mission under prescribed, peak-adaptive or continuous-only speed."""
    mode = str(mode)
    if mode == "prescribed":
        return prepare_mission(**kwargs, speed_patch=False)
    if mode == "peak":
        return prepare_mission(**kwargs, speed_patch=True)
    if mode == "continuous_only":
        with _patched_speed(adapt_peak=False, adapt_cont=True, min_adapt_kmh=40.0):
            return prepare_mission(**kwargs, speed_patch=True)
    raise ValueError(f"unknown speed mode {mode!r}")
