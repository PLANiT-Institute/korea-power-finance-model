# Data and assumptions

Every number that enters the model is listed here, with its unit and the evidence behind it. The page is generated from [`data/inputs/assumptions.yaml`](../data/inputs/assumptions.yaml); a machine-readable register is in [`data/register/assumptions.csv`](../data/register/assumptions.csv).

Money is in constant 2025 prices; interest rates and costs of capital used for investment are real. trn = trillion (10¹²), bn = billion (10⁹).

**Contents:** [Evidence](#evidence) · [Demand](#demand) · [Existing and planned supply](#existing-and-planned-supply) · [Technology and fuel costs](#technology-and-fuel-costs) · [Grid](#grid) · [Cost of capital](#cost-of-capital) · [Project finance](#project-finance) · [Emissions](#emissions) · [Power purchase](#power-purchase) · [KEPCO](#kepco) · [Tariffs](#tariffs) · [Policy bank](#policy-bank) · [General settings](#general-settings) · [Sources](#sources)

## Evidence

| Status | Meaning | Inputs |
|---|---|---:|
| **Observed** | taken from an official or primary publication | 23 |
| **Reported** | taken from press or secondary reports of a plan that is not final | 3 |
| **Estimated** | calculated from published figures, with a method choice | 13 |
| **Assumed** | empirical value set by judgement; no direct source, or only an indirect one | 80 |
| **Design** | scenario or model set-up choice, not a claim about the real world | 24 |

64 of the 80 assumed inputs have no source, not even an indirect one. The results depend most on these:

| Input | Why it matters | Evidence |
|---|---|---|
| Grid-expansion cost, limits and lead times | Decide how much solar and wind can connect | No Korean source; press figures for one HVDC project |
| Cost of capital with and without contracts | Main channel from policy to investment | British estimates and one Korean project |
| Effect of guarantees, policy loans and foreign capital | Separates K1, K2, K4 and K6 from K3 | None |
| Public (4.5%) against KEPCO (6.0%) grid finance | Only reason K5 builds more than K3 | Assumption; `K5_pub6` removes it |
| Realised share of announced new loads (75%) | Scales the demand shock | Scenario choice |

## Demand

**Baseline generation requirement** (TWh), without the new loads. Estimated (BP11, BP12_DRAFT).

| 2025 | 2030 | 2035 | 2040 |
|---:|---:|---:|---:|
| 603.0 | 642.6 | 681.3 | 707.0 |

Generation needed for baseline demand, without the large new loads. 2040 = reported 657.6 TWh consumption in the draft 12th plan x 1.075 (2038 generation/consumption ratio of the 11th plan). 2030 and 2035 follow the 11th plan path because the draft gives no value.

**New large loads**

|  | Semiconductors | Data centres | Unit | Basis |
|---|---:|---:|---|---|
| Announced load in 2040 | 21 | 8 | GW | Reported (BP12_DRAFT, PRESS_CLUSTERS) |
| Load factor | 0.85 | 0.8 |  | Assumed (BP11) |
| First year | 2027 | 2026 |  | Assumed (PRESS_CLUSTERS) |

**Location of new loads** (share). Assumed.

|  | Gyeonggi | Chungbuk | Jeonnam | Seoul | Incheon | Chungnam | Gyeongbuk | Jeonbuk |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Semiconductors | 85% | 5% | 10% |  |  |  |  |  |
| Data centres | 30% |  | 25% | 10% | 5% | 10% | 10% | 10% |

**Realisation, flexibility and demand cases** (cases D0-D3 are defined in [scenarios.md](scenarios.md#demand-cases))

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Year the announced load is reached | 2040 |  | Assumed | Linear ramp from the first year. |
| Realised share of announced load | 50% / 75% / 100% | low / **mid** / high | Design | A scenario choice, not a probability. All published runs use mid. |
| Flexible data-centre load | 0% / 10% / 25% | **none** / some / high | Design | Cases D0 and D1 use none, D2 and D3 high. |
| Shifting window | 8 | h | Design | Modelled as loss-free storage. |
| Delayed share (D1, D3) | 50% | of load | Design | Applies to both segments. |
| Delay (D1, D3) | 2 | years | Design | Applies to the delayed share only. |
| Relocated share (D3) | 50% | of capital-area data centres | Design | National load is unchanged. |
| Relocation from (D3) | Seoul, Gyeonggi, Incheon |  | Design | Capital area. |
| Relocation to (D3) | Jeonnam 35%, Jeonbuk 15%, Gyeongbuk 20%, Gangwon 15%, Chungnam 15% |  | Design | Provinces with grid headroom. |
| Generation in 2023 | 588.0 | TWh | Observed (BP11) | National generation in 2023, used for the ratio of KEPCO purchases to generation. |

## Existing and planned supply

**Planned capacity** (GW), taken as given. Reported (BP12_DRAFT, BP11).

| Year | Nuclear | Coal | LNG | Solar | Wind | Other renewables | Fuel cells | Pumped hydro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025 | 26.0 | 37.0 | 47.6 | 31.0 | 3.0 | 3.0 | 1.8 | 4.8 |
| 2030 | 28.9 | 31.7 | 58.8 | 87.0 | 10.0 | 3.0 | 2.9 | 5.2 |
| 2035 | 31.7 | 25.8 | 65.3 | 125.0 | 34.0 | 4.0 | 3.6 | 8.5 |
| 2040 | 35.2 | 15.0 | 69.2 | 155.0 | 61.0 | 4.0 | 4.0 | 10.4 |

Planned fleet. Renewables follow press reports of the draft 12th plan. Coal, LNG, pumped hydro and new energy were not published, so the 11th plan path is used. The 2035 solar/wind split lies between the 2030 and 2040 values and is an assumption.

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Capacity factor of new plants | 13.5% / 24.0% / 33.0% | solar / onshore / offshore wind | Assumed (BP11) | Annual capacity factors of new plants. Solar and onshore wind are back-calculated from 11th plan generation; offshore wind is an assumption. |
| Hourly availability | 85% / 92% / 50% / 90% | coal / LNG / other renewables / fuel cells | Assumed | Maximum hourly output of dispatchable units. The nuclear limit comes from the network data. |
| Minimum output of fuel cells | 70% | of capacity | Estimated (BP11) | Fuel cells run under renewable obligations: 18.7 TWh from 2.9 GW in 2030 is about 0.74. |
| Maximum hourly wind output | 95% | of capacity | Assumed | Upper limit on hourly wind output after scaling the profile to the target capacity factor. |
| Capacity in the 2038 plan | 77.2 / 40.7 | GW, solar / wind | Observed (BP11) | 11th plan 2038 capacity. Scales the within-province congestion factors with deployment. |
| Location of coal plants in 2025 | Chungnam 49%, Gyeongnam 21%, Gangwon 14%, Incheon 13%, Gyeongbuk 2%, Jeonnam 1% |  | Assumed | Approximate location of coal plants in 2025. Moves linearly to the network-data distribution in 2038. |

## Technology and fuel costs

**New plants**: capital cost in thousand KRW per kW. Assumed (NREL_ATB); rounded and adjusted for Korea.

| Technology | 2027 | 2030 | 2035 | Life (years) | Fixed O&M (% of capex per year) |
|---|---:|---:|---:|---:|---:|
| Solar | 1,150 | 1,000 | 850 | 25 | 1.5% |
| Onshore wind | 3,200 | 3,000 | 2,800 | 25 | 2.5% |
| Offshore wind | 6,000 | 5,300 | 4,600 | 25 | 3.0% |
| LNG | 1,300 | 1,300 | 1,300 | 30 | 2.5% |
| Battery, power (per kW) | 350 | 300 | 250 | 15 | 2.0% |
| Battery, energy (per kWh) | 350 | 280 | 220 | 15 | 2.0% |

Batteries store 4 hours at 88% round-trip efficiency; pumped hydro stores 6 hours at 75%.

**Operating cost and emissions.** Assumed (NREL_ATB). Fuel cost is derived from the prices below.

| Technology | Heat rate (MMBtu/MWh) | Fuel (KRW/kWh) | Variable O&M (KRW/kWh) | Total (KRW/kWh) | CO₂ (t/MWh) |
|---|---:|---:|---:|---:|---:|
| Nuclear |  | 8.0 | 3.0 | 11.0 |  |
| Coal | 9 | 58.2 | 4.0 | 62.2 | 0.82 |
| LNG | 6.8 | 114.2 | 3.5 | 117.7 | 0.37 |
| Other renewables |  |  | 20.0 | 20.0 |  |
| Fuel cells |  |  | 120.0 | 120.0 | 0 |

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| LNG import price | 12 | USD/MMBtu | Assumed | Constant over all years. |
| Steam coal price | 110 | USD/t | Assumed | Constant over all years. |
| Heat content of coal | 23.8 | MMBtu/t | Assumed | 6,000 kcal/kg. |
| Nuclear fuel | 8 | KRW/kWh | Assumed | Constant over all years. |
| Exchange rate | 1,400 | KRW/USD | Assumed | Constant over all years. |
| Value of unserved energy | 10,000 | KRW/kWh | Design | Set high enough to prevent planned shortages. |

## Grid

**Hosting limits** (GW): cumulative new solar and wind that can connect without paid expansion. Estimated (GRID_PLAN_2026, BP12_DRAFT); offshore: assumed.

| Year | Seoul | Chung | Yeong | Honam | Offshore wind |
|---|---:|---:|---:|---:|---:|
| 2027 | 1.0 | 1.5 | 2.0 | 1.0 | 0.5 |
| 2030 | 1.0 | 1.5 | 2.0 | 12.9 | 3.0 |
| 2035 | 4.0 | 6.0 | 8.0 | 17.0 | 10.0 |

Regions: **Seoul** = Gyeonggi, Seoul, Incheon; **Chung** = Daejeon, Sejong, Chungnam, Chungbuk; **Yeong** = Gangwon, Gyeongnam, Gyeongbuk, Daegu, Busan, Ulsan; **Honam** = Gwangju, Jeonnam, Jeonbuk, Jeju.

Cumulative new solar and onshore wind that can connect without expansion, on top of planned plants. Honam 2030 = announced extra hosting capacity minus planned growth. The other 2030 values are held at the 2027 assumption because a cumulative limit cannot fall. 2027 and 2035 are assumptions.

**Expansion tiers.** Assumed (PRESS_HVDC, ACER_2026).

| Tier | Limit 2027 | Limit 2030 | Limit 2035 | Cost (trn KRW/GW) | Annualised at 6% (bn KRW/GW/year) |
|---|---:|---:|---:|---:|---:|
| Access reform | 50% | 50% | 50% | 0.35 | 23.3 |
| Substation and distribution | 0% | 50% | 100% | 0.70 | 46.5 |
| Long-distance transmission | 0% | 0% | 50% | 1.40 | 93.0 |
| Offshore connection | 0% | 0% | 100% | 1.00 | 66.5 |

Limits are multiples of the hosting limit in the same region and year.

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Rate, KEPCO-financed grid | 6.0% | real | Assumed | Rate for annualising grid investment when KEPCO finances it. Equal to financing.wacc_thermal; a shock to that rate shifts it by the same amount. |
| Rate, government-financed grid | 4.5% | real | Assumed (KDI_PFS) | Rate when government finances the grid (bundle K5), set equal to the social discount rate. That government finance is cheaper than KEPCO finance is an assumption and the reason K5 builds more grid. |
| Life of grid assets | 40 | years | Assumed | Life of grid assets. |
| Usable inter-provincial capacity | 50% | of thermal rating | Assumed | Share of the summed thermal capacity between provinces that can be used, to allow for parallel flows and N-1 security. |
| Inter-provincial build-out | 70% to 100% | 2023 to 2038 | Assumed | Inter-province capacity rises linearly from 70% (2023) to 100% (2038) of the network data. |
| Offshore limit by region | Honam 60%, Yeong 40% |  | Assumed | Regional split of the offshore connection limit. |
| Provinces with offshore wind | Jeonnam, Jeonbuk, Jeju, Ulsan, Busan, Gyeongbuk, Gangwon |  | Assumed | Provinces where new offshore wind can be built. |
| Transmission for new loads, 2026-35 | 3.2 / 6.0 | trn KRW, Yongin / Honam | Estimated (NABO_2026) | Transmission built for the new loads. Under every policy bundle the users pay for it. Yongin spending is published; the Honam total and its timing are assumptions. |

## Cost of capital

**New solar and wind** (real, after equations 10 and 11 of [model.md](model.md#3-cost-of-capital-and-policy-bundles)). Deductions in percentage points.

| Bundle | Starting point | Interest support | Policy loan, guarantee | Foreign capital | Investor | Social |
|---|---:|---:|---:|---:|---:|---:|
| K0 | 6.52% |  |  |  | **6.52%** | 6.52% |
| K1 | 6.52% | -1.40 |  |  | **5.12%** | 6.52% |
| K2 | 6.52% |  | -1.10 |  | **5.42%** | 6.52% |
| K3 | 5.50% |  |  |  | **5.50%** | 5.50% |
| K4 | 5.50% | -1.40 |  |  | **4.10%** | 5.50% |
| K5 | 5.50% |  |  |  | **5.50%** | 5.50% |
| K6 | 5.50% |  |  | -0.50 | **5.00%** | 5.50% |
| K7 | 5.50% |  |  | -0.50 | **5.00%** | 5.50% |

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| With a long-term contract | 5.5% | real | Assumed (CEPA_2025, LEE_PARK_2025) | New solar and wind with a long-term contract. Lies between a Korean fixed-price offshore wind case (about 3.6% real) and British CfD hurdle rates. |
| Merchant | 7.0% | real | Assumed (CEPA_2025) | New solar and wind selling at spot prices without a long-term contract: 5.5% + 1.5 points. The evidence range for the gap is 0.8 to 3.0 points and comes from Great Britain. |
| Projects with a fixed price under current rules | 40% | of new projects | Estimated (KEA) | Share of new renewables that already hold a 20-year fixed-price contract under the RPS: auction awards / new solar, 2019-24 cumulative 39%. The yearly value varies between 2% and 109%. |
| Premium of these contracts | 0.3 | points | Assumed | Extra cost of capital of RPS fixed-price contracts over a contract for difference. |
| Batteries | 7.0% | real | Assumed | New batteries. The same in every bundle. |
| LNG plants | 6.0% | real | Assumed | New LNG plants under cost-recovery settlement. |
| Interest support | 2.0 | points on debt | Design | Interest support on project debt. |
| Policy loan | 0.4 | points | Assumed | Effect of concessional policy loans. |
| Credit guarantee | 0.7 | points | Assumed | Effect of a partial credit guarantee. Among the weakest-founded inputs. |
| Foreign capital | 0.5 | points | Assumed | Effect of foreign private capital when a long-term contract exists (K6, K7). |
| Contract risk that remains a social cost | 0% | of the reduction | Assumed | Share of the lower risk under contracts that stays a cost to society. 0 = the reduction is a real saving. |

## Project finance

Used in the ledgers for grants, interest support and policy-bank cost.

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Debt share | 70% | of capex | Assumed | Debt share in project finance. |
| Loan rate under current rules | 6.0% |  | Assumed | Project loan rate under current rules. |
| Loan tenor | 15 | years | Assumed | Loan tenor. |
| Debt-service coverage | 1.25 | ratio | Assumed | Debt-service coverage lenders require. |
| Loan-rate cut: contract | 1.0 | points | Assumed | Lower loan spread with contracted revenue. |
| Loan-rate cut: policy loan | 1.0 | points | Assumed | Rate cut on policy loans. |
| Loan-rate cut: guarantee | 1.0 | points | Assumed | Rate cut with a partial guarantee. |
| Guaranteed share | 50% | of debt | Design | Share of debt covered by the guarantee. |
| Expected loss on guarantees | 2% | of guaranteed debt | Assumed | Expected loss on guaranteed debt over its life. |
| Maximum grant | 60% | of capex | Design | Upper limit of the investment grant. |
| Period over which grants lower prices | 25 | years | Assumed | Period over which a grant lowers the generator's required revenue. |
| Capture price | 0.9 / 1 / 1 | solar / onshore / offshore wind | Assumed | Price received / average renewable purchase price. |

## Emissions

|  | 2027 | 2030 | 2035 | Basis |
|---|---:|---:|---:|---|
| Cap on coal and LNG (Mt CO₂) | 172.0 | 145.9 | 78.0 | Estimated (NDC_2035, BP11) |
| Common carbon price (KRW/t) | 105,908 | 123,344 | 246,231 | Model result: shadow price of the cap under K0 + current price |
| Price floor, K6 and K7 (KRW/t) | 30,000 | 50,000 | 80,000 | Design |
| Auctioned share, current law | 24% | 50% | 50% | Observed (KETS_PLAN4) |
| Auctioned share, K6 and K7 | 30% | 50% | 70% | Design |

Limit on coal and LNG generation in the capped runs. 2035: a translation of the official power-sector range of about 70-88 Mt to the model's coal and LNG scope. Within that scope it is on the lenient side, and it is not a central government target. 2030: the official figure for the whole power sector, which is wider than the model scope. 2027: linear from 210 Mt in 2023 and stricter than the official annual path.

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Current allowance price | 10,000 | KRW/t | Assumed (KRX_ETS) | Emissions allowance price under current rules. Close to 2024-25 market prices; the market price was 29,200 KRW/t in November 2026, so the value is low. |
| Auctioned share in 2026 | 15% |  | Observed (KETS_PLAN4) | Power-sector auctioning in 2026. |
| Auctioned share from 2030 | 50% |  | Observed (KETS_PLAN4) | Power-sector auctioning in 2030. Linear between 2026 and 2030; staying at 50% after 2030 is an assumption. |
| Penalty above the cap | 1,000,000 | KRW/t | Design | Penalty when a cap cannot be met. Not reached in any published run. |

## Power purchase

**KEPCO power purchases, volume (TWh) and unit price (KRW/kWh).** Observed (NABO_2026).

|  | 2021 | 2022 | 2023 | 2024 | 2025 | 2021 price | 2022 price | 2023 price | 2024 price | 2025 price |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nuclear | 150.2 | 167.3 | 171.5 | 179.1 | 174.9 | 56.3 | 52.6 | 55.1 | 66.4 | 79.1 |
| Coal | 188.6 | 185.7 | 178.7 | 161.1 | 164.1 | 97.8 | 156.7 | 139.9 | 143.5 | 137.8 |
| LNG | 166.0 | 161.4 | 155.6 | 164.8 | 160.0 | 121.9 | 239.9 | 215.0 | 176.1 | 158.4 |
| Oil | 2.1 | 1.3 | 0.7 | 0.1 | 0.2 | 217.0 | 303.8 | 357.4 | 452.1 | 384.9 |
| Pumped hydro | 3.7 | 3.7 | 3.8 | 4.7 | 4.4 | 140.3 | 277.8 | 241.1 | 209.2 | 197.9 |
| Renewables | 41.1 | 50.3 | 53.3 | 59.7 | 65.4 | 103.7 | 200.7 | 167.9 | 136.3 | 122.1 |
| Other | 2.9 | 2.1 | 2.6 | 2.9 | 3.6 | 94.4 | 199.7 | 164.7 | 131.0 | 113.4 |

**Drivers of the wholesale price**

|  | 2021 | 2022 | 2023 | 2024 | 2025 | Unit | Basis |
|---|---:|---:|---:|---:|---:|---|---|
| Wholesale price (SMP) | 94.34 | 196.65 | 167.11 | 128.39 | 112.72 | KRW/kWh | Observed (NABO_2026) |
| LNG import price | 10.6 | 19.8 | 14.6 | 12.4 | 11.8 | USD/MMBtu | Assumed |
| Exchange rate | 1,144 | 1,292 | 1,306 | 1,364 | 1,420 | KRW/USD | Assumed |
| Settlement adjustments | 4.23 | 4.15 | 3.61 | 4.51 | 5.26 | trn KRW | Observed (NABO_2026) |

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Response of SMP to the solar and wind share | -0.5 |  | Assumed | SMP falls 0.5% when the solar and wind share rises by one point. |
| Solar and wind share in 2025 | 9% | of generation | Assumed | Solar and wind share of generation in 2025. |
| Tariff of new large users | 1.05 | x average tariff | Assumed | Tariff of large industrial users / average tariff. |

## KEPCO

**Accounts** (trn KRW, separate statements). Observed (NABO_2026, DART_KEPCO).

|  | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---:|---:|---:|---:|---:|
| Revenue | 59.66 | 68.95 | 85.83 | 91.65 | 95.54 |
| of which electricity sales | 58.00 | 67.30 | 84.06 | 90.03 | 94.05 |
| Power purchases | 56.88 | 92.70 | 82.04 | 78.08 | 76.38 |
| Other cost of sales | 8.27 | 8.18 | 8.30 | 8.42 | 8.55 |
| Selling and administrative cost | 1.94 | 1.98 | 1.99 | 1.99 | 2.06 |
| Cash, year end | 0.43 | 0.48 | 1.47 | 0.29 | 0.29 |
| Bonds, year end | 38.07 | 70.58 | 79.61 | 75.60 | 73.53 |
| Reserves, year end | 42.68 | 17.71 | 14.31 | 14.88 | 21.12 |
| Sales (TWh) | 533.4 | 547.9 | 546.0 | 549.8 | 549.4 |
| Average tariff (KRW/kWh) | 108.1 | 120.5 | 152.8 | 162.9 | 170.4 |

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Paid-in capital | 3.21 | trn KRW | Observed (NABO_2026) | Paid-in capital. |
| Statutory bond limit | 5 / 2 | x capital and reserves, to 2027 / from 2028 | Observed (KEPCO_ACT, NABO_2026) | The temporary multiple of 5 ends after 2027 and the limit returns to 2. |
| Bond yield | 4.0% |  | Estimated (KOFIA) | Three-year KEPCO bond yield, 2026 average 3.96%. |
| Additional spread | 0.0 | points | Design | Extra spread; can be raised for sensitivity runs. |
| Average maturity | 4 | years | Assumed (NABO_2026) | Redemptions were about 26% of the balance in 2024 and 2025. |
| Minimum cash | 0.30 | trn KRW | Assumed (DART_KEPCO) | Close to year-end cash in 2024 and 2025. |
| Depreciation and other non-cash cost, 2025 | 5.52 | trn KRW/year | Estimated (DART_KEPCO) | Depreciation and other non-cash items that reproduce reported 2025 operating cash flow. |
| Dividends received | 0.98 | trn KRW/year | Estimated (DART_KEPCO) | 2015-2025 average, held constant. |
| Interest received | 0.09 | trn KRW/year | Observed (DART_KEPCO) | 2025 value, held constant. |
| Effective tax rate | 17% | of profit | Estimated (DART_KEPCO) | Effective rate in 2024 and 2025. Applies only in years with a profit. |
| Baseline investment | 10.62 | trn KRW/year | Estimated (NABO_2026, MOEF_PLAN) | Yearly investment without the new loads. Fitted together with opex_adjustment_eok. |
| Operating-cost adjustment | 1.74 | trn KRW/year | Estimated (NABO_2026, MOEF_PLAN) | Added to yearly cash operating cost so that the ledger without new loads meets the 2027 targets below. Fitted once and held fixed. `kpfm calibrate` repeats the fit on current runs. |
| Calibration targets for 2027 | 31.65 / 76.05 | trn KRW, capital and reserves / bonds | Estimated (MOEF_PLAN, NABO_2026) | Calibration targets. Equity = planned debt / planned debt ratio, used as a proxy for capital and reserves. |

## Tariffs

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Cash shortfall passed into next year's tariff | 30% / 60% / 100% | low / **mid** / high | Assumed | Share of KEPCO's cash shortfall passed into next year's tariff. Published runs use mid. |
| The same, cost-reflective tariffs | 100% |  | Design | Pass-through under cost-reflective tariffs (K7). |
| Largest change in one year | 20 | KRW/kWh | Assumed | Largest tariff change in one year, up or down. This is a modelling assumption and not an official rule. The actual rule keeps the fuel-cost adjustment rate within a band of +/-5 KRW/kWh; base tariffs change by separate decision. |
| Weight of electricity in the CPI | 1.55% |  | Assumed | Weight of electricity in consumer prices. |
| Direct and indirect price effect | 1.6 | x | Assumed | Direct plus indirect price effect. |
| CPI effect that slows pass-through | 0.3 | points | Assumed | When the tariff adds more than this to consumer prices, pass-through falls the year after. |
| Pass-through after crossing it | 0.5 | x | Assumed | Factor on pass-through in that year. |
| Industry rebate (K7) | 50% | of the tariff rise since 2025 | Design | Share of the tariff rise since 2025 that government refunds to energy-intensive industry (K7). |
| Eligible industry | 30% | of sales | Assumed | Energy-intensive, trade-exposed industry in total sales. |

## Policy bank

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Stake in KEPCO | 32.9% |  | Observed (DART_KEPCO) | Korea Development Bank stake in KEPCO. |
| Equity | 43.0 | trn KRW | Assumed | Bank equity, approximate. |
| Risk-weighted assets | 290.0 | trn KRW | Assumed | Approximate. |
| Capital ratio floor | 13% |  | Assumed | Government tops up equity below this ratio. |
| Profit without the KEPCO stake | 1.5 | trn KRW/year | Assumed | Yearly profit excluding the KEPCO stake. |

## General settings

| Parameter | Value | Unit | Basis | Note |
|---|---:|---|---|---|
| Solution years | 2027, 2030, 2035 |  | Design | Years solved directly. Years in between are linear interpolations. |
| First ledger year | 2026 |  | Design | First ledger year. 2026 uses 2027 levels, scaled where the item depends on the new load. |
| Last ledger year | 2035 |  | Design | Last ledger year. |
| Base year of present values | 2026 |  | Design | Base year of present values. |
| Discount rates | 2.0% / 4.5% / 5.5% | real | Design (KDI_PFS) | 4.5% is the social discount rate in Korean preliminary feasibility guidelines; 2.0% and 5.5% are sensitivities. |

## Sources

| Id | Title | Publisher | Date | Note |
|---|---|---|---|---|
| `ACER_2026` | Unit investment cost indicators for energy infrastructure | ACER | 2026 | Used only as a comparison for HVDC cost |
| `BP11` | 11th Basic Plan for Electricity Supply and Demand (2024-2038) | Ministry of Trade Industry and Energy (Korea) | 2025-02 | Final plan |
| `BP12_DRAFT` | Draft 12th Basic Plan for Electricity Supply and Demand | Public hearings (Korea) | 2026-04 and 2026-08 | Not final. Values come from press reports of the hearings and were not checked against an official document |
| `CEPA_2025` | [Hurdle rate estimates for electricity sector technologies](https://www.gov.uk/government/publications/hurdle-rate-estimates-for-electricity-sector-technologies) | CEPA for the Department for Energy Security and Net Zero (UK) | 2025 | Section 5.3.3: contract versus merchant cost of capital |
| `DART_KEPCO` | [KEPCO separate financial statements](https://opendart.fss.or.kr) | Financial Supervisory Service DART (Korea) | 2015-2026 | Fetch script: pipelines/fetch/kepco_dart.py |
| `GRID_PLAN_2026` | [Government measures to expand grid hosting capacity](https://www.korea.kr) | Government of Korea | 2026-09-29 | Policy briefing newsId=156783707. National total is official; the regional split comes from press reports |
| `KDI_PFS` | General guidelines for preliminary feasibility studies | Korea Development Institute |  | Social discount rate 4.5% |
| `KEA` | Fixed-price contract auction results and renewable deployment statistics | Korea Energy Agency | 2019-2024 |  |
| `KEPCO_ACT` | Korea Electric Power Corporation Act: article 16 | Republic of Korea |  | Bond limit and its temporary extension to the end of 2027 |
| `KETS_PLAN4` | Fourth phase national allocation plan of the Korean emissions trading scheme | Government of Korea | 2025-11-11 | Power-sector auction share 15% in 2026 to 50% in 2030 |
| `KOFIA` | [Final quotation yields](https://www.kofiabond.or.kr) | Korea Financial Investment Association bond information service | 2015-2026 | Fetch script: pipelines/fetch/bond_yields.py |
| `KRX_ETS` | [Emission allowance prices](https://ets.krx.co.kr) | Korea Exchange | 2015-2026 | Fetch script: pipelines/fetch/fuel_fx_carbon.py |
| `LEE_PARK_2025` | [Economic assessment of a Korean offshore wind project from the perspectives of its participants](https://doi.org/10.32390/ksmer.2025.62.1.001) | Journal of the Korean Society of Mineral and Energy Resources Engineers 62(1) 1-11 | 2025 | One project; title translated |
| `MOEF_PLAN` | [Medium and long-term financial management plans of public institutions 2026-2030](https://eiec.kdi.re.kr) | Ministry of Economy and Finance (Korea) | 2026-09-01 | KEPCO separate debt and debt ratio in 2027 |
| `NABO_2026` | Public institutions: status and issues II | National Assembly Budget Office (Korea) | 2026-10 | Tables on KEPCO revenue purchases tariff bonds and reserves (pages 86-107) |
| `NDC_2035` | 2035 nationally determined contribution and government power-sector scenarios | Government of Korea | 2025-2026 | Generation shares taken from press reports |
| `NREL_ATB` | [Annual Technology Baseline](https://atb.nrel.gov) | National Renewable Energy Laboratory (US) |  | Starting point only; the model uses rounded values adjusted for Korea |
| `PRESS_CLUSTERS` | Press reports on semiconductor cluster schedules and loads | Korean press | 2026 | Original company documents not checked |
| `PRESS_HVDC` | Press reports on the cost of the west-coast HVDC link | Korean press | 2023-2026 | 7.9 trillion KRW (2023) and about 11 trillion KRW for 8 GW |
