"""Build the PyPSA network of one year: 17 provinces, existing and planned plants, new-build options."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pypsa

from . import demand, finance
from .assumptions import interpolate
from .network_data import NetworkData

DISPATCHABLE = ("nuclear", "coal", "lng", "other_re", "new_energy")
CARRIERS = (*DISPATCHABLE, "solar", "wind", "offshore", "pumped_hydro", "battery", "dc_flex", "shed")


def check_inputs(a: dict, data: NetworkData) -> None:
    """Stop if assumptions and network data do not fit together; the model would otherwise drop load or plants."""
    problems = []
    load, grid, supply = a["new_load"], a["grid"], a["supply"]
    shares = {f"new_load.{s}.province_share": load[s]["province_share"] for s in demand.SEGMENTS}
    shares["new_load.relocation_target"] = load["relocation_target"]
    shares["supply.coal_province_share_2025"] = supply["coal_province_share_2025"]
    for key, values in shares.items():
        if abs(sum(values.values()) - 1) > 1e-6:
            problems.append(f"{key} adds up to {sum(values.values()):.3f} instead of 1")
        if unknown := set(values) - set(data.provinces):
            problems.append(f"{key} names unknown provinces: {', '.join(sorted(unknown))}")
    if unknown := set(grid["offshore_provinces"]) - set(data.provinces):
        problems.append(f"grid.offshore_provinces names unknown provinces: {', '.join(sorted(unknown))}")
    by_year = {"emissions.cap_mt": a["emissions"]["cap_mt"], "grid.hosting_limit_gw": grid["hosting_limit_gw"]}
    by_year["grid.offshore_connection_gw"] = grid["offshore_connection_gw"]
    by_year |= {f"grid.tiers.{t}.max_share": v["max_share"] for t, v in grid["tiers"].items()}
    for key, values in by_year.items():
        if missing := set(a["years"]["snapshots"]) - set(values):
            problems.append(f"{key} lacks {', '.join(map(str, sorted(missing)))}")
    for year, limits in grid["hosting_limit_gw"].items():
        if missing := set(data.region.values()) - set(limits):
            problems.append(f"grid.hosting_limit_gw lacks {', '.join(sorted(missing))} in {year}")
    if problems:
        raise ValueError("inputs: " + "; ".join(problems))


def plan_capacity(a: dict, year: int) -> dict:
    plan = a["supply"]["plan_capacity_gw"]
    return {c: interpolate({y: v[c] for y, v in plan.items()}, year) for c in plan[2030]}


def _province_shares(a: dict, data: NetworkData, year: int) -> dict:
    """Plant locations by carrier. Coal moves from the 2025 distribution to that of the network data."""
    shares = data.capacity_shares()
    now = a["supply"]["coal_province_share_2025"]
    w = min(1.0, max(0.0, (year - 2025) / (data.meta["target_year"] - 2025)))
    shares["coal"] = {p: (1 - w) * now.get(p, 0.0) + w * shares["coal"].get(p, 0.0) for p in data.provinces}
    return shares


def build(
    a: dict,
    data: NetworkData,
    year: int,
    previous: dict,
    *,
    bundle: dict | None,
    new_load: bool,
    demand_case: str = "D0",
    realisation: str = "mid",
    days: int = 13,
    carbon_path: dict | None = None,
) -> pypsa.Network:
    """`previous` holds capacity built in earlier years (MW), which is the lower bound for this year."""
    t = data.time_slices(a, days)
    index = pd.Index(t["index"], name="snapshot")
    n = pypsa.Network()
    n.set_snapshots(index)
    n.snapshot_weightings.loc[:, ["objective", "generators"]] = np.repeat(t["weights"][:, None], 2, axis=1)
    n.snapshot_weightings.loc[:, "stores"] = 1.0  # state of charge follows clock time, not day weights
    tech, supply = a["tech"], a["supply"]
    for c in CARRIERS:
        n.add("Carrier", c, co2_emissions=tech.get(c, {}).get("co2", 0.0))
    n.add("Carrier", "DC")

    plan = plan_capacity(a, year)
    shares = _province_shares(a, data, year)
    price = finance.carbon_price(a, bundle, year, carbon_path)
    running = finance.running_costs(a)
    for c in ("coal", "lng"):
        running[c] += price * tech[c]["co2"]
    p_max = {**supply["availability"], "nuclear": data.meta["nuclear_max_capacity_factor"]}
    base_mwh = interpolate(a["demand"]["base_generation_twh"], year) * 1e6
    extra = demand.by_province(a, year, realisation, demand_case) if new_load else {}
    flex = demand.flexible_share(a, demand_case)
    wacc_re = finance.wacc_investor(a, bundle)
    wacc_lng, wacc_battery = a["financing"]["wacc_thermal"], a["financing"]["wacc_storage"]
    battery, hydro = tech["battery"], tech["pumped_hydro"]
    offshore_ok = {p for p in a["grid"]["offshore_provinces"] if data.region[p] in a["grid"]["offshore_regional_share"]}

    def congestion(c: str, p: str) -> float:
        """Loss of planned solar and wind output to bottlenecks inside a province, growing with deployment."""
        factor = data.vre_realisation.get(c, {}).get(p, 1.0)
        return 1 - (1 - factor) * min(1.0, plan[c] / supply["vre_capacity_2038_gw"][c])

    for p in data.provinces:
        n.add("Bus", p, carrier="AC")
        n.add("Load", f"{p} base", bus=p, p_set=pd.Series(t["shape"][p].to_numpy() * base_mwh, index=index))
        if p in extra and extra[p]["peak_gw"] > 0:
            m = extra[p]
            series = np.where(t["peak"], m["peak_gw"], m["avg_gw"]) * 1000
            n.add("Load", f"{p} new", bus=p, p_set=pd.Series(series, index=index))
            if flex > 0 and m["dc_avg_gw"] > 0:
                n.add(
                    "StorageUnit",
                    f"{p} dc_flex",
                    bus=p,
                    carrier="dc_flex",
                    p_nom=flex * m["dc_avg_gw"] * 1000,
                    max_hours=a["new_load"]["flexibility_hours"],
                    cyclic_state_of_charge=True,
                )
        # existing and planned plants
        for c in DISPATCHABLE:
            mw = plan[c] * shares[c].get(p, 0.0) * 1000
            if mw > 0.5:
                n.add(
                    "Generator",
                    f"{p} {c}",
                    bus=p,
                    carrier=c,
                    p_nom=mw,
                    p_max_pu=p_max[c],
                    p_min_pu=supply["new_energy_min_output"] if c == "new_energy" else 0.0,
                    marginal_cost=running[c],
                )
        for c in ("solar", "wind"):
            mw = plan[c] * shares[c].get(p, 0.0) * 1000
            if mw > 0.5:
                output = pd.Series(t["profiles"][(c, p)] * congestion(c, p), index=index)
                n.add("Generator", f"{p} {c}", bus=p, carrier=c, p_nom=mw, p_max_pu=output, marginal_cost=0.0)
        mw = plan["pumped_hydro"] * shares["pumped_hydro"].get(p, 0.0) * 1000
        if mw > 0.5:
            eff = math.sqrt(hydro["efficiency"])
            n.add(
                "StorageUnit",
                f"{p} pumped_hydro",
                bus=p,
                carrier="pumped_hydro",
                p_nom=mw,
                max_hours=hydro["max_hours"],
                efficiency_store=eff,
                efficiency_dispatch=eff,
                cyclic_state_of_charge=True,
            )
        # new-build options
        n.add(
            "Generator",
            f"{p} lng_new",
            bus=p,
            carrier="lng",
            p_nom_extendable=True,
            p_nom_min=previous.get(f"{p} lng_new", 0.0),
            p_max_pu=p_max["lng"],
            capital_cost=finance.generator_cost(a, "lng", year, wacc_lng),
            marginal_cost=running["lng"],
        )
        for c in finance.VRE:
            if c == "offshore" and p not in offshore_ok:
                continue
            n.add(
                "Generator",
                f"{p} {c}_new",
                bus=p,
                carrier=c,
                p_nom_extendable=True,
                p_nom_min=previous.get(f"{p} {c}_new", 0.0),
                p_max_pu=pd.Series(t["profiles"][(f"{c}_new", p)], index=index),
                capital_cost=finance.generator_cost(a, c, year, wacc_re),
                marginal_cost=0.0,
            )
        eff = math.sqrt(battery["efficiency"])
        n.add(
            "StorageUnit",
            f"{p} battery_new",
            bus=p,
            carrier="battery",
            p_nom_extendable=True,
            p_nom_min=previous.get(f"{p} battery_new", 0.0),
            max_hours=battery["max_hours"],
            efficiency_store=eff,
            efficiency_dispatch=eff,
            capital_cost=finance.battery_cost(a, year, wacc_battery),
            cyclic_state_of_charge=True,
        )
        n.add("Generator", f"{p} shed", bus=p, carrier="shed", p_nom=1e6, marginal_cost=a["unserved_energy_krw_mwh"])

    b = a["grid"]["build_path"]
    y = min(b["end_year"], max(b["start_year"], year))
    built = b["share_2023"] + (1 - b["share_2023"]) * (y - b["start_year"]) / (b["end_year"] - b["start_year"])
    scale = a["grid"]["link_capacity_scale"] * built
    for _, link in data.links.iterrows():
        n.add(
            "Link",
            f"{link['from']}-{link['to']}",
            bus0=link["from"],
            bus1=link["to"],
            p_nom=float(link["capacity_mw"]) * scale,
            efficiency=float(link["efficiency"]),
            carrier="DC",
        )
    n.meta = {"year": year, "carbon_price": price, "wacc_re": wacc_re}
    return n
