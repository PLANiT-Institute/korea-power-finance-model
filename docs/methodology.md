# Method

[한국어](methodology.ko.md)

## 1. Power system

`network.py`, `optimise.py`. For each year (2027, 2030, 2035) the model minimises the yearly cost of new plants, grid
expansion, fuel, allowances and unserved energy. Years are solved one after the other: what was built stays, and later
years are not foreseen.

**Space and time.** 17 provinces, linked by transport capacities (no power-flow physics). A year is represented by 13
days of 24 hours: one per month, chosen as the day closest to the month's mean demand, plus the day of the annual peak.
Wind and solar are scaled so that their mean over the chosen days equals the annual mean. Storage returns to the same
level at the end of each day.

**Demand.** Baseline demand follows the national plan and the hourly and provincial pattern of the network data. New
semiconductor and data-centre loads are added on top, as a constant load that rises to its peak on the peak day. The
reference assumes that 75% of the announced load is built.

**Supply.** Existing and planned plants are fixed. The model can add solar, onshore and offshore wind, LNG plants and
four-hour batteries. Planned solar and wind lose some output to bottlenecks inside provinces.

**Grid expansion.** New solar and wind in a region are limited by what the grid can host. The limit can be raised at a
cost, in tiers:

| Tier | Meaning | Limit in 2035, multiple of the hosting limit | Cost, trillion KRW per GW |
|---|---|---|---|
| t0 | Access reform | 0.5 | 0.35 |
| t1 | Substations and distribution | 1.0 | 0.7 |
| t2 | Long-distance transmission | 0.5 | 1.4 |
| offshore | Shared offshore connection | 1.0 | 1.0 |

These costs and limits are assumptions. Lead times appear as a limit of zero in early years.

**Cost of capital.** Policy bundles act on investment through the cost of capital of new solar and wind
(`finance.wacc_investor`): from 6.52% (K0) to 4.1% (K4), in real terms. Batteries (7%) and LNG plants (6%) do not change.
Grants act in the ledgers only, not on what is built.

**Emissions.** Two set-ups:

- *Capped* runs limit coal and LNG emissions to 172.0, 145.9 and 78.0 Mt in 2027, 2030 and 2035.
- *Common carbon price* runs have no cap. All bundles pay the shadow price of the caps in `K0_cap` plus the current
  allowance price. This is the main comparison.

78 Mt is our translation of the official power-sector range of about 70-88 Mt to coal and LNG generation. It is on the
lenient side and is not an official target for this scope. The 2027 cap is stricter than the official path.

## 2. Cost measures

`analyze.py`. Costs are summed over 2027-2035 with linear interpolation, without allowance payments, which are
transfers. New plants are valued three ways:

| Column | Cost of capital of new solar and wind | Use |
|---|---|---|
| `cost_social` | Risk reduction through contracts counts; subsidies, policy loans, guarantees and foreign capital do not | Cost to society |
| `cost_common` | The same in all scenarios | Checks how much of a difference is financing |
| `cost_investor` | What the investor pays | Ledgers |

`cost_with_emissions` adds emissions valued at the common carbon price. Present values use 2.0, 4.5 and 5.5%.

## 3. Ledgers

`settlement.py`, `ledger.py`. Constant 2025 prices, 2026-2035.

- **Purchase cost.** KEPCO's cost in the reference run without new loads comes from the wholesale price and unit prices
  by source, fitted to 2021-2025. A scenario adds its extra system cost and its change in auctioned allowances. This is
  a cost-recovery rule, not a market simulation.
- **Tariff.** A share of last year's cash shortfall is passed on (60%; 100% in K7), with at most 20 KRW/kWh change per
  year. This limit is our assumption. The actual rule is a band of +/-5 KRW/kWh on the fuel-cost adjustment rate.
- **Bonds.** KEPCO keeps minimum cash and issues bonds for the rest. Bonds are compared with the legal limit: five times
  capital and reserves to 2027, two times from 2028.
- **Grid for new loads** is paid by the new users in every bundle. Hosting expansion is paid by KEPCO, or by government in K5.
- **Grants** (K1, K4) are the smallest share that satisfies lenders and gives a net present value of zero, up to 60%.
- **Policy bank.** Its capital falls with its share of KEPCO's losses; government tops it up when the capital ratio
  falls below the floor.
- **Government** also pays interest support and the K7 rebate, and receives auction revenue.

Two values are fitted so that the ledger without new loads meets KEPCO's published 2027 plan (`kpfm calibrate`).

There is no feedback from tariffs to demand or to the wider economy.
