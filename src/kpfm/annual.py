"""Snapshot results (2027, 2030, 2035) to yearly series."""

from __future__ import annotations

from .assumptions import interpolate, ledger_years
from .settlement import SOURCE_OF


def built_gw(r: dict, tech: str) -> float:
    return sum(v for k, v in r["built_mw"].items() if k.endswith(f" {tech}_new")) / 1000


METRICS = {
    # cost to be recovered from the power purchase: running cost, new plants at investor cost, unserved energy
    "supply_cost_bn": lambda r: r["running_cost_bn"] + r["investment_cost_bn"]["investor"] + r["unserved_cost_bn"],
    "battery_cost_bn": lambda r: r["investment_cost_bn"]["battery"],
    "allowance_cost_bn": lambda r: r["allowance_cost_bn"],
    "co2_mt": lambda r: r["co2_mt"],
    "grid_capex_krw": lambda r: r["grid"]["capex_krw"],
    **{f"new_{t}_gw": (lambda r, t=t: built_gw(r, t)) for t in ("solar", "wind", "offshore", "battery")},
    **{f"gen_{c}": (lambda r, c=c: r["generation_twh"].get(c, 0.0)) for c in SOURCE_OF},
}


def series(a: dict, result: dict[int, dict]) -> dict[str, dict[int, float]]:
    """{metric: {year: value}} for the ledger years. 2026 takes the 2027 value."""
    years = ledger_years(a)
    out = {}
    for name, metric in METRICS.items():
        points = {y: metric(r) for y, r in result.items()}
        out[name] = {y: interpolate(points, y) for y in years}
    return out


def total(result: dict[int, dict], metric, years=range(2027, 2036)) -> float:
    """Sum over 2027-2035 of a per-snapshot metric, interpolated in between."""
    points = {y: metric(r) for y, r in result.items()}
    return sum(interpolate(points, y) for y in years)
