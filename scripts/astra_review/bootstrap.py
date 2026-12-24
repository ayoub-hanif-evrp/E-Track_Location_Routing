"""Put src and script roots on sys.path for ASTRA entry points."""
from __future__ import annotations

import sys
from pathlib import Path as _AstraPath
_SCRIPTS = str(_AstraPath(__file__).resolve().parents[1])
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"


def install_package_root() -> Path:
    """Make ``import astra_review`` work before this module can be imported."""
    s = str(SCRIPTS)
    if s not in sys.path:
        sys.path.insert(0, s)
    return ROOT


def ensure_paths() -> Path:
    for p in (
        ROOT / "src",
        ROOT / "scripts",
        ROOT / "scripts" / "final_evidence",
        ROOT / "scripts" / "astra_review",
    ):
        s = str(p)
        if s not in sys.path:
            sys.path.insert(0, s)
    return ROOT
