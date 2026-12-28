"""Generate the assumption register, docs/assumptions.md, docs/scenarios.md, docs/results.md and the result figures.

    python scripts/build_docs.py

Inputs are data/inputs/assumptions.yaml, src/kpfm/scenarios.yaml and the published tables in results/. Do not edit the
generated files by hand.
"""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

import pandas as pd

from kpfm import assumptions, finance, paths, scenarios

ROOT = paths.ROOT
REGISTER_CSV = paths.REGISTER / "assumptions.csv"
SOURCES_CSV = paths.REGISTER / "sources.csv"
RESULTS = ROOT / "results"
FIGURES = ROOT / "docs" / "figures"

STATUS = {
    "observed": "taken from an official or primary publication",
    "reported": "taken from press or secondary reports of a plan that is not final",
    "estimated": "calculated from published figures, with a method choice",
    "assumed": "empirical value set by judgement; no direct source, or only an indirect one",
    "design": "scenario or model set-up choice, not a claim about the real world",
}
CARRIERS = {
    "nuclear": "Nuclear",
    "coal": "Coal",
    "lng": "LNG",
    "solar": "Solar",
    "wind": "Wind",
    "offshore": "Offshore wind",
    "other_re": "Other renewables",
    "new_energy": "Fuel cells",
    "pumped_hydro": "Pumped hydro",
    "battery": "Battery",
}
REGIONS = {"SEOUL": "Seoul", "CHUNG": "Chung", "YEONG": "Yeong", "HONAM": "Honam"}
TIERS = {
    "t0": "Access reform",
    "t1": "Substation and distribution",
    "t2": "Long-distance transmission",
    "offshore": "Offshore connection",
}
SCALES = (1, 100, 1e-3, 1e-4)  # share as %, MWh as kWh, eok as trillion
SWITCHES = {
    "contract": "long-term contracts",
    "grant": "investment grants",
    "interest_subsidy": "interest support",
    "guarantee": "credit guarantees",
    "policy_loan": "policy loans",
    "public_grid": "government-financed grid",
    "ets_reform": "allowance-market reform",
    "foreign_capital": "foreign capital",
    "cost_reflective_tariff": "cost-reflective tariffs with industry rebate",
}


# ---------------------------------------------------------------------------------------------- helpers
def sources() -> dict[str, dict]:
    with SOURCES_CSV.open(encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def _repeats(note: str, label: str) -> bool:
    """True if a note says nothing beyond the label and unit next to it."""
    filler = {"a", "an", "and", "by", "for", "in", "its", "of", "on", "over", "the", "to", "when", "which", "with"}
    words = [{w.rstrip("s") for w in re.findall(r"[a-z0-9]+", s.lower())} - filler for s in (note, label)]
    return words[0] <= words[1]


def table(header: list, rows: list[list], align: str = "") -> list[str]:
    """Markdown table. `align` has one letter per column: l or r."""
    align = align or "l" + "r" * (len(header) - 1)
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---:" if a == "r" else "---" for a in align) + "|"]
    return [*out, *("| " + " | ".join(str(c) for c in r) + " |" for r in rows), ""]


def num(x: float, digits: int = 1) -> str:
    text = f"{x:,.{digits}f}"
    return "0" if float(text.replace(",", "")) == 0 else text


def signed(x: float, digits: int = 1) -> str:
    text = f"{x:+,.{digits}f}"
    return "0" if float(text.replace(",", "")) == 0 else text


class Register:
    """Entries of assumptions.yaml; remembers which ones the document has shown."""

    def __init__(self) -> None:
        self.entries = {e["key"]: e for e in assumptions.entries()}
        self.shown: set[str] = set()

    def value(self, key: str):
        self.shown.add(key)
        return self.entries[key]["value"]

    def basis(self, *keys: str) -> str:
        """'status: sources' of one or several entries that share a table."""
        found: dict[str, list[str]] = {}
        for k in keys:
            known = found.setdefault(self.entries[k]["status"].capitalize(), [])
            known += [s for s in self.entries[k]["source"] if s not in known]
        return "; ".join(status + (f" ({', '.join(ids)})" if ids else "") for status, ids in found.items())

    def note(self, key: str) -> str:
        return self.entries[key]["note"]

    def parameters(self, rows: list[tuple]) -> list[str]:
        """rows: (key, label, formatted value or None, unit). Notes and sources come from the register."""
        out = []
        for key, label, text, unit in rows:
            v = self.value(key)
            if text is None:
                text = f"{v:,}" if isinstance(v, int) else f"{v:g}"
            elif isinstance(v, int | float):
                digits = text.strip("%").replace(",", "")
                rounding = 0.5001 * 10 ** -len(digits.partition(".")[2])
                if not any(
                    abs(float(digits) - v * scale) <= rounding and (v == 0 or float(digits)) for scale in SCALES
                ):
                    raise ValueError(f"{key} is {v}, but the page shows {text}")
            note = self.note(key)
            out.append([label, text, unit, self.basis(key), "" if _repeats(note, f"{label} {unit}") else note])
        return table(["Parameter", "Value", "Unit", "Basis", "Note"], out, "lrlll")


# ---------------------------------------------------------------------------------------------- register
def register_csv() -> str:
    varied: dict[str, list[str]] = {}
    for rid, s in scenarios.all_scenarios().items():
        keys = list(s["changes"])
        if s["wacc_shock"]:
            keys += [f"financing.{k}" for k in scenarios.SHOCKED]
        for k in keys:
            varied.setdefault(k, []).append(rid)
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["key", "value", "unit", "status", "sources", "varied_in", "note"])
    for e in assumptions.entries():
        value = e["value"] if isinstance(e["value"], (int, float, str)) else json.dumps(e["value"])
        writer.writerow(
            [
                e["key"],
                value,
                e["unit"],
                e["status"],
                " ".join(e["source"]),
                " ".join(varied.get(e["key"], [])),
                e["note"],
            ]
        )
    return buffer.getvalue()


# ---------------------------------------------------------------------------------------------- assumptions.md
def assumptions_md() -> str:
    r, a = Register(), assumptions.load()
    counts = pd.Series([e["status"] for e in r.entries.values()]).value_counts()
    no_source = sum(e["status"] == "assumed" and not e["source"] for e in r.entries.values())
    out = [
        "# Data and assumptions",
        "",
        "Every number that enters the model is listed here, with its unit and the evidence behind it. The page is generated "
        "from [`data/inputs/assumptions.yaml`](../data/inputs/assumptions.yaml); a machine-readable register is in "
        "[`data/register/assumptions.csv`](../data/register/assumptions.csv).",
        "",
        "Money is in constant 2025 prices; interest rates and costs of capital used for investment are real. "
        "trn = trillion (10¹²), bn = billion (10⁹).",
        "",
        "**Contents:** [Evidence](#evidence) · [Demand](#demand) · [Existing and planned supply](#existing-and-planned-supply) · "
        "[Technology and fuel costs](#technology-and-fuel-costs) · [Grid](#grid) · [Cost of capital](#cost-of-capital) · "
        "[Project finance](#project-finance) · [Emissions](#emissions) · [Power purchase](#power-purchase) · "
        "[KEPCO](#kepco) · [Tariffs](#tariffs) · [Policy bank](#policy-bank) · [General settings](#general-settings) · "
        "[Sources](#sources)",
        "",
        "## Evidence",
        "",
        *table(
            ["Status", "Meaning", "Inputs"],
            [[f"**{s.capitalize()}**", text, counts.get(s, 0)] for s, text in STATUS.items()],
            "llr",
        ),
        f"{no_source} of the {counts['assumed']} assumed inputs have no source, not even an indirect one. The results depend most on these:",
        "",
        *table(
            ["Input", "Why it matters", "Evidence"],
            [
                [
                    "Grid-expansion cost, limits and lead times",
                    "Decide how much solar and wind can connect",
                    "No Korean source; press figures for one HVDC project",
                ],
                [
                    "Cost of capital with and without contracts",
                    "Main channel from policy to investment",
                    "British estimates and one Korean project",
                ],
                [
                    "Effect of guarantees, policy loans and foreign capital",
                    "Separates K1, K2, K4 and K6 from K3",
                    "None",
                ],
                [
                    "Public (4.5%) against KEPCO (6.0%) grid finance",
                    "Only reason K5 builds more than K3",
                    "Assumption; `K5_pub6` removes it",
                ],
                ["Realised share of announced new loads (75%)", "Scales the demand shock", "Scenario choice"],
            ],
            "lll",
        ),
    ]

    # demand
    base = r.value("demand.base_generation_twh")
    out += [
        "## Demand",
        "",
        "**Baseline generation requirement** (TWh), without the new loads. "
        + r.basis("demand.base_generation_twh")
        + ".",
        "",
        *table([str(y) for y in base], [[num(v) for v in base.values()]], "r" * len(base)),
        r.note("demand.base_generation_twh"),
        "",
        "**New large loads**",
        "",
    ]
    rows = []
    for name, label, unit in (
        ("gw_2040", "Announced load in 2040", "GW"),
        ("load_factor", "Load factor", ""),
        ("start_year", "First year", ""),
    ):
        keys = [f"new_load.{s}.{name}" for s in ("semiconductor", "datacentre")]
        rows.append([label, *(f"{r.value(k):g}" for k in keys), unit, r.basis(*keys)])
    out += table(["", "Semiconductors", "Data centres", "Unit", "Basis"], rows, "lrrll")
    shares = {s: r.value(f"new_load.{s}.province_share") for s in ("semiconductor", "datacentre")}
    names = list(dict.fromkeys([*shares["semiconductor"], *shares["datacentre"]]))
    out += [
        f"**Location of new loads** (share). {r.basis('new_load.semiconductor.province_share')}.",
        "",
        *table(
            ["", *names],
            [
                [label, *(f"{shares[s][p]:.0%}" if p in shares[s] else "" for p in names)]
                for s, label in (("semiconductor", "Semiconductors"), ("datacentre", "Data centres"))
            ],
        ),
        "**Realisation, flexibility and demand cases** (cases D0-D3 are defined in [scenarios.md](scenarios.md#demand-cases))",
        "",
    ]
    real, flex = r.value("new_load.realisation"), r.value("new_load.flexible_share")
    target = r.value("new_load.relocation_target")
    out += r.parameters(
        [
            ("new_load.ramp_end_year", "Year the announced load is reached", "2040", ""),
            (
                "new_load.realisation",
                "Realised share of announced load",
                " / ".join(f"{v:.0%}" for v in real.values()),
                "low / **mid** / high",
            ),
            (
                "new_load.flexible_share",
                "Flexible data-centre load",
                " / ".join(f"{v:.0%}" for v in flex.values()),
                "**none** / some / high",
            ),
            ("new_load.flexibility_hours", "Shifting window", None, "h"),
            ("new_load.phased_share", "Delayed share (D1, D3)", "50%", "of load"),
            ("new_load.phased_delay_years", "Delay (D1, D3)", None, "years"),
            ("new_load.relocated_share", "Relocated share (D3)", "50%", "of capital-area data centres"),
            (
                "new_load.relocation_origin",
                "Relocation from (D3)",
                ", ".join(r.value("new_load.relocation_origin")),
                "",
            ),
            (
                "new_load.relocation_target",
                "Relocation to (D3)",
                ", ".join(f"{p} {v:.0%}" for p, v in target.items()),
                "",
            ),
            ("demand.reference_generation_2023_gwh", "Generation in 2023", "588.0", "TWh"),
        ]
    )

    # supply
    plan = r.value("supply.plan_capacity_gw")
    cols = list(plan[2030])
    out += [
        "## Existing and planned supply",
        "",
        "**Planned capacity** (GW), taken as given. " + r.basis("supply.plan_capacity_gw") + ".",
        "",
        *table(["Year", *(CARRIERS[c] for c in cols)], [[str(y), *(num(v[c]) for c in cols)] for y, v in plan.items()]),
        r.note("supply.plan_capacity_gw"),
        "",
    ]
    av, cf = r.value("supply.availability"), r.value("supply.capacity_factor")
    vre, coal = r.value("supply.vre_capacity_2038_gw"), r.value("supply.coal_province_share_2025")
    out += r.parameters(
        [
            (
                "supply.capacity_factor",
                "Capacity factor of new plants",
                " / ".join(f"{v:.1%}" for v in cf.values()),
                "solar / onshore / offshore wind",
            ),
            (
                "supply.availability",
                "Hourly availability",
                " / ".join(f"{v:.0%}" for v in av.values()),
                "coal / LNG / other renewables / fuel cells",
            ),
            ("supply.new_energy_min_output", "Minimum output of fuel cells", "70%", "of capacity"),
            ("supply.max_wind_output", "Maximum hourly wind output", "95%", "of capacity"),
            (
                "supply.vre_capacity_2038_gw",
                "Capacity in the 2038 plan",
                " / ".join(f"{v:g}" for v in vre.values()),
                "GW, solar / wind",
            ),
            (
                "supply.coal_province_share_2025",
                "Location of coal plants in 2025",
                ", ".join(f"{p} {v:.0%}" for p, v in coal.items()),
                "",
            ),
        ]
    )

    # technology
    rows = []
    for t in ("solar", "wind", "offshore", "lng"):
        v = r.value(f"tech.{t}")
        capex = [finance.capex_at(v["capex"], y) / 1000 for y in (2027, 2030, 2035)]
        rows.append(
            [CARRIERS[t] if t != "wind" else "Onshore wind", *(num(c, 0) for c in capex), v["life"], f"{v['fom']:.1%}"]
        )
    b = r.value("tech.battery")
    rows.append(
        [
            "Battery, power (per kW)",
            *(num(b["capex_power"][y] / 1000, 0) for y in (2027, 2030, 2035)),
            b["life"],
            f"{b['fom']:.1%}",
        ]
    )
    rows.append(
        [
            "Battery, energy (per kWh)",
            *(num(b["capex_energy_kwh"][y] / 1000, 0) for y in (2027, 2030, 2035)),
            b["life"],
            f"{b['fom']:.1%}",
        ]
    )
    out += [
        "## Technology and fuel costs",
        "",
        "**New plants**: capital cost in thousand KRW per kW. "
        + r.basis("tech.solar")
        + "; rounded and adjusted for Korea.",
        "",
        *table(["Technology", "2027", "2030", "2035", "Life (years)", "Fixed O&M (% of capex per year)"], rows),
        f"Batteries store {b['max_hours']} hours at {b['efficiency']:.0%} round-trip efficiency; pumped hydro stores {r.value('tech.pumped_hydro')['max_hours']} hours at {r.value('tech.pumped_hydro')['efficiency']:.0%}.",
        "",
        "**Operating cost and emissions.** "
        + r.basis("tech.coal", "tech.lng")
        + ". Fuel cost is derived from the prices below.",
        "",
    ]
    running = finance.running_costs(a)
    rows = []
    for t in ("nuclear", "coal", "lng", "other_re", "new_energy"):
        v = r.value(f"tech.{t}")
        fuel = running[t] - v["vom"]
        rows.append(
            [
                CARRIERS[t],
                f"{v['heat_rate']:g}" if "heat_rate" in v else "",
                num(fuel / 1000) if fuel else "",
                num(v["vom"] / 1000),
                num(running[t] / 1000),
                f"{v['co2']:g}" if "co2" in v else "",
            ]
        )
    out += table(
        [
            "Technology",
            "Heat rate (MMBtu/MWh)",
            "Fuel (KRW/kWh)",
            "Variable O&M (KRW/kWh)",
            "Total (KRW/kWh)",
            "CO₂ (t/MWh)",
        ],
        rows,
    )
    out += r.parameters(
        [
            ("fuel.lng_usd_mmbtu", "LNG import price", None, "USD/MMBtu"),
            ("fuel.coal_usd_t", "Steam coal price", None, "USD/t"),
            ("fuel.coal_mmbtu_per_t", "Heat content of coal", None, "MMBtu/t"),
            ("fuel.nuclear_krw_mwh", "Nuclear fuel", "8", "KRW/kWh"),
            ("fuel.fx_krw_usd", "Exchange rate", "1,400", "KRW/USD"),
            ("unserved_energy_krw_mwh", "Value of unserved energy", "10,000", "KRW/kWh"),
        ]
    )

    # grid
    provinces = pd.read_csv(paths.EXAMPLE_NETWORK / "provinces.csv")
    regions = {z: provinces.loc[provinces["region"] == z, "province"] for z in REGIONS}
    limit, off = r.value("grid.hosting_limit_gw"), r.value("grid.offshore_connection_gw")
    out += [
        "## Grid",
        "",
        "**Hosting limits** (GW): cumulative new solar and wind that can connect without paid expansion. "
        + r.basis("grid.hosting_limit_gw")
        + "; offshore: "
        + r.basis("grid.offshore_connection_gw").lower()
        + ".",
        "",
        *table(
            ["Year", *REGIONS.values(), "Offshore wind"],
            [[str(y), *(num(v[z]) for z in REGIONS), num(off[y])] for y, v in limit.items()],
        ),
        "Regions: " + "; ".join(f"**{REGIONS[z]}** = {', '.join(members)}" for z, members in regions.items()) + ".",
        "",
        r.note("grid.hosting_limit_gw"),
        "",
        "**Expansion tiers.** " + r.basis("grid.tiers.t0.max_share", "grid.tiers.t2.cost_krw_per_gw") + ".",
        "",
    ]
    rows = []
    for t, label in TIERS.items():
        share, cost = r.value(f"grid.tiers.{t}.max_share"), r.value(f"grid.tiers.{t}.cost_krw_per_gw")
        rows.append(
            [
                label,
                *(f"{share[y]:.0%}" for y in (2027, 2030, 2035)),
                f"{cost / 1e12:.2f}",
                num(finance.grid_tier_cost(a, t, None) / 1e6),
            ]
        )
    split = r.value("grid.offshore_regional_share")
    projects = r.value("grid.new_load_projects")
    path = r.value("grid.build_path")
    out += table(
        ["Tier", "Limit 2027", "Limit 2030", "Limit 2035", "Cost (trn KRW/GW)", "Annualised at 6% (bn KRW/GW/year)"],
        rows,
    )
    out += ["Limits are multiples of the hosting limit in the same region and year.", ""]
    out += r.parameters(
        [
            ("grid.rate_kepco", "Rate, KEPCO-financed grid", "6.0%", "real"),
            ("grid.rate_public", "Rate, government-financed grid", "4.5%", "real"),
            ("grid.asset_life", "Life of grid assets", None, "years"),
            ("grid.link_capacity_scale", "Usable inter-provincial capacity", "50%", "of thermal rating"),
            (
                "grid.build_path",
                "Inter-provincial build-out",
                f"{path['share_2023']:.0%} to 100%",
                f"{path['start_year']} to {path['end_year']}",
            ),
            (
                "grid.offshore_regional_share",
                "Offshore limit by region",
                ", ".join(f"{REGIONS[z]} {v:.0%}" for z, v in split.items()),
                "",
            ),
            (
                "grid.offshore_provinces",
                "Provinces with offshore wind",
                ", ".join(r.value("grid.offshore_provinces")),
                "",
            ),
            (
                "grid.new_load_projects",
                "Transmission for new loads, 2026-35",
                " / ".join(
                    num(sum(p.get("capex_by_year_eok", {}).values()) / 1e4 or p["capex_total_eok"] / 1e4)
                    for p in projects
                ),
                "trn KRW, Yongin / Honam",
            ),
        ]
    )

    # finance
    f = {k: r.value(f"financing.{k}") for k in a["financing"]}
    rows = []
    for name, bundle in a["bundles"].items():
        contract = f["wacc_re_cfd"] if bundle["contract"] else finance.wacc_rps(a)
        cuts = [
            f["interest_subsidy_pp"] * f["debt_share"] if bundle["interest_subsidy"] else 0,
            (f["policy_loan_wacc_cut"] if bundle["policy_loan"] else 0)
            + (f["guarantee_wacc_cut"] if bundle["guarantee"] else 0),
            f["foreign_capital_wacc_cut"] if bundle["foreign_capital"] else 0,
        ]
        rows.append(
            [
                name,
                f"{contract:.2%}",
                *(f"-{c * 100:.2f}" if c else "" for c in cuts),
                f"**{finance.wacc_investor(a, bundle):.2%}**",
                f"{finance.wacc_social(a, bundle):.2%}",
            ]
        )
    r.value("bundles")
    out += [
        "## Cost of capital",
        "",
        "**New solar and wind** (real, after equations 10 and 11 of [model.md](model.md#3-cost-of-capital-and-policy-bundles)). Deductions in percentage points.",
        "",
        *table(
            [
                "Bundle",
                "Starting point",
                "Interest support",
                "Policy loan, guarantee",
                "Foreign capital",
                "Investor",
                "Social",
            ],
            rows,
        ),
    ]
    out += r.parameters(
        [
            ("financing.wacc_re_cfd", "With a long-term contract", "5.5%", "real"),
            ("financing.wacc_re_current_rules", "Merchant", "7.0%", "real"),
            (
                "financing.rps_contract_share",
                "Projects with a fixed price under current rules",
                "40%",
                "of new projects",
            ),
            ("financing.rps_contract_premium", "Premium of these contracts", "0.3", "points"),
            ("financing.wacc_storage", "Batteries", "7.0%", "real"),
            ("financing.wacc_thermal", "LNG plants", "6.0%", "real"),
            ("financing.interest_subsidy_pp", "Interest support", "2.0", "points on debt"),
            ("financing.policy_loan_wacc_cut", "Policy loan", "0.4", "points"),
            ("financing.guarantee_wacc_cut", "Credit guarantee", "0.7", "points"),
            ("financing.foreign_capital_wacc_cut", "Foreign capital", "0.5", "points"),
            ("financing.cfd_risk_transfer_share", "Contract risk that remains a social cost", "0%", "of the reduction"),
        ]
    )
    capture = f["capture_factor"]
    out += ["## Project finance", "", "Used in the ledgers for grants, interest support and policy-bank cost.", ""]
    out += r.parameters(
        [
            ("financing.debt_share", "Debt share", "70%", "of capex"),
            ("financing.loan_rate_current", "Loan rate under current rules", "6.0%", ""),
            ("financing.loan_tenor", "Loan tenor", None, "years"),
            ("financing.dscr_target", "Debt-service coverage", None, "ratio"),
            ("financing.cfd_loan_rate_cut", "Loan-rate cut: contract", "1.0", "points"),
            ("financing.policy_loan_rate_cut", "Loan-rate cut: policy loan", "1.0", "points"),
            ("financing.guarantee_rate_cut", "Loan-rate cut: guarantee", "1.0", "points"),
            ("financing.guarantee_share", "Guaranteed share", "50%", "of debt"),
            ("financing.guarantee_expected_loss", "Expected loss on guarantees", "2%", "of guaranteed debt"),
            ("financing.max_grant_share", "Maximum grant", "60%", "of capex"),
            ("financing.grant_annuity_years", "Period over which grants lower prices", None, "years"),
            (
                "financing.capture_factor",
                "Capture price",
                " / ".join(f"{v:g}" for v in capture.values()),
                "solar / onshore / offshore wind",
            ),
        ]
    )

    # emissions
    cap, floor, reform = (r.value(f"emissions.{k}") for k in ("cap_mt", "price_reform_krw_t", "auction_share_reform"))
    path_csv = pd.read_csv(RESULTS / "carbon_path.csv").set_index("year")
    out += [
        "## Emissions",
        "",
        *table(
            ["", "2027", "2030", "2035", "Basis"],
            [
                [
                    "Cap on coal and LNG (Mt CO₂)",
                    *(num(cap[y]) for y in (2027, 2030, 2035)),
                    r.basis("emissions.cap_mt"),
                ],
                [
                    "Common carbon price (KRW/t)",
                    *(num(path_csv.at[y, "common_carbon_price_krw_t"], 0) for y in (2027, 2030, 2035)),
                    "Model result: shadow price of the cap under K0 + current price",
                ],
                [
                    "Price floor, K6 and K7 (KRW/t)",
                    *(num(floor[y], 0) for y in (2027, 2030, 2035)),
                    r.basis("emissions.price_reform_krw_t"),
                ],
                [
                    "Auctioned share, current law",
                    *(f"{finance.auction_share(a, None, y):.0%}" for y in (2027, 2030, 2035)),
                    r.basis("emissions.auction_share"),
                ],
                [
                    "Auctioned share, K6 and K7",
                    *(f"{finance.auction_share(a, a['bundles']['K6'], y):.0%}" for y in (2027, 2030, 2035)),
                    r.basis("emissions.auction_share_reform"),
                ],
            ],
            "lrrrl",
        ),
        r.note("emissions.cap_mt"),
        "",
        *r.parameters(
            [
                ("emissions.price_current_krw_t", "Current allowance price", "10,000", "KRW/t"),
                (
                    "emissions.auction_share",
                    "Auctioned share, 2026 to 2030",
                    " / ".join(f"{v:.0%}" for v in r.value("emissions.auction_share").values()),
                    "by year",
                ),
                ("emissions.cap_excess_penalty_krw_t", "Penalty above the cap", "1,000,000", "KRW/t"),
            ]
        ),
    ]
    assert reform[2035] == finance.auction_share(a, a["bundles"]["K6"], 2035)

    # settlement
    years = r.value("settlement.history_years")
    volume, cost = r.value("settlement.volume_gwh"), r.value("settlement.cost_eok")
    label = {**CARRIERS, "oil": "Oil", "renewable": "Renewables", "other": "Other"}
    head = ["", *(str(y) for y in years)]
    out += [
        "## Power purchase",
        "",
        f"**KEPCO power purchases, volume (TWh) and unit price (KRW/kWh).** {r.basis('settlement.volume_gwh')}.",
        "",
        *table(
            [*head, *(f"{y} price" for y in years)],
            [
                [
                    label[c],
                    *(num(v / 1000) for v in volume[c]),
                    *(num(k * 100 / v) for k, v in zip(cost[c], volume[c], strict=True)),
                ]
                for c in volume
            ],
        ),
        "**Drivers of the wholesale price**",
        "",
        *table(
            [*head, "Unit", "Basis"],
            [
                [
                    "Wholesale price (SMP)",
                    *(f"{v:g}" for v in r.value("settlement.smp_krw_kwh")),
                    "KRW/kWh",
                    r.basis("settlement.smp_krw_kwh"),
                ],
                [
                    "LNG import price",
                    *(f"{v:g}" for v in r.value("settlement.lng_import_usd_mmbtu")),
                    "USD/MMBtu",
                    r.basis("settlement.lng_import_usd_mmbtu"),
                ],
                [
                    "Exchange rate",
                    *(num(v, 0) for v in r.value("settlement.fx_krw_usd")),
                    "KRW/USD",
                    r.basis("settlement.fx_krw_usd"),
                ],
                [
                    "Settlement adjustments",
                    *(num(v / 1e4, 2) for v in r.value("settlement.adjustment_eok")),
                    "trn KRW",
                    r.basis("settlement.adjustment_eok"),
                ],
            ],
            "l" + "r" * 5 + "ll",
        ),
        *r.parameters(
            [
                ("settlement.vre_smp_elasticity", "Response of SMP to the solar and wind share", None, ""),
                ("settlement.vre_share_2025", "Solar and wind share in 2025", "9%", "of generation"),
                ("settlement.industrial_premium", "Tariff of new large users", None, "x average tariff"),
            ]
        ),
    ]

    # KEPCO
    trn = [
        ("revenue_total_eok", "Revenue"),
        ("electricity_sales_eok", "of which electricity sales"),
        ("purchase_total_eok", "Power purchases"),
        ("other_cogs_eok", "Other cost of sales"),
        ("sga_eok", "Selling and administrative cost"),
        ("cash_end_eok", "Cash, year end"),
        ("bonds_end_eok", "Bonds, year end"),
        ("reserves_eok", "Reserves, year end"),
    ]
    out += [
        "## KEPCO",
        "",
        f"**Accounts** (trn KRW, separate statements). {r.basis('kepco.revenue_total_eok', 'kepco.cash_end_eok')}.",
        "",
        *table(
            head,
            [
                *([text, *(num(v / 1e4, 2) for v in r.value(f"kepco.{k}"))] for k, text in trn),
                ["Sales (TWh)", *(num(v / 1000) for v in r.value("kepco.sales_gwh"))],
                ["Average tariff (KRW/kWh)", *(num(v) for v in r.value("kepco.avg_tariff_krw_kwh"))],
            ],
        ),
    ]
    k, multiple = a["kepco"], r.value("kepco.bond_limit_multiple")
    out += r.parameters(
        [
            ("kepco.capital_eok", "Paid-in capital", num(k["capital_eok"] / 1e4, 2), "trn KRW"),
            (
                "kepco.bond_limit_multiple",
                "Statutory bond limit",
                " / ".join(str(v) for v in (multiple[2027], multiple[2028])),
                "x capital and reserves, to 2027 / from 2028",
            ),
            ("kepco.bond_rate", "Bond yield", "4.0%", ""),
            ("kepco.bond_spread", "Additional spread", "0.0", "points"),
            ("kepco.bond_maturity_years", "Average maturity", None, "years"),
            ("kepco.min_cash_eok", "Minimum cash", num(k["min_cash_eok"] / 1e4, 2), "trn KRW"),
            (
                "kepco.noncash_2025_eok",
                "Depreciation and other non-cash cost, 2025",
                num(k["noncash_2025_eok"] / 1e4, 2),
                "trn KRW/year",
            ),
            (
                "kepco.dividends_received_eok",
                "Dividends received",
                num(k["dividends_received_eok"] / 1e4, 2),
                "trn KRW/year",
            ),
            (
                "kepco.interest_received_eok",
                "Interest received",
                num(k["interest_received_eok"] / 1e4, 2),
                "trn KRW/year",
            ),
            ("kepco.tax_rate", "Effective tax rate", "17%", "of profit"),
            ("kepco.base_capex_eok", "Baseline investment", num(k["base_capex_eok"] / 1e4, 2), "trn KRW/year"),
            (
                "kepco.opex_adjustment_eok",
                "Operating-cost adjustment",
                num(k["opex_adjustment_eok"] / 1e4, 2),
                "trn KRW/year",
            ),
            (
                "kepco.target_2027_eok",
                "Calibration targets for 2027",
                " / ".join(num(v / 1e4, 2) for v in k["target_2027_eok"].values()),
                "trn KRW, capital and reserves / bonds",
            ),
        ]
    )

    # tariffs, bank, general
    psi = r.value("tariff.pass_through")
    out += ["## Tariffs", ""]
    out += r.parameters(
        [
            (
                "tariff.pass_through",
                "Cash shortfall passed into next year's tariff",
                " / ".join(f"{v:.0%}" for v in psi.values()),
                "low / **mid** / high",
            ),
            ("tariff.pass_through_cost_reflective", "The same, cost-reflective tariffs", "100%", ""),
            ("tariff.annual_change_limit_krw_kwh", "Largest change in one year", None, "KRW/kWh"),
            ("tariff.cpi_weight", "Weight of electricity in the CPI", "1.55%", ""),
            ("tariff.cpi_multiplier", "Direct and indirect price effect", None, "x"),
            ("tariff.cpi_threshold", "CPI effect that slows pass-through", "0.3", "points"),
            ("tariff.cpi_damping", "Pass-through after crossing it", None, "x"),
            ("tariff.rebate_rate", "Industry rebate (K7)", "50%", "of the tariff rise since 2025"),
            ("tariff.rebate_sales_share", "Eligible industry", "30%", "of sales"),
        ]
    )
    bank = a["policy_bank"]
    out += ["## Policy bank", ""]
    out += r.parameters(
        [
            ("policy_bank.kepco_stake", "Stake in KEPCO", "32.9%", ""),
            ("policy_bank.equity_eok", "Equity", num(bank["equity_eok"] / 1e4), "trn KRW"),
            (
                "policy_bank.risk_weighted_assets_eok",
                "Risk-weighted assets",
                num(bank["risk_weighted_assets_eok"] / 1e4),
                "trn KRW",
            ),
            ("policy_bank.capital_ratio_floor", "Capital ratio floor", "13%", ""),
            (
                "policy_bank.other_profit_eok",
                "Profit without the KEPCO stake",
                num(bank["other_profit_eok"] / 1e4),
                "trn KRW/year",
            ),
        ]
    )
    out += ["## General settings", ""]
    out += r.parameters(
        [
            ("years.snapshots", "Solution years", ", ".join(str(y) for y in a["years"]["snapshots"]), ""),
            ("years.ledger_start", "First ledger year", "2026", ""),
            ("years.ledger_end", "Last ledger year", "2035", ""),
            ("discounting.base_year", "Base year of present values", "2026", ""),
            ("discounting.rates", "Discount rates", " / ".join(f"{v:.1%}" for v in a["discounting"]["rates"]), "real"),
        ]
    )
    missing = set(r.entries) - r.shown
    if missing:
        raise ValueError(f"not shown in docs/assumptions.md: {sorted(missing)}")

    rows = []
    for sid, s in sources().items():
        title = f"[{s['title']}]({s['link']})" if s["link"] else s["title"]
        rows.append([f"`{sid}`", title, s["publisher"], s["date"], s["note"]])
    out += ["## Sources", "", *table(["Id", "Title", "Publisher", "Date", "Note"], rows, "lllll")]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------- scenarios.md
DEMAND_CASES = [
    ["D0", "Announced schedule and locations, no flexibility"],
    ["D1", "Half of the load arrives two years later"],
    ["D2", "25% of data-centre load can shift within eight hours"],
    ["D3", "D1 and D2, and half of capital-area data centres move to provinces with grid headroom"],
]


def _settings(s: dict) -> str:
    out = [] if s["new_load"] else ["no new loads"]
    if s["capped"]:
        out.append("emissions caps")
    if s["carbon_path"]:
        scale = s["carbon_path"].get("scale", 1)
        out.append(f"carbon price from `{s['carbon_path']['from']}`" + (f" x {scale}" if scale != 1 else ""))
    if s["grid_mode"] == "fixed":
        out.append("no paid grid expansion")
    if s["demand_case"] != "D0":
        out.append(f"demand case {s['demand_case']}")
    if s["days"] != 13:
        out.append(f"{s['days']} days")
    if s["wacc_shock"]:
        out.append(f"cost of capital +{s['wacc_shock'] * 100:.1f} points")
    for key, v in s["changes"].items():
        text = ", ".join(f"{y}: {x:g}" for y, x in v.items()) if isinstance(v, dict) else f"{v:g}"
        out.append(f"`{key}` = {text}")
    if s["dispatch_from"]:
        out.append(f"power system of `{s['dispatch_from']}`")
    return "; ".join(out) or "current rules"


def scenarios_md() -> str:
    a, runs = assumptions.load(), scenarios.all_scenarios()
    bundles = a["bundles"]
    marks = [[v[0].upper() + v[1:], *("●" if b[k] else "" for b in bundles.values())] for k, v in SWITCHES.items()]
    out = [
        "# Scenarios",
        "",
        f"{len(runs)} runs in {len(scenarios.sets())} sets. They are defined in [`src/kpfm/scenarios.yaml`](../src/kpfm/scenarios.yaml); this page is generated from it.",
        "",
        "## Policy bundles",
        "",
        *table(["Instrument", *bundles], marks, "l" * (len(bundles) + 1)),
        "How each instrument enters the model is described in [model.md](model.md#3-cost-of-capital-and-policy-bundles).",
        "",
        "## Demand cases",
        "",
        *table(["Case", "Definition"], DEMAND_CASES, "ll"),
        "## Runs",
        "",
    ]
    for name, about in scenarios.sets().items():
        members = {rid: s for rid, s in runs.items() if s["set"] == name}
        settings = {_settings(s) for s in members.values()}
        out += [f"### `{name}`", "", about, ""]
        if len(settings) == 1:  # same settings throughout: one line instead of a table
            out += [f"Runs: {', '.join(f'`{x}`' for x in members)}. Settings: {settings.pop()}.", ""]
        else:
            rows = [[f"`{rid}`", s["bundle"] or "none", _settings(s)] for rid, s in members.items()]
            out += table(["Run", "Bundle", "Settings"], rows, "lll")
    out += [
        "Institutional ledgers are calculated for " + ", ".join(f"`{x}`" for x in scenarios.ledger_runs()) + ".",
        "",
    ]
    return "\n".join(out)


# ---------------------------------------------------------------------------------------------- results.md and figures
BUNDLES = [f"K{i}" for i in range(8)]
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA, YELLOW, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#9c9c9c"


def _published(name: str, index) -> pd.DataFrame:
    return pd.read_csv(RESULTS / name).set_index(index)


def _axes(columns: int, size: tuple[float, float], **kw):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.family": ["Liberation Sans", "DejaVu Sans"],
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.edgecolor": GRID,
            "axes.titlesize": 11,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "svg.hashsalt": "kpfm",
        }
    )
    fig, axes = plt.subplots(1, columns, figsize=size, layout="constrained", **kw)
    axes = [axes] if columns == 1 else list(axes)
    for ax in axes:
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0, pad=7)
        ax.set_axisbelow(True)
    return fig, axes


def _save(fig, name: str) -> None:
    import matplotlib.pyplot as plt

    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, metadata={"Date": None}, facecolor="white")
    plt.close(fig)


def figure_headline() -> None:
    runs, table_ = _published("runs.csv", ["run", "year"]), _published("comparison.csv", "run")
    fig, (left, right) = _axes(2, (10, 3.9), width_ratios=[1, 1.15])
    years = [2027, 2030, 2035]
    line = lambda r: [runs.at[(r, y), "co2_mt"] for y in years]  # noqa: E731
    contracts = pd.DataFrame([line(f"K{i}") for i in range(1, 7)])
    left.fill_between(years, contracts.min(), contracts.max(), color=BLUE, alpha=0.25, linewidth=0)
    left.plot(years, contracts.mean(), color=BLUE, linewidth=2)
    for r, color in (("REF", GREY), ("S1", MUTED), ("K0", ORANGE)):
        left.plot(years, line(r), color=color, linewidth=2, linestyle="--" if r == "REF" else "-")
    for text, y in (
        ("Current rules (S1)", line("S1")[-1]),
        ("S1 without new loads", line("REF")[-1]),
        ("K0", line("K0")[-1] + 2),
        ("K1-K7", contracts.mean().iloc[-1] - 5),
    ):
        left.text(2035.2, y, text, va="center", color=INK, fontsize=9)
    left.set(title="Coal and LNG emissions (Mt CO₂)", xlim=(2026.8, 2038.2), ylim=(0, 200), xticks=years)
    left.grid(axis="y", color=GRID, linewidth=0.8)

    names = BUNDLES[1:]
    social, investor = (table_.loc[names, f"diff_cost_{b}with_emissions_trn"] for b in ("", "investor_"))
    for i, k in enumerate(names):
        right.barh(i - 0.19, social[k], 0.34, color=BLUE, label="Social cost basis" if i == 0 else None)
        right.barh(i + 0.19, investor[k], 0.34, color=YELLOW, label="Investor cost basis" if i == 0 else None)
        for offset, v in ((-0.19, social[k]), (0.19, investor[k])):
            right.text(
                v + (0.15 if v >= 0 else -0.15),
                i + offset,
                signed(v),
                va="center",
                ha="left" if v >= 0 else "right",
                fontsize=9,
            )
    right.axvline(0, color=MUTED, linewidth=0.8)
    right.set(
        title="Cost including emissions, difference to K0\n(trn KRW, 2027-35)",
        xlim=(-13, 3.5),
        yticks=range(len(names)),
        yticklabels=names,
    )
    right.invert_yaxis()
    right.tick_params(axis="y", labelcolor=INK)
    right.set_xticks([])
    right.spines["bottom"].set_visible(False)
    right.legend(frameon=False, loc="upper center", ncols=2, fontsize=9, bbox_to_anchor=(0.45, 0.0))
    _save(fig, "headline.svg")


def figure_capacity() -> None:
    t = _published("comparison.csv", "run")
    names = ["S1", *BUNDLES[:7]]
    parts = (
        ("solar", YELLOW, "Solar"),
        ("wind", BLUE, "Onshore wind"),
        ("offshore", AQUA, "Offshore wind"),
        ("battery", ORANGE, "Battery"),
        ("lng", GREY, "LNG"),
    )
    fig, (ax,) = _axes(1, (9, 3.7))
    start = pd.Series(0.0, index=names)
    for tech, color, label in parts:
        v = t.loc[names, f"new_{tech}_2035_gw"]
        ax.barh(names, v, 0.62, left=start, color=color, label=label, edgecolor="white", linewidth=1.5)
        for i, r in enumerate(names):
            if v[r] >= 5:
                ax.text(
                    start[r] + v[r] / 2,
                    i,
                    num(v[r], 0),
                    ha="center",
                    va="center",
                    fontsize=9,
                    color=INK if color in (YELLOW, ORANGE, AQUA) else "white",
                )
        start += v
    ax.set(title="New capacity by 2035, on top of the national plan (GW)", xticks=[])
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.invert_yaxis()
    fig.legend(frameon=False, ncols=5, loc="outside lower left", fontsize=9)
    _save(fig, "capacity.svg")


def figure_kepco() -> None:
    t = _published("ledger.csv", ["run", "year"])
    fig, axes = _axes(2, (10, 3.6))
    lines = (("K0", ORANGE), ("K3", BLUE), ("K5", AQUA), ("K7", INK))
    for ax, column, title, limits in (
        (axes[0], "kepco_bonds_trn", "KEPCO bonds, year end (trn KRW)", (70, 95)),
        (axes[1], "tariff_krw_kwh", "Average tariff (KRW/kWh)", (165, 195)),
    ):
        ends = {}
        for r, color in lines:
            s = t.loc[r, column]
            ax.plot(s.index, s, color=color, linewidth=2)
            ends[r] = s.iloc[-1]
        gap, last = (limits[1] - limits[0]) * 0.055, -1e9
        for r in sorted(ends, key=ends.get):
            last = max(ends[r], last + gap)
            ax.text(2035.2, last, r, va="center", fontsize=9)
        ax.set(title=title, ylim=limits, xlim=(2025.8, 2035.9), xticks=[2026, 2029, 2032, 2035])
        ax.grid(axis="y", color=GRID, linewidth=0.8)
    _save(fig, "kepco.svg")


def results_md() -> str:
    t, ledger = _published("comparison.csv", "run"), _published("ledger_summary.csv", "run")
    names = ["REF", "S1", *BUNDLES]
    power = [
        ("Emissions 2035 (Mt CO₂)", "co2_2035_mt", 1),
        ("Emissions 2027-35 (Mt CO₂)", "co2_2027_2035_mt", 0),
        ("New solar 2035 (GW)", "new_solar_2035_gw", 1),
        ("New onshore wind 2035 (GW)", "new_wind_2035_gw", 1),
        ("New offshore wind 2035 (GW)", "new_offshore_2035_gw", 1),
        ("New batteries 2035 (GW)", "new_battery_2035_gw", 1),
        ("New LNG 2035 (GW)", "new_lng_2035_gw", 1),
        ("Paid grid expansion 2035 (GW)", "grid_onshore_2035_gw", 1),
        ("System cost, social basis (trn KRW)", "cost_social_trn", 1),
    ]
    cost = [
        ("System cost, social basis", "diff_cost_social_trn"),
        ("Including emissions, social basis", "diff_cost_with_emissions_trn"),
        ("Including emissions, present value at 4.5%", "diff_cost_with_emissions_pv_4.5pct_trn"),
        ("Including emissions, investor basis", "diff_cost_investor_with_emissions_trn"),
    ]
    payers = [
        ("Existing electricity users: bills", "consumer_bill_total_trn"),
        ("New large users: bills and connections", "new_user_bill_total_trn"),
        ("Government: net spending", "gov_net_spending_total_trn"),
        ("KEPCO: net income", "kepco_net_income_total_trn"),
        ("KEPCO: bonds, end of 2035", "kepco_bonds_2035_trn"),
        ("KEPCO: highest excess over bond limit", "kepco_over_limit_max_trn"),
    ]
    sensitivity = []
    for label, base, others in (
        ("Main comparison", "K0", ["K3", "K5"]),
        ("25 representative days", "K0_d25", ["K3_d25", "K5_d25"]),
        ("Higher limit on long-distance transmission", "K0_g4", ["K3_g4", "K5_g4"]),
        ("Cost of capital +1.7 points", "K0_shock_rs", ["K3_shock_rs", "K5_shock_rs"]),
        ("Carbon price from K3 instead of K0", "K0_cpK3", ["K3_cpK3", "K5_cpK3"]),
        ("Government grid finance at 6.0%", "K0", ["K3", "K5_pub6"]),
    ):
        sensitivity.append(
            [
                label,
                *(num(t.at[r, "co2_2035_mt"]) for r in (base, *others)),
                *(signed(t.at[r, "diff_cost_with_emissions_trn"]) for r in others),
            ]
        )
    k = t.loc[BUNDLES]
    # The statements below are fixed text, so stop if new results contradict them.
    social, investor = k["diff_cost_with_emissions_trn"], k["diff_cost_investor_with_emissions_trn"]
    assert (social[["K1", "K2"]] > 0).all() and (social[BUNDLES[3:]] < 0).all() and (investor[BUNDLES[1:]] < 0).all()
    assert (ledger.loc[BUNDLES, "kepco_over_limit_max_trn"] > 0).all()
    assert ledger.at["K5", "consumer_bill_total_trn"] < ledger.at["K0", "consumer_bill_total_trn"]
    assert abs(t.at["K5_pub6", "cost_social_trn"] - t.at["K3", "cost_social_trn"]) < 1e-6
    out = [
        "# Results",
        "",
        "Results of the published runs. The tables behind this page are in [`results/`](../results/). They follow from the assumptions in "
        "[assumptions.md](assumptions.md), many of which have weak evidence, and should be read as comparisons between bundles, not as forecasts. "
        "[limitations.md](limitations.md) lists what to keep in mind.",
        "",
        "REF is the system without new loads and S1 adds them; both follow current rules without a cap or a higher carbon price. K0-K7 are the policy bundles in "
        "[scenarios.md](scenarios.md). All of them face the same carbon price, derived from an emissions cap of 78 Mt in 2035 under K0.",
        "",
        "![Emissions and cost by bundle](figures/headline.svg)",
        "",
        "## Power system",
        "",
        *table(["", *names], [[label, *(num(t.at[r, c], d) for r in names)] for label, c, d in power]),
        f"- New loads add {num(t.at['S1', 'co2_2035_mt'] - t.at['REF', 'co2_2035_mt'], 0)} Mt of emissions in 2035 under current rules, almost all from LNG.",
        f"- With the common carbon price, emissions in 2035 fall to {num(k['co2_2035_mt'].min(), 0)}-{num(k['co2_2035_mt'].max(), 0)} Mt. Bundles that lower the cost of capital replace solar and LNG with onshore wind.",
        "- K7 has the power system of K6. The two differ in tariffs only.",
        "",
        "![New capacity by 2035](figures/capacity.svg)",
        "",
        "## Cost",
        "",
        "Difference to K0, trn KRW, 2027-35, undiscounted unless stated:",
        "",
        *table(["", *BUNDLES[1:]], [[label, *(signed(t.at[r, c]) for r in BUNDLES[1:])] for label, c in cost]),
        "- **On a social basis, bundles with long-term contracts (K3-K7) cost less than K0 once emissions are valued; K1 and K2 cost more.** Lower risk under contracts counts as a saving, "
        "whereas subsidies and policy finance only shift cost.",
        "- **On an investor basis every bundle is cheaper than K0.** Where the investor saves more than society, someone else carries the difference.",
        "- The advantage of K5 over K3 comes entirely from the assumed 4.5% rate for government grid finance.",
        "",
        "## Who pays",
        "",
        "Totals for 2026-35, trn KRW. The first column is K0; the others are differences to K0. Negative net spending means that government receives more than it spends, because of allowance auctions.",
        "",
        *table(
            ["", "K0", *BUNDLES[1:]],
            [
                [label, num(ledger.at["K0", c]), *(signed(ledger.at[r, c] - ledger.at["K0", c]) for r in BUNDLES[1:])]
                for label, c in payers
            ],
        ),
        "- KEPCO exceeds its bond limit in every bundle once the limit returns from five to two times capital and reserves in 2028.",
        "- K5 moves grid investment from KEPCO to government and lowers bills. K7 reduces KEPCO's bonds through faster pass-through to tariffs.",
        "",
        "![KEPCO bonds and tariff](figures/kepco.svg)",
        "",
        "## Sensitivity",
        "",
        "Emissions in 2035 (Mt CO₂) and cost including emissions on the social basis, difference to K0 under the same settings (trn KRW, 2027-35):",
        "",
        *table(["Setting", "K0 emissions", "K3 emissions", "K5 emissions", "K3 cost", "K5 cost"], sensitivity),
        f"The common carbon price lies at a switching point between coal and LNG in 2027 and 2030. A price 1% lower raises K0 emissions in 2030 from {num(t.at['K0', 'co2_2030_mt'], 0)} to "
        f"{num(t.at['K0_p99', 'co2_2030_mt'], 0)} Mt (`K0_p99`), while emissions in 2035 hardly change. Results for 2027 and 2030 are therefore less robust than those for 2035.",
        "",
    ]
    return "\n".join(out)


def pages() -> dict[Path, str]:
    docs = ROOT / "docs"
    return {
        REGISTER_CSV: register_csv(),
        docs / "assumptions.md": assumptions_md(),
        docs / "scenarios.md": scenarios_md(),
        docs / "results.md": results_md(),
    }


def main() -> None:
    for file, text in pages().items():
        file.write_text(text, encoding="utf-8")
    figure_headline()
    figure_capacity()
    figure_kepco()


if __name__ == "__main__":
    main()
