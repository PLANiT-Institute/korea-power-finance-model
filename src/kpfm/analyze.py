"""Result tables from stored runs. Nothing is solved here.

runs.csv            solved results by run and year
comparison.csv      one row per run: emissions, new capacity, costs, difference to the comparison run
wacc_by_tech.csv    cost of capital, annualised cost and generation cost by bundle (inputs, not model results)
carbon_path.csv     how the common carbon price is formed
grid.csv            hosting limits, use and expansion by region and year
ledger.csv          yearly ledgers in trillion KRW; ledger_summary.csv: totals and present values
ledger_flows.csv    who pays whom, by year

Costs are sums over 2027-2035 with linear interpolation between solved years, undiscounted unless the column says
"pv". "Trillion" columns (trn) are trillion KRW.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from . import annual, assumptions, finance, ledger, paths, runner, scenarios

YEARS = range(2027, 2036)
TECHS = ("solar", "wind", "offshore", "battery", "lng")


def _solved() -> list[str]:
    return [r for r, s in scenarios.all_scenarios().items() if runner.file_of(s["dispatch_from"] or r).exists()]


def _cost(r: dict, basis: str) -> float:
    """Billion KRW per year. Allowance payments are transfers and are left out."""
    return r["running_cost_bn"] + r["unserved_cost_bn"] + r["investment_cost_bn"][basis] + r["grid"]["annual_cost_bn"]


def _pct(rate: float) -> str:
    return f"{rate * 100:.1f}pct"


def comparison_row(rid: str) -> dict:
    s = scenarios.all_scenarios()[rid]
    a = scenarios.apply(s, assumptions.load())
    obj = runner.read(rid)
    res, last = obj["years"], obj["years"][2035]
    grid_mw = {t: sum(row.get(f"{t}_mw", 0.0) for row in last["grid"]["rows"]) for t in ("t0", "t1", "t2", "offshore")}
    row = {
        "run": rid,
        "group": s["group"],
        "bundle": s["bundle"] or "none",
        "demand_case": s["demand_case"],
        "days": s["days"],
        "compare_to": s["compare_to"],
    }
    for y, r in res.items():
        row[f"carbon_price_{y}_krw_t"] = None if s["capped"] else r["carbon_price_krw_t"]
    for y, r in res.items():
        row[f"cap_shadow_price_{y}_krw_t"] = r["cap_shadow_price_krw_t"]
    for y, r in res.items():
        row[f"co2_{y}_mt"] = r["co2_mt"]
    social = {y: _cost(r, "social") for y, r in res.items()}
    emission_value = {y: 0.0 for y in YEARS}
    if s["carbon_path"]:  # emissions valued at the carbon price, interpolating price and emissions separately
        price = {y: r["carbon_price_krw_t"] for y, r in res.items()}
        co2 = {y: r["co2_mt"] for y, r in res.items()}
        emission_value = {y: assumptions.interpolate(price, y) * assumptions.interpolate(co2, y) / 1e6 for y in YEARS}
    social_trn = {y: assumptions.interpolate(social, y) / 1000 for y in YEARS}
    row |= {
        "co2_2027_2035_mt": annual.total(res, lambda r: r["co2_mt"]),
        "coal_2035_twh": last["generation_twh"].get("coal", 0.0),
        "lng_2035_twh": last["generation_twh"].get("lng", 0.0),
        "cost_social_trn": sum(social_trn.values()),
        "cost_common_trn": annual.total(res, lambda r: _cost(r, "common")) / 1000,
        "cost_investor_trn": annual.total(res, lambda r: _cost(r, "investor")) / 1000,
        "cost_grid_trn": annual.total(res, lambda r: r["grid"]["annual_cost_bn"]) / 1000,
    }
    if s["carbon_path"]:
        row["emission_value_trn"] = sum(emission_value.values())
        row["cost_with_emissions_trn"] = row["cost_social_trn"] + row["emission_value_trn"]
        row["cost_investor_with_emissions_trn"] = row["cost_investor_trn"] + row["emission_value_trn"]
    d = a["discounting"]
    for rate in d["rates"]:
        row[f"cost_social_pv_{_pct(rate)}_trn"] = finance.present_value(social_trn, rate, d["base_year"])
        if s["carbon_path"]:
            both = {y: social_trn[y] + emission_value[y] for y in YEARS}
            row[f"cost_with_emissions_pv_{_pct(rate)}_trn"] = finance.present_value(both, rate, d["base_year"])
    row |= {f"new_{t}_2035_gw": annual.built_gw(last, t) for t in TECHS}
    row |= {
        "grid_onshore_2035_gw": (grid_mw["t0"] + grid_mw["t1"] + grid_mw["t2"]) / 1000,
        "grid_offshore_2035_gw": grid_mw["offshore"] / 1000,
        "grid_cost_2035_trn_per_year": last["grid"]["annual_cost_bn"] / 1000,
        "curtailed_2035_twh": last["curtailed_twh"],
        "allowance_cost_2035_trn": last["allowance_cost_bn"] / 1000,
        "price_2035_krw_kwh": last["price_krw_kwh"],
        "unserved_twh": sum(r["unserved_twh"] for r in res.values()),
        "wacc_re_investor": finance.wacc_investor(a, a["bundles"][s["bundle"]] if s["bundle"] else None),
        "status": " / ".join(r["status"] for r in res.values()),
    }
    return row


def runs_table(ids: list[str]) -> pd.DataFrame:
    rows = []
    for rid in ids:
        if scenarios.all_scenarios()[rid]["dispatch_from"]:
            continue
        for y, r in runner.read(rid)["years"].items():
            row = {"run": rid, "year": y, "objective_krw": r["objective_krw"], "co2_mt": r["co2_mt"]}
            row |= {f"{c}_twh": r["generation_twh"].get(c, 0.0) for c in annual.SOURCE_OF}
            row |= {f"new_{t}_mw": annual.built_gw(r, t) * 1000 for t in TECHS}
            row["running_cost_bn"] = r["running_cost_bn"]
            row["investor_cost_bn"] = r["investment_cost_bn"]["investor"]
            row["grid_cost_bn"] = r["grid"]["annual_cost_bn"]
            rows.append(row)
    return pd.DataFrame(rows)


def comparison(ids: list[str]) -> pd.DataFrame:
    rows = {rid: comparison_row(rid) for rid in ids}
    every = scenarios.all_scenarios()
    s1 = {r["demand_case"]: r for rid, r in rows.items() if rid.startswith("S1")}
    for r in rows.values():
        ref = rows.get(r["compare_to"])
        same_settings = r["days"] == every["S1"]["days"] and not every[r["run"]]["wacc_shock"]
        if r["demand_case"] in s1 and same_settings:
            r["diff_S1_cost_common_trn"] = r["cost_common_trn"] - s1[r["demand_case"]]["cost_common_trn"]
        if not ref:
            continue
        r["diff_co2_2035_mt"] = r["co2_2035_mt"] - ref["co2_2035_mt"]
        r["diff_co2_2027_2035_mt"] = r["co2_2027_2035_mt"] - ref["co2_2027_2035_mt"]
        for c in [c for c in r if c.startswith("cost_") and c in ref and not c.startswith("cost_grid")]:
            r[f"diff_{c}"] = r[c] - ref[c]
        saved = -r["diff_co2_2027_2035_mt"]
        r["cost_per_extra_tonne_krw"] = r["diff_cost_social_trn"] / saved * 1e6 if saved > 0.5 else None
    return pd.DataFrame(rows.values())


def wacc_by_tech() -> pd.DataFrame:
    a = assumptions.load()
    rows = []
    for name, bundle in [("none", None), *a["bundles"].items()]:
        investor = finance.wacc_investor(a, bundle)
        row = {"bundle": name, "wacc_re_investor": investor, "wacc_re_social": finance.wacc_social(a, bundle)}
        for t in finance.VRE:
            row[f"{t}_cost_2035_krw_per_kw_year"] = finance.generator_cost(a, t, 2035, investor) / 1000
            row[f"{t}_lcoe_2035_krw_kwh"] = finance.lcoe(a, t, 2035, investor)
        row["wacc_battery"] = a["financing"]["wacc_storage"]
        row["wacc_lng"] = a["financing"]["wacc_thermal"]
        row["grid_rate"] = finance.grid_rate(a, bundle)
        row["grid_t1_cost_bn_per_gw_year"] = finance.grid_tier_cost(a, "t1", bundle) * 1000 / 1e9
        rows.append(row)
    return pd.DataFrame(rows)


def carbon_path(source: str = "K0_cap") -> pd.DataFrame:
    a = assumptions.load()
    current = a["emissions"]["price_current_krw_t"]
    rows = []
    for y, r in runner.read(source)["years"].items():
        shadow = r["cap_shadow_price_krw_t"]
        rows.append(
            {
                "year": y,
                "cap_shadow_price_krw_t": shadow,
                "current_price_krw_t": current,
                "common_carbon_price_krw_t": round(shadow + current),
                "reform_floor_krw_t": finance.carbon_price(a, a["bundles"]["K6"], y),
            }
        )
    return pd.DataFrame(rows)


def grid_table(ids: list[str]) -> pd.DataFrame:
    rows = []
    for rid in ids:
        for y, r in runner.read(rid)["years"].items():
            rows += [{"run": rid, "year": y, "rate": r["grid"]["rate"], **z} for z in r["grid"]["rows"]]
    return pd.DataFrame(rows)


def ledger_of(rid: str, a: dict | None = None) -> dict:
    s = scenarios.all_scenarios()[rid]
    a = scenarios.apply(s, a or assumptions.load())
    obj = runner.read(rid)
    return ledger.run(
        a,
        a["bundles"][s["bundle"]],
        obj["years"],
        runner.read("REF")["years"],
        runner.read("S1")["years"],
        carbon_path=obj["carbon_path"],
    )


MONEY = ("gov_", "auction_", "policy_bank_", "kepco_", "consumer_", "new_user_")


def ledgers(ids: list[str]) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    tables, flows = [], []
    for rid in ids:
        out = ledger_of(rid)
        tables.append(pd.DataFrame(out["rows"]).assign(run=rid))
        flows.append(pd.DataFrame(out["flows"]).assign(run=rid))
    table = pd.concat(tables, ignore_index=True)
    money = [c for c in table if c.startswith(MONEY)]
    table[money] /= 1e4
    table = table[["run", *[c for c in table if c != "run"]]].rename(columns={c: f"{c}_trn" for c in money})
    flow = pd.concat(flows, ignore_index=True)
    flow["amount_trn"] = flow.pop("amount") / 1e4
    return table, ledger_summary(table), flow[["run", "year", "flow", "payer", "payee", "amount_trn"]]


SUMMED = (
    "gov_net_spending",
    "gov_spending",
    "auction_revenue",
    "consumer_bill",
    "new_user_bill",
    "kepco_net_income",
    "policy_bank_cost",
    "kepco_grid_investment",
    "gov_grid",
)


def ledger_summary(table: pd.DataFrame) -> pd.DataFrame:
    d = assumptions.load()["discounting"]
    rows = []
    for rid, t in table.groupby("run", sort=False):
        t = t.set_index("year")
        row = {"run": rid}
        for c in SUMMED:
            values = t[f"{c}_trn"].to_dict()
            row[f"{c}_total_trn"] = sum(values.values())
            for rate in d["rates"]:
                row[f"{c}_pv_{_pct(rate)}_trn"] = finance.present_value(values, rate, d["base_year"])
        row["tariff_2030_krw_kwh"] = t.at[2030, "tariff_krw_kwh"]
        row["tariff_2035_krw_kwh"] = t.at[2035, "tariff_krw_kwh"]
        row["kepco_bonds_2035_trn"] = t.at[2035, "kepco_bonds_trn"]
        row["kepco_over_limit_max_trn"] = t["kepco_over_limit_trn"].max()
        rows.append(row)
    return pd.DataFrame(rows)


def write(name: str, table: pd.DataFrame) -> Path:
    f = paths.output() / "tables" / name
    f.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(f, index=False, float_format="%.9g")
    return f


def write_all() -> list[Path]:
    """Every table that the stored runs allow."""
    ids = _solved()
    if not ids:
        raise FileNotFoundError("no stored runs; start with: kpfm run --set bundles")
    stale = [r for r in ids if not runner.is_current(r)]
    if stale:
        raise ValueError(f"inputs changed since these runs were solved: {', '.join(stale)}; repeat kpfm run for them")
    synthetic = {runner.read(r)["synthetic_data"] for r in ids}
    if len(synthetic) > 1:
        raise ValueError("the output folder mixes runs on synthetic and real network data; use separate KPFM_OUTPUT")
    out = [
        write("runs.csv", runs_table(ids)),
        write("comparison.csv", comparison(ids)),
        write("wacc_by_tech.csv", wacc_by_tech()),
        write("grid.csv", grid_table(ids)),
    ]
    if "K0_cap" in ids:
        out.append(write("carbon_path.csv", carbon_path()))
    if {"REF", "S1"} <= set(ids):
        with_ledger = [r for r in scenarios.ledger_runs() if r in ids]
        if with_ledger:
            names = ("ledger.csv", "ledger_summary.csv", "ledger_flows.csv")
            out += [write(n, t) for n, t in zip(names, ledgers(with_ledger), strict=True)]
    return out
