"""I/O helpers, Markdown tables, git SHA."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

import pandas as pd

from .paths import MR, ROOT


def git_sha() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip()
        )
    except Exception:  # noqa: BLE001
        return "unknown"


def sha256_file(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bool_series(s: pd.Series) -> pd.Series:
    return s.astype(str).str.lower().isin({"true", "1", "yes"})


def df_to_md(df: pd.DataFrame, float_fmt: str = "{:.6g}") -> str:
    cols = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join("---" for _ in cols) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            if pd.isna(v):
                cells.append("—")
            elif isinstance(v, float):
                cells.append(float_fmt.format(v))
            elif isinstance(v, bool):
                cells.append("yes" if v else "no")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def load_road_nodes() -> pd.DataFrame:
    p = MR / "road_nodes.csv"
    if not p.is_file():
        p = ROOT / "data/processed/road_nodes.csv"
    return pd.read_csv(p, low_memory=False)


def load_road_edges() -> pd.DataFrame:
    p = MR / "road_edges.csv"
    if not p.is_file():
        p = ROOT / "data/processed/road_edges.csv"
    return pd.read_csv(p, low_memory=False)


def load_yaml_scalar(path: Path, key_path: list[str]) -> Any:
    if not path.is_file():
        return None
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        cur: Any = data
        for k in key_path:
            cur = cur[k] if isinstance(cur, dict) else None
        return cur
    except Exception:  # noqa: BLE001
        return None


def parse_node_path(s: Any) -> list:
    if isinstance(s, list):
        return s
    import ast

    try:
        return json.loads(s)
    except Exception:
        return ast.literal_eval(str(s))