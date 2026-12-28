"""Where the model reads and writes files.

Paths default to the repository checkout and can be changed with environment variables:
KPFM_NETWORK_DATA (network data folder), KPFM_OUTPUT (runs and result tables), KPFM_ASSUMPTIONS (input file).
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_NETWORK = ROOT / "data" / "example" / "network"
DEFAULT_ASSUMPTIONS = ROOT / "data" / "inputs" / "assumptions.yaml"
REGISTER = ROOT / "data" / "register"


def _env(name: str, default: Path) -> Path:
    value = os.environ.get(name)
    return Path(value).expanduser() if value else default


def assumptions_file() -> Path:
    return _env("KPFM_ASSUMPTIONS", DEFAULT_ASSUMPTIONS)


def network_data() -> Path:
    return _env("KPFM_NETWORK_DATA", EXAMPLE_NETWORK)


def output() -> Path:
    return _env("KPFM_OUTPUT", ROOT / "output")
