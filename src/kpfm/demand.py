"""New large loads (semiconductor clusters and data centres) and the demand cases D0-D3.

D0  announced schedule and sites, no flexibility
D1  half of the load arrives two years later
D2  25% of data-centre load can shift within the day
D3  D1 + D2 + half of the capital-area data-centre load moves to provinces with grid headroom
"""

from __future__ import annotations

SEGMENTS = ("semiconductor", "datacentre")
FLEXIBILITY = {"D0": "none", "D1": "none", "D2": "high", "D3": "high"}
PHASED = ("D1", "D3")


def _announced_gw(a: dict, segment: str, year: int, realisation: str) -> float:
    n, s = a["new_load"], a["new_load"][segment]
    ramp = min(1.0, max(0.0, (year - s["start_year"]) / (n["ramp_end_year"] - s["start_year"])))
    return s["gw_2040"] * ramp * n["realisation"][realisation]


def peak_gw(a: dict, segment: str, year: int, realisation: str = "mid", case: str = "D0") -> float:
    if case not in PHASED:
        return _announced_gw(a, segment, year, realisation)
    n = a["new_load"]
    return (1 - n["phased_share"]) * _announced_gw(a, segment, year, realisation) + n["phased_share"] * _announced_gw(
        a, segment, year - n["phased_delay_years"], realisation
    )


def province_shares(a: dict, segment: str, case: str = "D0") -> dict:
    shares = a["new_load"][segment]["province_share"]
    if segment != "datacentre" or case != "D3":
        return dict(shares)
    n = a["new_load"]
    origin, stay = n["relocation_origin"], 1 - n["relocated_share"]
    moved = sum(shares.get(p, 0.0) for p in origin) * n["relocated_share"]
    out = {p: v * stay if p in origin else v for p, v in shares.items()}
    for p, w in n["relocation_target"].items():
        out[p] = out.get(p, 0.0) + moved * w
    return out


def by_province(a: dict, year: int, realisation: str = "mid", case: str = "D0") -> dict:
    """{province: average load, peak load and average data-centre load, GW}."""
    out: dict = {}
    for seg in SEGMENTS:
        peak = peak_gw(a, seg, year, realisation, case)
        lf = a["new_load"][seg]["load_factor"]
        for p, share in province_shares(a, seg, case).items():
            o = out.setdefault(p, {"avg_gw": 0.0, "peak_gw": 0.0, "dc_avg_gw": 0.0})
            o["avg_gw"] += peak * lf * share
            o["peak_gw"] += peak * share
            if seg == "datacentre":
                o["dc_avg_gw"] += peak * lf * share
    return out


def total_twh(a: dict, year: int, realisation: str = "mid", case: str = "D0") -> float:
    return sum(peak_gw(a, s, year, realisation, case) * a["new_load"][s]["load_factor"] * 8.76 for s in SEGMENTS)


def flexible_share(a: dict, case: str) -> float:
    return a["new_load"]["flexible_share"][FLEXIBILITY[case]]
