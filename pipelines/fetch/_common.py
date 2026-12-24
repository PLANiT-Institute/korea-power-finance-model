"""Shared by the fetch scripts: output folder and manifest."""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
from pathlib import Path

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
MANIFEST = RAW / "MANIFEST.csv"
FIELDS = ["file", "source", "fetched_on", "sha256", "terms"]


def folder(*parts: str) -> Path:
    out = RAW.joinpath(*parts)
    out.mkdir(parents=True, exist_ok=True)
    return out


def record(out: Path, source: str, terms: str = "check the publisher's terms before sharing") -> None:
    """Add every file in `out` to data/raw/MANIFEST.csv; a file keeps its date while its content is unchanged."""
    known = {}
    if MANIFEST.exists():
        with MANIFEST.open(encoding="utf-8") as f:
            known = {r["file"]: r for r in csv.DictReader(f)}
    for p in sorted(x for x in out.rglob("*") if x.is_file()):
        name, digest = p.relative_to(RAW).as_posix(), hashlib.sha256(p.read_bytes()).hexdigest()
        if known.get(name, {}).get("sha256") != digest:
            today = dt.date.today().isoformat()
            known[name] = dict(zip(FIELDS, [name, source, today, digest, terms], strict=True))
    with MANIFEST.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(known[k] for k in sorted(known))
