# Results

Results of the published runs. The tables behind this page are in [`results/`](../results/). They follow from the assumptions in [assumptions.md](assumptions.md), many of which have weak evidence, and should be read as comparisons between bundles, not as forecasts. [limitations.md](limitations.md) lists what to keep in mind.

REF is the system without new loads and S1 adds them; both follow current rules without a cap or a higher carbon price. K0-K7 are the policy bundles in [scenarios.md](scenarios.md). All of them face the same carbon price, derived from an emissions cap of 78 Mt in 2035 under K0.

![Emissions and cost by bundle](figures/headline.svg)

## Power system

|  | REF | S1 | K0 | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Emissions 2035 (Mt CO₂) | 122.0 | 154.3 | 78.0 | 70.1 | 70.5 | 70.6 | 66.9 | 70.3 | 69.9 | 69.9 |
| Emissions 2027-35 (Mt CO₂) | 1,385 | 1,538 | 1,054 | 1,029 | 1,030 | 1,031 | 1,008 | 1,029 | 1,028 | 1,028 |
| New solar 2035 (GW) | 36.9 | 40.3 | 44.5 | 41.4 | 40.2 | 40.0 | 40.0 | 41.4 | 41.3 | 41.3 |
| New onshore wind 2035 (GW) | 0 | 0 | 28.0 | 40.0 | 41.1 | 41.1 | 43.7 | 41.9 | 40.4 | 40.4 |
| New offshore wind 2035 (GW) | 0 | 0 | 0 | 1.8 | 1.1 | 1.0 | 4.0 | 0.3 | 1.9 | 1.9 |
| New batteries 2035 (GW) | 0 | 0 | 10.1 | 10.4 | 9.8 | 9.7 | 10.0 | 10.2 | 10.4 | 10.4 |
| New LNG 2035 (GW) | 0 | 0 | 2.6 | 1.0 | 1.1 | 1.2 | 0.2 | 1.3 | 0.9 | 0.9 |
| Paid grid expansion 2035 (GW) | 8.1 | 10.0 | 37.6 | 46.5 | 46.2 | 46.1 | 48.6 | 48.3 | 46.7 | 46.7 |
| System cost, social basis (trn KRW) | 270.1 | 320.9 | 378.9 | 385.7 | 385.3 | 380.6 | 385.5 | 379.6 | 381.2 | 381.2 |

- New loads add 32 Mt of emissions in 2035 under current rules, almost all from LNG.
- With the common carbon price, emissions in 2035 fall to 67-78 Mt. Bundles that lower the cost of capital replace solar and LNG with onshore wind.
- K7 has the power system of K6. The two differ in tariffs only.

![New capacity by 2035](figures/capacity.svg)

## Cost

Difference to K0, trn KRW, 2027-35, undiscounted unless stated:

|  | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| System cost, social basis | +6.7 | +6.3 | +1.6 | +6.6 | +0.6 | +2.3 | +2.3 |
| Including emissions, social basis | +1.3 | +1.2 | -3.4 | -2.5 | -4.6 | -3.2 | -3.2 |
| Including emissions, present value at 4.5% | +1.0 | +0.9 | -2.5 | -1.8 | -3.4 | -2.4 | -2.4 |
| Including emissions, investor basis | -4.9 | -3.7 | -3.4 | -9.5 | -4.6 | -5.4 | -5.4 |

- **On a social basis, bundles with long-term contracts (K3-K7) cost less than K0 once emissions are valued; K1 and K2 cost more.** Lower risk under contracts counts as a saving, whereas subsidies and policy finance only shift cost.
- **On an investor basis every bundle is cheaper than K0.** Where the investor saves more than society, someone else carries the difference.
- The advantage of K5 over K3 comes entirely from the assumed 4.5% rate for government grid finance.

## Who pays

Totals for 2026-35, trn KRW. The first column is K0; the others are differences to K0. Negative net spending means that government receives more than it spends, because of allowance auctions.

|  | K0 | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Existing electricity users: bills | 1,072.9 | -0.2 | +4.0 | +4.1 | +1.4 | -18.3 | +9.9 | +4.7 |
| New large users: bills and connections | 98.9 | -0.1 | +0.6 | +0.6 | +0.2 | -2.3 | +1.3 | +1.7 |
| Government: net spending | -67.8 | +47.3 | +2.9 | +2.8 | +27.9 | +34.2 | -9.0 | +4.2 |
| KEPCO: net income | 50.5 | +10.1 | +5.7 | +5.5 | +10.1 | -11.8 | +2.1 | +10.6 |
| KEPCO: bonds, end of 2035 | 86.7 | -2.5 | +1.8 | +1.9 | -1.2 | -7.8 | +5.7 | -2.8 |
| KEPCO: highest excess over bond limit | 24.8 | -0.3 | -0.2 | -0.2 | -0.3 | -0.4 | +2.9 | -6.2 |

- KEPCO exceeds its bond limit in every bundle once the limit returns from five to two times capital and reserves in 2028.
- K5 moves grid investment from KEPCO to government and lowers bills. K7 reduces KEPCO's bonds through faster pass-through to tariffs.

![KEPCO bonds and tariff](figures/kepco.svg)

## Sensitivity

Emissions in 2035 (Mt CO₂) and cost including emissions on the social basis, difference to K0 under the same settings (trn KRW, 2027-35):

| Setting | K0 emissions | K3 emissions | K5 emissions | K3 cost | K5 cost |
|---|---:|---:|---:|---:|---:|
| Main comparison | 78.0 | 70.6 | 70.3 | -3.4 | -4.6 |
| 25 representative days | 77.6 | 69.3 | 68.3 | -2.9 | -4.3 |
| Higher limit on long-distance transmission | 76.1 | 67.6 | 64.9 | -3.3 | -4.8 |
| Cost of capital +1.7 points | 92.1 | 82.1 | 81.5 | -1.8 | -2.8 |
| Carbon price from K3 instead of K0 | 83.3 | 78.0 | 75.7 | -3.0 | -3.9 |
| Government grid finance at 6.0% | 78.0 | 70.6 | 70.6 | -3.4 | -3.4 |

The common carbon price lies at a switching point between coal and LNG in 2027 and 2030. A price 1% lower raises K0 emissions in 2030 from 122 to 154 Mt (`K0_p99`), while emissions in 2035 hardly change. Results for 2027 and 2030 are therefore less robust than those for 2035.
