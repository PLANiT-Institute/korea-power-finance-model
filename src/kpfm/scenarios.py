"""Read scenarios.yaml and turn a scenario into model inputs."""

from __future__ import annotations

import copy
from functools import lru_cache
from pathlib import Path

import yaml

FILE = Path(__file__).with_name("scenarios.yaml")
SHOCKED = {  # rates raised by wacc_shock
    "financing": ("wacc_re_current_rules", "wacc_re_cfd", "wacc_storage", "wacc_thermal"),
    "grid": ("rate_kepco", "rate_public"),
}


@lru_cache(maxsize=1)
def _raw() -> dict:
    return yaml.safe_load(FILE.read_text(encoding="utf-8"))


def all_scenarios() -> dict[str, dict]:
    """{run id: complete definition}."""
    raw = _raw()
    out = {}
    for set_name, block in raw["sets"].items():
        shared = {k: v for k, v in block.items() if k not in ("about", "runs")}
        for rid, own in block["runs"].items():
            unknown = set(shared | own) - set(raw["defaults"])
            if unknown:
                raise ValueError(f"{rid}: unknown fields {sorted(unknown)}")
            if rid in out:
                raise ValueError(f"{rid} is defined twice")
            out[rid] = copy.deepcopy(raw["defaults"] | shared | own) | {"id": rid, "set": set_name}
    return out


def sets() -> dict[str, str]:
    return {name: block["about"] for name, block in _raw()["sets"].items()}


def ledger_runs() -> list[str]:
    return list(_raw()["ledgers"])


def dependencies(rid: str) -> list[str]:
    """Runs that must be solved before `rid`."""
    s = all_scenarios()[rid]
    needs = [s["dispatch_from"], (s["carbon_path"] or {}).get("from")]
    return [x for x in needs if x]


def with_dependencies(ids: list[str]) -> list[str]:
    """`ids` and everything they need, in solving order."""
    out: list[str] = []

    def add(rid: str) -> None:
        for need in dependencies(rid):
            add(need)
        if rid not in out:
            out.append(rid)

    for rid in ids:
        add(rid)
    return out


def apply(scenario: dict, a: dict) -> dict:
    """Assumptions for this scenario. The input is not changed."""
    a = copy.deepcopy(a)
    for key, value in scenario["changes"].items():
        *parents, last = key.split(".")
        node = a
        for k in parents:
            node = node[k]
        if last not in node:
            raise KeyError(f"{scenario['id']}: unknown input {key}")
        node[last] = copy.deepcopy(value)
    for section, keys in SHOCKED.items():
        for key in keys:
            a[section][key] += scenario["wacc_shock"]
    return a


def carbon_path(scenario: dict, a: dict, source_result: dict) -> dict[int, int]:
    """Common carbon price: shadow price of the caps in the source run + current allowance price, KRW/t."""
    scale = scenario["carbon_path"].get("scale", 1.0)
    now = a["emissions"]["price_current_krw_t"]
    path = {y: round(r["cap_shadow_price_krw_t"] + now) for y, r in source_result.items()}
    return {y: round(v * scale) for y, v in path.items()} if scale != 1.0 else path
