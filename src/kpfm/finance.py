"""Cost of capital, annualised costs, fuel costs and allowance prices.

`bundle` is one entry of assumptions["bundles"], or None for current rules without a policy bundle.
"""

from __future__ import annotations

from .assumptions import interpolate

VRE = ("solar", "wind", "offshore")


def annuity(rate: float, years: int) -> float:
    return 1.0 / years if abs(rate) < 1e-12 else rate / (1 - (1 + rate) ** -years)


def capex_at(spec, year: int) -> float:
    return interpolate(spec, year) if isinstance(spec, dict) else float(spec)


# ------------------------------------------------------------------ cost of capital
def wacc_rps(a: dict) -> float:
    """Average cost of capital of new solar and wind under current rules: a share holds fixed-price contracts."""
    f = a["financing"]
    s = f["rps_contract_share"]
    return s * (f["wacc_re_cfd"] + f["rps_contract_premium"]) + (1 - s) * f["wacc_re_current_rules"]


def wacc_investor(a: dict, bundle: dict | None) -> float:
    """Cost of capital the investor sees. This drives what gets built."""
    f = a["financing"]
    if not bundle:
        return wacc_rps(a)
    w = f["wacc_re_cfd"] if bundle["contract"] else wacc_rps(a)
    if bundle["foreign_capital"]:
        w -= f["foreign_capital_wacc_cut"]
    if bundle["guarantee"]:
        w -= f["guarantee_wacc_cut"]
    if bundle["policy_loan"]:
        w -= f["policy_loan_wacc_cut"]
    if bundle["interest_subsidy"]:
        w -= f["interest_subsidy_pp"] * f["debt_share"]
    return w


def wacc_social(a: dict, bundle: dict | None) -> float:
    """Cost of capital used for cost to society.

    Contracts reduce risk, which counts as a real saving. Subsidies, policy loans, guarantees and
    foreign capital move cost to someone else and do not count.
    """
    f = a["financing"]
    current = wacc_rps(a)
    if not (bundle and bundle["contract"]):
        return current
    return f["wacc_re_cfd"] + f["cfd_risk_transfer_share"] * (current - f["wacc_re_cfd"])


# ------------------------------------------------------------------ annualised cost, KRW per MW and year
def generator_cost(a: dict, tech: str, year: int, wacc: float) -> float:
    t = a["tech"][tech]
    return capex_at(t["capex"], year) * 1000 * (annuity(wacc, t["life"]) + t["fom"])


def battery_capex_kw(a: dict, year: int) -> float:
    b = a["tech"]["battery"]
    return capex_at(b["capex_power"], year) + b["max_hours"] * capex_at(b["capex_energy_kwh"], year)


def battery_cost(a: dict, year: int, wacc: float) -> float:
    b = a["tech"]["battery"]
    return battery_capex_kw(a, year) * 1000 * (annuity(wacc, b["life"]) + b["fom"])


def lcoe(a: dict, tech: str, year: int, wacc: float) -> float:
    """KRW/kWh at the average capacity factor."""
    return generator_cost(a, tech, year, wacc) / (a["supply"]["capacity_factor"][tech] * 8760) / 1000


# ------------------------------------------------------------------ fuel, KRW per MWh of electricity
def running_costs(a: dict) -> dict:
    f, t = a["fuel"], a["tech"]
    return {
        "nuclear": f["nuclear_krw_mwh"] + t["nuclear"]["vom"],
        "coal": f["coal_usd_t"] / f["coal_mmbtu_per_t"] * f["fx_krw_usd"] * t["coal"]["heat_rate"] + t["coal"]["vom"],
        "lng": f["lng_usd_mmbtu"] * f["fx_krw_usd"] * t["lng"]["heat_rate"] + t["lng"]["vom"],
        "other_re": t["other_re"]["vom"],
        "new_energy": t["new_energy"]["vom"],
    }


# ------------------------------------------------------------------ emission allowances
def carbon_price(a: dict, bundle: dict | None, year: int, path: dict | None = None) -> float:
    """Allowance price in dispatch, KRW/t. `path` is the common carbon price; reform bundles add a floor."""
    e = a["emissions"]
    price = float(path[year]) if path else float(e["price_current_krw_t"])
    if bundle and bundle["ets_reform"]:
        floor = interpolate(e["price_reform_krw_t"], year)
        price = max(price, floor) if path else floor
    return price


def auction_share(a: dict, bundle: dict | None, year: int) -> float:
    """Share of power-sector allowances that is auctioned."""
    e = a["emissions"]
    s0, s1 = e["auction_share_2026"], e["auction_share_2030"]
    share = s0 + (s1 - s0) * (min(max(year, 2026), 2030) - 2026) / 4
    if bundle and bundle["ets_reform"]:
        share = max(share, interpolate(e["auction_share_reform"], max(year, 2027)))
    return share


# ------------------------------------------------------------------ grid expansion
def grid_rate(a: dict, bundle: dict | None) -> float:
    g = a["grid"]
    shift = a["financing"]["wacc_thermal"] - g["rate_kepco"]
    return (g["rate_public"] if bundle and bundle["public_grid"] else g["rate_kepco"]) + shift


def grid_tier_cost(a: dict, tier: str, bundle: dict | None) -> float:
    """KRW per MW and year."""
    g = a["grid"]
    return g["tiers"][tier]["cost_krw_per_gw"] / 1000 * annuity(grid_rate(a, bundle), g["asset_life"])


def present_value(series: dict, rate: float, base_year: int = 2026) -> float:
    return sum(v / (1 + rate) ** (y - base_year) for y, v in series.items())
