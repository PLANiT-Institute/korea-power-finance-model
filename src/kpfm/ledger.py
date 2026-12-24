"""Yearly ledgers 2026-2035: KEPCO, government, policy bank, electricity users.

KEPCO buys power on a cost-recovery basis. Its purchase cost is the settled cost of the reference run (REF, no new
loads, current rules) plus the extra cost of the scenario. When cash falls short KEPCO issues bonds, and part of
the shortfall is passed into next year's tariff. There is no feedback from tariffs to demand or to the wider economy.

Money is in "eok" (100 million KRW, constant 2025 prices). New plants supported by a bundle are those built on top
of S1 (new loads under current rules).
"""

from __future__ import annotations

from dataclasses import dataclass

from . import annual, demand, finance, settlement
from .assumptions import interpolate, ledger_years

TECHS = ("solar", "wind", "offshore")


def new_load_grid_eok(a: dict, year: int) -> float:
    """Transmission built for the new loads."""
    total = 0.0
    for p in a["grid"]["new_load_projects"]:
        if "capex_by_year_eok" in p:
            total += p["capex_by_year_eok"].get(year, 0.0)
        elif p["first_year"] <= year <= p["last_year"]:
            total += p["capex_total_eok"] / (p["last_year"] - p["first_year"] + 1)
    return total


def grid_investment_eok(a: dict, series: dict) -> dict[int, float]:
    """Yearly spending on hosting expansion. The 2027 total is built half in 2026 and half in 2027."""
    years = ledger_years(a)
    total = {y: series["grid_capex_krw"][y] / 1e8 for y in years}
    total[years[0]] = total[years[1]] * 0.5
    out, done = {}, 0.0
    for y in years:
        out[y] = max(0.0, total[y] - done)
        done = max(done, total[y])
    return out


def loan_rate(a: dict, bundle: dict | None) -> float:
    f = a["financing"]
    rate = f["loan_rate_current"]
    if not bundle:
        return rate
    if bundle["interest_subsidy"]:
        rate -= f["interest_subsidy_pp"]
    if bundle["policy_loan"]:
        rate -= f["policy_loan_rate_cut"]
    if bundle["guarantee"]:
        rate -= f["guarantee_rate_cut"]
    if bundle["contract"]:
        rate -= f["cfd_loan_rate_cut"]
    return rate


def project_support(a: dict, bundle: dict, run: dict, s1: dict, settled: dict) -> dict[int, dict]:
    """Investment, grant and debt of supported solar and wind by year.

    The grant share is the smallest that meets the lenders' debt-service coverage and a zero net present value at
    the investor's cost of capital, up to a maximum. It is zero in bundles without grants.
    """
    f = a["financing"]
    wacc, rate = finance.wacc_investor(a, bundle), loan_rate(a, bundle)
    before = dict.fromkeys(TECHS, 0.0)
    out = {}
    for y in ledger_years(a):
        row = {"capex": 0.0, "grant": 0.0, "debt": 0.0}
        for t in TECHS:
            extra = run[f"new_{t}_gw"][y] - s1[f"new_{t}_gw"][y]
            added, before[t] = max(0.0, extra - before[t]), extra
            if added <= 0:
                continue
            tech = a["tech"][t]
            capex_kw = finance.capex_at(tech["capex"], y)
            if bundle["contract"]:
                price = finance.lcoe(a, t, y, wacc)
            else:
                price = settled[y]["unit"]["renewable"] * f["capture_factor"][t]
            cash_flow = a["supply"]["capacity_factor"][t] * 8760 * price - tech["fom"] * capex_kw
            debt_service = f["debt_share"] * capex_kw * finance.annuity(rate, f["loan_tenor"])
            need_dscr = 1 - cash_flow / (f["dscr_target"] * debt_service)
            need_npv = 1 - cash_flow / finance.annuity(wacc, tech["life"]) / capex_kw
            limit = f["max_grant_share"] if bundle["grant"] else 0.0
            share = min(max(0.0, need_dscr, need_npv), limit)
            capex = added * 1e6 * capex_kw / 1e8
            row["capex"] += capex
            row["grant"] += share * capex
            row["debt"] += f["debt_share"] * capex * (1 - share)
        out[y] = row
    return out


def auction_revenue(a: dict, bundle: dict | None, series: dict, year: int, price_2027: float) -> float:
    """Auction revenue in eok. 2026 uses 2027 dispatch, so its allowance cost is put back to the current price."""
    share = finance.auction_share(a, bundle if year > 2026 else None, year)
    revenue = series["allowance_cost_bn"][year] * share * 10
    if year == 2026:
        revenue *= a["emissions"]["price_current_krw_t"] / price_2027
    return revenue


@dataclass
class Books:
    """KEPCO balances carried from year to year."""

    bonds: float
    cash: float
    reserves: float
    tariff: float
    depreciation: float


def run(
    a: dict,
    bundle: dict | None,
    scenario: dict,
    reference: dict,
    s1: dict,
    *,
    carbon_path: dict | None = None,
    new_load: bool = True,
    pass_through: str = "mid",
    realisation: str = "mid",
) -> dict:
    """Ledgers of one scenario. `scenario`, `reference` and `s1` are results by snapshot year."""
    f, k, tar, bank = a["financing"], a["kepco"], a["tariff"], a["policy_bank"]
    years = ledger_years(a)
    x, ref, base = (annual.series(a, r) for r in (scenario, reference, s1))
    cal = settlement.calibrate(a)
    settled, settled_ref = settlement.settle(a, x, cal), settlement.settle(a, ref, cal)
    support = project_support(a, bundle, x, base, settled) if bundle else None
    grid = grid_investment_eok(a, x) if bundle else dict.fromkeys(years, 0.0)
    load_twh = {y: demand.total_twh(a, y, realisation) if new_load else 0.0 for y in years}
    scale_2026 = load_twh[2026] / load_twh[2027] if load_twh[2027] else 0.0
    price_2027 = finance.carbon_price(a, bundle, 2027, carbon_path)
    current = a["emissions"]["price_current_krw_t"]
    compat = a["emissions"]["reproduce_2026_allowance_issues"]

    sales_2025 = k["sales_gwh"][-1] / 1000
    other_revenue = k["revenue_total_eok"][-1] - k["electricity_sales_eok"][-1]
    opex_2025 = k["other_cogs_eok"][-1] + k["sga_eok"][-1] - k["noncash_2025_eok"]
    tariff_2025 = k["avg_tariff_krw_kwh"][-1]
    b = Books(k["bonds_end_eok"][-1], k["cash_end_eok"][-1], k["reserves_eok"][-1], tariff_2025, k["noncash_2025_eok"])
    bank_equity = bank["equity_eok"]
    grants = contributions = policy_loans = 0.0
    subsidised: list[list[float]] = []  # [balance, years left] of debt with interest support
    cpi_before = 0.0
    rows, flows = [], []

    for y in years:
        base_sales = sales_2025 * interpolate(a["demand"]["base_generation_twh"], y)
        base_sales /= interpolate(a["demand"]["base_generation_twh"], 2025)
        sales = base_sales + load_twh[y]
        cost_reflective = bool(bundle and bundle["cost_reflective_tariff"])
        psi = tar["pass_through_cost_reflective"] if cost_reflective else tar["pass_through"][pass_through]
        if cpi_before > tar["cpi_threshold"] and not cost_reflective:
            psi *= tar["cpi_damping"]

        # emission allowances
        auction = auction_revenue(a, bundle, x, y, price_2027)
        auction_ref = auction_revenue(a, None, ref, y, current)
        if compat and y == 2026 and carbon_path:  # docs/known_issues.md, KI-1 and KI-2
            auction_ref *= current / price_2027
            auction = 0.0 if bundle["ets_reform"] else auction

        # support for new solar and wind
        grant = new_debt = 0.0
        if support:
            grant, new_debt = support[y]["grant"], support[y]["debt"]
            grants += grant * finance.annuity(finance.wacc_investor(a, bundle), f["grant_annuity_years"])

        # KEPCO: costs and revenue
        extra_cost = (x["supply_cost_bn"][y] - ref["supply_cost_bn"][y]) * 10 * (scale_2026 if y == 2026 else 1.0)
        purchase = settled_ref[y]["purchase_eok"] + extra_cost + auction - auction_ref - grants
        bill_base = base_sales * b.tariff * 10
        bill_new = load_twh[y] * b.tariff * a["settlement"]["industrial_premium"] * 10
        user_grid = new_load_grid_eok(a, y) if new_load else 0.0  # paid by the new users under every bundle
        public_grid = grid[y] if bundle and bundle["public_grid"] else 0.0
        capex = k["base_capex_eok"] + user_grid + grid[y]
        opex = opex_2025 * sales / sales_2025 + k["opex_adjustment_eok"]
        b.depreciation += (capex - k["noncash_2025_eok"]) / a["grid"]["asset_life"]
        contributions += user_grid + public_grid
        deferred = contributions / a["grid"]["asset_life"]
        interest = (k["bond_rate"] + k["bond_spread"]) * b.bonds
        net_income = bill_base + bill_new + other_revenue - purchase - opex - b.depreciation + deferred - interest
        net_income += k["dividends_received_eok"] + k["interest_received_eok"]
        net_income -= k["tax_rate"] * max(0.0, net_income)

        # KEPCO: cash, bonds and the legal bond limit
        free_cash = net_income + b.depreciation - deferred - capex + user_grid + public_grid
        redeemed = b.bonds / k["bond_maturity_years"]
        cash = b.cash + free_cash - redeemed
        issued = max(0.0, k["min_cash_eok"] - cash)
        b.bonds += issued - redeemed
        b.cash = cash + issued
        b.reserves += net_income
        multiple = k["bond_limit_multiple"][max(m for m in k["bond_limit_multiple"] if m <= y)]
        limit = multiple * (k["capital_eok"] + b.reserves)

        # policy bank
        bank_equity += bank["other_profit_eok"] + bank["kepco_stake"] * net_income
        recapitalisation = max(0.0, bank["capital_ratio_floor"] * bank["risk_weighted_assets_eok"] - bank_equity)
        bank_equity += recapitalisation
        concession = guarantee_loss = 0.0
        if bundle and bundle["policy_loan"]:
            policy_loans = policy_loans * (1 - 1 / f["loan_tenor"]) + new_debt
            concession = policy_loans * f["policy_loan_rate_cut"]
        if bundle and bundle["guarantee"]:
            guarantee_loss = f["guarantee_share"] * new_debt * f["guarantee_expected_loss"]

        # government
        if bundle and bundle["interest_subsidy"] and new_debt > 0:
            subsidised.append([new_debt, f["loan_tenor"]])
        interest_support = sum(balance for balance, _ in subsidised) * f["interest_subsidy_pp"]
        for loan in subsidised:
            loan[0] -= loan[0] / max(1, loan[1])
            loan[1] -= 1
        rebate = 0.0
        if cost_reflective:
            rise = max(0.0, b.tariff - tariff_2025)
            rebate = tar["rebate_rate"] * rise * tar["rebate_sales_share"] * base_sales * 10
        spending = public_grid + grant + interest_support + recapitalisation + rebate

        rows.append(
            {
                "year": y,
                "tariff_krw_kwh": b.tariff,
                "pass_through": psi,
                "sales_twh": sales,
                "smp_krw_kwh": settled[y]["smp"],
                "gov_spending": spending,
                "auction_revenue": auction,
                "gov_net_spending": spending - auction,
                "gov_grid": public_grid,
                "gov_grant": grant,
                "gov_interest_support": interest_support,
                "gov_rebate": rebate,
                "gov_bank_capital": recapitalisation,
                "policy_bank_cost": concession + guarantee_loss,
                "kepco_grid_investment": grid[y] - public_grid,
                "kepco_purchase": purchase,
                "kepco_capex": capex,
                "kepco_net_income": net_income,
                "kepco_free_cash": free_cash,
                "kepco_bonds_issued": issued,
                "kepco_bonds_redeemed": redeemed,
                "kepco_bonds": b.bonds,
                "kepco_cash": b.cash,
                "kepco_reserves": b.reserves,
                "kepco_bond_limit": limit,
                "kepco_over_limit": max(0.0, b.bonds - limit),
                "consumer_bill": bill_base - rebate,
                "new_user_bill": bill_new + user_grid,
            }
        )
        for name, payer, payee, amount in (
            ("electricity bills", "consumers", "kepco", bill_base),
            ("electricity bills", "new_users", "kepco", bill_new),
            ("grid for new loads", "new_users", "kepco", user_grid),
            ("power purchase", "kepco", "generators", purchase),
            ("grid support", "government", "kepco", public_grid),
            ("investment grant", "government", "generators", grant),
            ("interest support", "government", "generators", interest_support),
            ("bank capital", "government", "policy_bank", recapitalisation),
            ("tariff rebate", "government", "consumers", rebate),
            ("allowance auction", "generators", "government", auction),
            ("loan concession", "policy_bank", "generators", concession),
            ("guarantee losses", "policy_bank", "generators", guarantee_loss),
            ("net bond issue", "bondholders", "kepco", issued - redeemed),
            ("bond interest", "kepco", "bondholders", interest),
        ):
            flows.append({"year": y, "flow": name, "payer": payer, "payee": payee, "amount": float(amount)})

        # tariff of next year
        cap = tar["annual_change_limit_krw_kwh"]
        change = max(-cap, min(psi * -free_cash / (sales * 10), cap))
        cpi_before = change / b.tariff * tar["cpi_weight"] * tar["cpi_multiplier"]
        b.tariff += change
    return {"rows": rows, "flows": flows}


def calibrate_kepco(a: dict, reference: dict, tolerance_eok: float = 1.0) -> dict:
    """Operating-cost adjustment and base investment that bring the REF ledger to the 2027 targets."""
    target = a["kepco"]["target_2027_eok"]
    a = {**a, "kepco": dict(a["kepco"])}

    def in_2027() -> tuple[float, float]:
        rows = run(a, None, reference, reference, reference, new_load=False)["rows"]
        r = next(r for r in rows if r["year"] == 2027)
        return r["kepco_reserves"] + a["kepco"]["capital_eok"], r["kepco_bonds"]

    def bisect(key: str, low: float, high: float, too_low) -> None:
        for _ in range(50):
            a["kepco"][key] = (low + high) / 2
            low, high = (a["kepco"][key], high) if too_low() else (low, a["kepco"][key])

    for _ in range(12):
        bisect("opex_adjustment_eok", -2e5, 3e5, lambda: in_2027()[0] > target["capital_and_reserves"])
        bisect("base_capex_eok", 0.0, 4e5, lambda: in_2027()[1] < target["bonds"])
        equity, bonds = in_2027()
        if max(abs(equity - target["capital_and_reserves"]), abs(bonds - target["bonds"])) < tolerance_eok:
            break
    return {key: a["kepco"][key] for key in ("opex_adjustment_eok", "base_capex_eok")} | {
        "capital_and_reserves_2027": equity,
        "bonds_2027": bonds,
    }
