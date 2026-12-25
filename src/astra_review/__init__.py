"""Editable-install shim. Historical pyproject installs packages from src only.

The review sources live in scripts/astra_review. Extending __path__ lets
``import astra_review`` succeed after ``pip install -e ".[dev]"`` without
changing the hashed historical pyproject.toml.
"""
from pathlib import Path

_REAL = Path(__file__).resolve().parents[2] / "scripts" / "astra_review"
if not _REAL.is_dir():
    raise ImportError(f"ASTRA review sources missing: {_REAL}")
__path__ = [str(_REAL)]
_INIT = _REAL / "__init__.py"
if _INIT.is_file():
    exec(compile(_INIT.read_text(encoding="utf-8"), str(_INIT), "exec"), globals())
