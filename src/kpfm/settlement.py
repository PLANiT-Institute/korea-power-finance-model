"""KEPCO as single buyer: wholesale price (SMP) and purchase cost from generation.

SMP follows the LNG fuel cost with the slope fitted to 2021-2025 and falls with the solar and wind share.
Unit prices by source move with the SMP from their 2025 level (fitted slopes, not below zero).
"""

from __future__ import annotations

import numpy as np

from .assumptions import interpolate, ledger_years

SOURCE_OF = {
    "nuclear": "nuclear",
    "coal": "coal",
    "lng": "lng",
    "solar": "renewable",
    "wind": "renewable",
    "offshore": "renewable",
    "other_re": "renewable",
    "new_energy": "other",
}
WITH_TREND = ("nuclear", "coal")  # settlement-coefficient changes in 2021-25 are absorbed by a yearly trend


def lng_cost_krw_kwh(a: dict, usd_mmbtu: float, fx: float) -> float:
    return usd_mmbtu * fx * a["tech"]["lng"]["heat_rate"] / 1000


def calibrate(a: dict) -> dict:
    s = a["settlement"]
    smp = np.array(s["smp_krw_kwh"])
    n = len(smp)
    lng = lng_cost_krw_kwh(a, np.array(s["lng_import_usd_mmbtu"]), np.array(s["fx_krw_usd"]))
    slope_smp = float(np.linalg.lstsq(np.c_[np.ones(n), lng], smp, rcond=None)[0][1])
    trend = np.arange(n) - (n - 1)
    unit, slope, fit = {}, {}, {}
    for c, volume in s["volume_gwh"].items():
        price = np.array(s["cost_eok"][c]) * 100 / np.array(volume)
        x = np.c_[np.ones(n), smp, trend] if c in WITH_TREND else np.c_[np.ones(n), smp]
        fit[c] = [float(v) for v in np.linalg.lstsq(x, price, rcond=None)[0]]
        unit[c], slope[c] = float(price[-1]), max(0.0, fit[c][1])
    purchases_2023 = sum(v[s["history_years"].index(2023)] for v in s["volume_gwh"].values())
    return {
        "smp_slope": slope_smp,
        "smp_2025": float(smp[-1]),
        "lng_2025": float(lng[-1]),
        "unit_2025": unit,
        "slope": slope,
        "fit": fit,
        "purchase_ratio": purchases_2023 / a["demand"]["reference_generation_2023_gwh"],
    }


def history_check(a: dict) -> list[dict]:
    """Purchase cost 2021-2025 from the fitted prices against the reported cost."""
    cal, s = calibrate(a), a["settlement"]
    rows = []
    for i, year in enumerate(s["history_years"]):
        model = float(s["adjustment_eok"][i])
        for c, volume in s["volume_gwh"].items():
            f = cal["fit"][c]
            price = f[0] + f[1] * s["smp_krw_kwh"][i] + (f[2] * (i - 4) if len(f) > 2 else 0.0)
            model += volume[i] * price / 100
        actual = a["kepco"]["purchase_total_eok"][i]
        rows.append({"year": year, "reported_eok": actual, "model_eok": model, "error": model / actual - 1})
    return rows


def settle(a: dict, series: dict, cal: dict) -> dict[int, dict]:
    """Yearly SMP, unit prices and purchase cost for annual `series` (see annual.py)."""
    s = a["settlement"]
    lng = lng_cost_krw_kwh(a, a["fuel"]["lng_usd_mmbtu"], a["fuel"]["fx_krw_usd"])
    base_2025 = interpolate(a["demand"]["base_generation_twh"], 2025)
    out = {}
    for y in ledger_years(a):
        gen = {c: series[f"gen_{c}"][y] for c in SOURCE_OF}
        total = sum(gen.values())
        vre_share = (gen["solar"] + gen["wind"] + gen["offshore"]) / total
        smp = cal["smp_2025"] + cal["smp_slope"] * (lng - cal["lng_2025"])
        smp *= 1 + s["vre_smp_elasticity"] * (vre_share - s["vre_share_2025"])
        unit = {c: p + cal["slope"][c] * (smp - cal["smp_2025"]) for c, p in cal["unit_2025"].items()}
        purchase = sum(twh * cal["purchase_ratio"] * unit[SOURCE_OF[c]] * 10 for c, twh in gen.items())
        purchase += s["adjustment_eok"][-1] * total / base_2025
        purchase += series["battery_cost_bn"][y] * 10  # new batteries are paid under capacity contracts
        out[y] = {"smp": smp, "unit": unit, "purchase_eok": purchase}
    return out
