"""Solve one scenario: least-cost build and dispatch for 2027, 2030 and 2035, each year building on the last."""

from __future__ import annotations

import logging
import os
import warnings

os.environ.setdefault("TQDM_DISABLE", "1")
warnings.filterwarnings("ignore", category=FutureWarning)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pypsa  # noqa: E402

from . import finance, network  # noqa: E402
from .network_data import NetworkData  # noqa: E402

for _name in ("pypsa", "linopy"):
    logging.getLogger(_name).setLevel(logging.ERROR)

ONSHORE_TIERS = ("t0", "t1", "t2")
SOLVER_OPTIONS = (  # tried in order until one gives an optimal solution
    {"output_flag": False, "threads": 1, "solver": "ipm", "run_crossover": "on"},
    {"output_flag": False, "threads": 1},
    {"output_flag": False, "threads": 1, "presolve": "off", "solver": "simplex"},
)


class GridExpansion:
    """Hosting limits for new solar and wind by region, with paid expansion in cost tiers.

    New onshore capacity in a region <= limit + sum of tiers; each tier <= max_share x limit.
    mode "expandable": all tiers, and what was built in one year stays in later years.
    mode "fixed": only tier t0 and only with a policy bundle; no carry-over (control runs).
    """

    def __init__(self, a: dict, data: NetworkData, bundle: dict | None, mode: str = "expandable"):
        if mode not in ("expandable", "fixed"):
            raise ValueError(f"unknown grid mode {mode}")
        self.a, self.grid, self.bundle, self.mode = a, a["grid"], bundle, mode
        self.built: dict = {}  # (tier, region) -> MW
        self.members: dict[str, list[str]] = {}
        for p in data.provinces:
            self.members.setdefault(data.region[p], []).append(p)

    def _max_mw(self, tier: str, base_mw: float, year: int) -> float:
        if self.mode == "fixed" and (tier != "t0" or self.bundle is None):
            return 0.0
        return base_mw * self.grid["tiers"][tier]["max_share"][year]

    def _limits(self, year: int):
        """Yield (kind, region, techs, base limit in MW, tiers)."""
        for r in self.members:
            yield "onshore", r, ("solar", "wind"), self.grid["hosting_limit_gw"][year][r] * 1000, ONSHORE_TIERS
        for r, share in self.grid["offshore_regional_share"].items():
            base = self.grid["offshore_connection_gw"][year] * share * 1000
            yield "offshore", r, ("offshore",), base, ("offshore",)

    def _plants(self, n: pypsa.Network, region: str, techs) -> list[str]:
        names = [f"{p} {c}_new" for p in self.members[region] for c in techs]
        return [x for x in names if x in n.generators.index]

    def add_constraints(self, n: pypsa.Network, year: int) -> None:
        m = n.model
        p_nom = m["Generator-p_nom"]
        for kind, r, techs, base, tiers in self._limits(year):
            plants = self._plants(n, r, techs)
            if not plants:
                continue
            lhs = p_nom.loc[plants].sum()
            for tier in tiers:
                upper = self._max_mw(tier, base, year)
                lower = min(self.built.get((tier, r), 0.0), upper) if self.mode == "expandable" else 0.0
                x = m.add_variables(lower=lower, upper=upper, name=f"grid_{tier}_{r}")
                m.objective = m.objective + finance.grid_tier_cost(self.a, tier, self.bundle) * x
                lhs = lhs - x
            m.add_constraints(lhs <= base, name=f"{kind}_limit_{r}")

    def read(self, n: pypsa.Network, year: int) -> dict:
        """Record what was built; return rows by region and the annual and total cost."""
        rows, annual, capex = [], 0.0, 0.0
        for kind, r, techs, base, tiers in self._limits(year):
            plants = self._plants(n, r, techs)
            if not plants:
                continue
            row = {"region": r, "kind": kind, "limit_mw": base}
            row["used_mw"] = float(n.generators.loc[plants, "p_nom_opt"].sum())
            row["value_krw_per_mw_year"] = -float(n.model.constraints[f"{kind}_limit_{r}"].dual.item())
            for tier in tiers:
                mw = float(n.model.solution[f"grid_{tier}_{r}"].item())
                row[f"{tier}_mw"] = mw
                self.built[(tier, r)] = mw
                annual += mw * finance.grid_tier_cost(self.a, tier, self.bundle)
                capex += mw / 1000 * self.grid["tiers"][tier]["cost_krw_per_gw"]
            rows.append(row)
        rate = finance.grid_rate(self.a, self.bundle)
        return {"rows": rows, "annual_cost_bn": annual / 1e9, "capex_krw": capex, "rate": rate}


def _operating_constraints(n: pypsa.Network, coal_cf: float, cap_t: float | None, penalty: float) -> None:
    m = n.model
    w = n.snapshot_weightings.generators
    # Representative days are not consecutive, so storage returns to the same level at the end of each day.
    soc = m["StorageUnit-state_of_charge"]
    ends = list(n.snapshots[23::24])
    for i in range(1, len(ends)):
        m.add_constraints(soc.loc[ends[i]] - soc.loc[ends[i - 1]] == 0, name=f"daily_storage_{i}")
    output = m["Generator-p"]
    for g in n.generators.index[n.generators.carrier == "coal"]:
        limit = coal_cf * float(w.sum()) * n.generators.at[g, "p_nom"]
        m.add_constraints((output.loc[:, g] * w).sum() <= limit, name=f"coal_limit_{g.split(' ')[0]}")
    if cap_t is not None:
        rate = n.generators.carrier.map(n.carriers.co2_emissions)
        emitters = rate[rate > 0].index
        coeff = pd.DataFrame(np.outer(w.values, rate[emitters].values), index=w.index, columns=emitters)
        coeff.index.name, coeff.columns.name = "snapshot", "name"
        excess = m.add_variables(lower=0, name="cap_excess")
        m.add_constraints((output.loc[:, emitters] * coeff).sum() - excess <= cap_t, name="emissions_cap")
        m.objective = m.objective + penalty * excess


def _solve(n: pypsa.Network, constraints) -> str:
    result = ""
    for attempt, options in enumerate(SOLVER_OPTIONS):
        status, condition = n.optimize(
            solver_name="highs",
            extra_functionality=constraints,
            solver_options=options,
            include_objective_constant=False,
        )
        result = f"{status}:{condition}" + (f" (attempt {attempt + 1})" if attempt else "")
        if condition == "optimal":
            return result
    raise RuntimeError(f"no optimal solution: {result}")


def _tech_of(plant: str) -> str:
    return plant.split(" ", 1)[1].removesuffix("_new")


def _investment_cost_bn(a: dict, bundle: dict | None, vintages: list) -> dict:
    """Annualised cost of new plants at the prices of the year they were built, billion KRW per year.

    investor  the investor's cost of capital, used in the ledgers
    common    the same cost of capital in every scenario (current rules)
    social    risk reduction from contracts counts, transfers do not (finance.wacc_social)
    """
    f = a["financing"]
    waccs = {
        "investor": finance.wacc_investor(a, bundle),
        "common": finance.wacc_rps(a),
        "social": finance.wacc_social(a, bundle),
    }
    out = dict.fromkeys(waccs, 0.0) | {"battery": 0.0}
    for _, tech, year, mw in vintages:
        for basis, wacc_re in waccs.items():
            if tech == "battery":
                cost = finance.battery_cost(a, year, f["wacc_storage"])
            else:
                cost = finance.generator_cost(a, tech, year, f["wacc_thermal"] if tech == "lng" else wacc_re)
            out[basis] += mw * cost / 1e9
        if tech == "battery":
            out["battery"] += mw * finance.battery_cost(a, year, f["wacc_storage"]) / 1e9
    return out


def _summarise(n: pypsa.Network, status: str, capped: bool) -> dict:
    w = n.snapshot_weightings.generators
    gen, sto = n.generators, n.storage_units
    mwh = n.generators_t.p.mul(w, axis=0).sum()
    co2_t = mwh * gen.carrier.map(n.carriers.co2_emissions)
    allowances = co2_t * n.meta["carbon_price"]
    running = mwh * gen.marginal_cost
    shed = gen.carrier == "shed"
    new = gen.index[gen.p_nom_extendable]
    new_vre = [g for g in new if _tech_of(g) in finance.VRE]
    built = {g: float(v) for g, v in gen.p_nom_opt[new].items()}
    built |= {s: float(v) for s, v in sto.p_nom_opt[sto.p_nom_extendable].items()}
    load = n.loads_t.p_set.T.groupby(n.loads.bus).sum().T
    load_mwh = float(load.mul(w, axis=0).sum().sum())
    paid = float((n.buses_t.marginal_price * load).mul(w, axis=0).sum().sum())
    available = n.generators_t.p_max_pu * gen.p_nom_opt.reindex(n.generators_t.p_max_pu.columns)
    curtailed = (available - n.generators_t.p[available.columns]).mul(w, axis=0).sum().sum()
    losses = float((n.links_t.p0 + n.links_t.p1).mul(w, axis=0).sum().sum())
    storage = float(n.storage_units_t.p.mul(w, axis=0).sum().sum())
    model = n.model
    return {
        "status": status,
        "objective_krw": float(n.objective),
        "balance_error_mwh": float(mwh.sum()) + storage - losses - load_mwh,
        "co2_mt": float(co2_t.sum() / 1e6),
        "cap_excess_mt": float(model.solution["cap_excess"].item()) / 1e6 if capped else 0.0,
        "cap_shadow_price_krw_t": -float(model.constraints["emissions_cap"].dual.item()) if capped else None,
        "carbon_price_krw_t": n.meta["carbon_price"],
        "generation_twh": {c: float(v) / 1e6 for c, v in mwh.groupby(gen.carrier).sum().items() if c != "shed"},
        "new_vre_twh": float(mwh[new_vre].sum()) / 1e6,
        "unserved_twh": float(mwh[shed].sum()) / 1e6,
        "curtailed_twh": float(curtailed) / 1e6,
        "load_twh": load_mwh / 1e6,
        "price_krw_kwh": paid / load_mwh / 1000,
        "running_cost_bn": float((running - allowances)[~shed].sum()) / 1e9,
        "allowance_cost_bn": float(allowances.sum()) / 1e9,
        "unserved_cost_bn": float(running[shed].sum()) / 1e9,
        "built_mw": built,
    }


def run(
    a: dict,
    data: NetworkData,
    *,
    bundle: dict | None = None,
    new_load: bool = True,
    capped: bool = False,
    carbon_path: dict | None = None,
    grid_mode: str = "expandable",
    demand_case: str = "D0",
    realisation: str = "mid",
    days: int = 13,
) -> dict[int, dict]:
    """Solve all snapshot years in order. Returns {year: result}."""
    network.check_inputs(a, data)
    grid = GridExpansion(a, data, bundle, grid_mode)
    previous: dict = {}
    vintages: list = []  # (plant, technology, year built, MW)
    out = {}
    for year in a["years"]["snapshots"]:
        n = network.build(
            a,
            data,
            year,
            previous,
            bundle=bundle,
            new_load=new_load,
            demand_case=demand_case,
            realisation=realisation,
            days=days,
            carbon_path=carbon_path,
        )
        cap_t = a["emissions"]["cap_mt"][year] * 1e6 if capped else None

        def constraints(net, _snapshots, year=year, cap_t=cap_t):
            grid.add_constraints(net, year)
            penalty = a["emissions"]["cap_excess_penalty_krw_t"]
            _operating_constraints(net, data.meta["coal_max_capacity_factor"], cap_t, penalty)

        res = _summarise(n, _solve(n, constraints), capped)
        res["grid"] = grid.read(n, year)
        for plant, mw in res["built_mw"].items():
            added = mw - previous.get(plant, 0.0)
            if added > 1e-6:
                vintages.append((plant, _tech_of(plant), year, added))
        res["investment_cost_bn"] = _investment_cost_bn(a, bundle, vintages)
        out[year] = res
        previous = res["built_mw"]
    return out
