# Results

Results of the published runs. The tables behind this page are in [`results/`](../results/). They follow from the assumptions in [assumptions.md](assumptions.md), many of which have weak evidence, and should be read as comparisons between bundles, not as forecasts. [limitations.md](limitations.md) lists what to keep in mind.

REF is the system without new loads and S1 adds them; both follow current rules without a cap or a higher carbon price. K0-K7 are the policy bundles in [scenarios.md](scenarios.md). All of them face the same carbon price, derived from an emissions cap of 78 Mt in 2035 under K0.

![Emissions and cost by bundle](figures/headline.svg)

## Power system

|  | REF | S1 | K0 | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Emissions 2035 (Mt CO₂) | 125.2 | 157.5 | 78.0 | 72.0 | 73.8 | 74.0 | 68.2 | 71.6 | 71.6 | 71.6 |
| Emissions 2027-35 (Mt CO₂) | 1,408 | 1,561 | 1,068 | 1,040 | 1,054 | 1,055 | 1,011 | 1,047 | 1,033 | 1,033 |
| New solar 2035 (GW) | 31.3 | 36.3 | 33.1 | 22.6 | 23.5 | 23.6 | 18.9 | 25.1 | 21.9 | 21.9 |
| New onshore wind 2035 (GW) | 0 | 0 | 39.4 | 53.3 | 50.2 | 49.8 | 59.2 | 52.7 | 54.1 | 54.1 |
| New offshore wind 2035 (GW) | 0 | 0 | 0 | 0 | 0 | 0 | 1.4 | 0 | 0 | 0 |
| New batteries 2035 (GW) | 0 | 0 | 3.0 | 2.9 | 3.3 | 3.3 | 2.7 | 3.6 | 2.8 | 2.8 |
| New LNG 2035 (GW) | 0 | 0 | 0.8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Paid grid expansion 2035 (GW) | 4.2 | 7.8 | 37.5 | 40.9 | 38.6 | 38.4 | 43.1 | 42.8 | 41.0 | 41.0 |
| System cost, social basis (trn KRW) | 273.5 | 325.0 | 384.7 | 391.0 | 388.2 | 383.4 | 391.4 | 384.1 | 387.1 | 387.1 |

- New loads add 32 Mt of emissions in 2035 under current rules, almost all from LNG.
- With the common carbon price, emissions in 2035 fall to 68-78 Mt. Bundles that lower the cost of capital replace solar and LNG with onshore wind.
- K7 has the power system of K6. The two differ in tariffs only.

![New capacity by 2035](figures/capacity.svg)

## Cost

Difference to K0, trn KRW, 2027-35, undiscounted unless stated:

|  | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| System cost, social basis | +6.4 | +3.5 | -1.3 | +6.7 | -0.6 | +2.4 | +2.4 |
| Including emissions, social basis | +1.5 | +0.9 | -3.8 | -2.9 | -4.6 | -3.6 | -3.6 |
| Including emissions, present value at 4.5% | +1.1 | +0.6 | -2.8 | -2.1 | -3.4 | -2.6 | -2.6 |
| Including emissions, investor basis | -5.5 | -4.2 | -3.8 | -10.8 | -4.6 | -6.1 | -6.1 |

- **On a social basis, bundles with long-term contracts (K3-K7) cost less than K0 once emissions are valued; K1 and K2 cost more.** Lower risk under contracts counts as a saving, whereas subsidies and policy finance only shift cost.
- **On an investor basis every bundle is cheaper than K0.** Where the investor saves more than society, someone else carries the difference.
- The advantage of K5 over K3 comes entirely from the assumed 4.5% rate for government grid finance.

## Who pays

Totals for 2026-35, trn KRW. The first column is K0; the others are differences to K0. Negative net spending means that government receives more than it spends, because of allowance auctions.

|  | K0 | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Existing electricity users: bills | 1,070.7 | -3.9 | -1.1 | -1.1 | -1.4 | -17.9 | +9.4 | +3.9 |
| New large users: bills and connections | 98.8 | -0.6 | -0.2 | -0.2 | -0.3 | -2.3 | +1.0 | +1.3 |
| Government: net spending | -64.6 | +54.6 | +1.5 | +1.4 | +33.3 | +29.6 | -9.8 | +2.8 |
| KEPCO: net income | 47.0 | +8.6 | +1.6 | +1.4 | +8.8 | -11.6 | +0.6 | +8.4 |
| KEPCO: bonds, end of 2035 | 86.8 | -5.1 | -0.9 | -0.9 | -3.4 | -8.0 | +3.4 | -4.3 |
| KEPCO: highest excess over bond limit | 24.2 | -0.2 | -0.3 | -0.2 | -0.1 | -0.2 | +5.5 | -3.4 |

- KEPCO exceeds its bond limit in every bundle once the limit returns from five to two times capital and reserves in 2028.
- K5 moves grid investment from KEPCO to government and lowers bills. K7 reduces KEPCO's bonds through faster pass-through to tariffs.

![KEPCO bonds and tariff](figures/kepco.svg)

## Sensitivity

Emissions in 2035 (Mt CO₂) and cost including emissions on the social basis, difference to K0 under the same settings (trn KRW, 2027-35):

| Setting | K0 emissions | K3 emissions | K5 emissions | K3 cost | K5 cost |
|---|---:|---:|---:|---:|---:|
| Main comparison | 78.0 | 74.0 | 71.6 | -3.8 | -4.6 |
| 25 representative days | 82.5 | 78.5 | 75.9 | -3.3 | -4.3 |
| Higher limit on long-distance transmission | 75.7 | 71.7 | 66.2 | -4.1 | -4.9 |
| Cost of capital +1.7 points | 95.7 | 83.7 | 81.1 | -2.1 | -2.8 |
| Carbon price from K3 instead of K0 | 79.4 | 78.0 | 75.7 | -3.9 | -4.7 |
| Government grid finance at 6.0% | 78.0 | 74.0 | 74.0 | -3.8 | -3.8 |

The common carbon price lies at a switching point between coal and LNG in 2027 and 2030. A price 1% lower raises K0 emissions in 2030 from 125 to 157 Mt (`K0_p99`), while emissions in 2035 hardly change. Results for 2027 and 2030 are therefore less robust than those for 2035.
