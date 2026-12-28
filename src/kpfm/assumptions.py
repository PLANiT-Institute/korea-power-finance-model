"""Read data/inputs/assumptions.yaml.

`load()` returns plain nested values for the model. `entries()` returns the documented entries for the register.
Every caller gets its own copy, so a scenario can change values without affecting other runs.
"""

from __future__ import annotations

import copy
import hashlib
import json
from functools import lru_cache
from pathlib import Path

import yaml

from . import paths

STATUSES = ("observed", "reported", "estimated", "assumed", "design")


@lru_cache(maxsize=4)
def _raw(path: Path) -> dict:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"{path} is not valid YAML: {error}") from error
    if path != paths.DEFAULT_ASSUMPTIONS:
        expected, found = _keys(_raw(paths.DEFAULT_ASSUMPTIONS)), _keys(raw)
        if expected != found:
            differ = [f"missing {k}" for k in sorted(expected - found)] + [
                f"unknown {k}" for k in sorted(found - expected)
            ]
            raise ValueError(f"{path}: {', '.join(differ)}")
    return raw


def _is_entry(node) -> bool:
    return isinstance(node, dict) and "value" in node and "status" in node


def _keys(node, prefix: str = "") -> set[str]:
    if _is_entry(node) or not isinstance(node, dict):
        return {prefix}
    return {key for k, v in node.items() for key in _keys(v, f"{prefix}.{k}" if prefix else str(k))}


def _values(node):
    if _is_entry(node):
        return copy.deepcopy(node["value"])
    return {k: _values(v) for k, v in node.items()}


def load(path: Path | None = None) -> dict:
    return _values(_raw(path or paths.assumptions_file()))


def entries(path: Path | None = None) -> list[dict]:
    """Flat list of documented entries: key, value, unit, status, source, note."""
    out = []

    def walk(node, key):
        if _is_entry(node):
            out.append({"key": ".".join(key), **node})
            return
        for k, v in node.items():
            walk(v, [*key, str(k)])

    walk(_raw(path or paths.assumptions_file()), [])
    return out


def fingerprint(a: dict) -> str:
    return hashlib.sha256(json.dumps(a, sort_keys=True, default=str).encode()).hexdigest()[:16]


def interpolate(points: dict, year: int) -> float:
    """Linear interpolation over {year: value}; constant outside the range."""
    pts = {int(k): v for k, v in points.items()}
    ys = sorted(pts)
    if year <= ys[0]:
        return float(pts[ys[0]])
    if year >= ys[-1]:
        return float(pts[ys[-1]])
    for lo, hi in zip(ys, ys[1:], strict=False):
        if lo <= year <= hi:
            w = (year - lo) / (hi - lo)
            return float(pts[lo]) * (1 - w) + float(pts[hi]) * w
    raise ValueError(year)


def ledger_years(a: dict) -> list[int]:
    return list(range(a["years"]["ledger_start"], a["years"]["ledger_end"] + 1))
