# Scenarios

58 runs in 12 sets. They are defined in [`src/kpfm/scenarios.yaml`](../src/kpfm/scenarios.yaml); this page is generated from it.

## Policy bundles

| Instrument | K0 | K1 | K2 | K3 | K4 | K5 | K6 | K7 |
|---|---|---|---|---|---|---|---|---|
| Long-term contracts |  |  |  | ● | ● | ● | ● | ● |
| Investment grants |  | ● |  |  | ● |  |  |  |
| Interest support |  | ● |  |  | ● |  |  |  |
| Credit guarantees |  |  | ● |  |  |  |  |  |
| Policy loans |  |  | ● |  |  |  |  |  |
| Government-financed grid |  |  |  |  |  | ● |  |  |
| Allowance-market reform |  |  |  |  |  |  | ● | ● |
| Foreign capital |  |  |  |  |  |  | ● | ● |
| Cost-reflective tariffs with industry rebate |  |  |  |  |  |  |  | ● |

How each instrument enters the model is described in [model.md](model.md#3-cost-of-capital-and-policy-bundles).

## Demand cases

| Case | Definition |
|---|---|
| D0 | Announced schedule and locations, no flexibility |
| D1 | Half of the load arrives two years later |
| D2 | 25% of data-centre load can shift within eight hours |
| D3 | D1 and D2, and half of capital-area data centres move to provinces with grid headroom |

## Runs

### `references`

No climate policy: without (REF) and with (S1) the new loads.

| Run | Bundle | Settings |
|---|---|---|
| `REF` | none | no new loads |
| `S1` | none | current rules |

### `capped`

Bundles under fixed yearly caps. K0_cap also sets the common carbon price.

Runs: `K0_cap`, `K1_cap`, `K2_cap`, `K3_cap`, `K4_cap`, `K5_cap`, `K6_cap`. Settings: emissions caps.

### `bundles`

Main comparison: every bundle faces the same carbon price and no cap.

| Run | Bundle | Settings |
|---|---|---|
| `K0` | K0 | carbon price from `K0_cap` |
| `K1` | K1 | carbon price from `K0_cap` |
| `K2` | K2 | carbon price from `K0_cap` |
| `K3` | K3 | carbon price from `K0_cap` |
| `K4` | K4 | carbon price from `K0_cap` |
| `K5` | K5 | carbon price from `K0_cap` |
| `K6` | K6 | carbon price from `K0_cap` |
| `K7` | K7 | carbon price from `K0_cap`; power system of `K6` |

### `demand_cases`

Phasing, flexibility and siting of the new loads.

| Run | Bundle | Settings |
|---|---|---|
| `S1_D1` | none | demand case D1 |
| `K0_D1` | K0 | carbon price from `K0_cap`; demand case D1 |
| `K3_D1` | K3 | carbon price from `K0_cap`; demand case D1 |
| `S1_D2` | none | demand case D2 |
| `K0_D2` | K0 | carbon price from `K0_cap`; demand case D2 |
| `K3_D2` | K3 | carbon price from `K0_cap`; demand case D2 |
| `S1_D3` | none | demand case D3 |
| `K0_D3` | K0 | carbon price from `K0_cap`; demand case D3 |
| `K3_D3` | K3 | carbon price from `K0_cap`; demand case D3 |

### `grid_limit`

Backbone expansion limit in 2035 raised from 0.5 to 1.5 times the hosting limit.

Runs: `K0_g4`, `K3_g4`, `K5_g4`. Settings: carbon price from `K0_cap`; `grid.tiers.t2.max_share` = 2027: 0, 2030: 0, 2035: 1.5.

### `carbon_price_check`

Common carbon price 1% lower and higher: is the result at a coal-to-gas switching point?

| Run | Bundle | Settings |
|---|---|---|
| `K0_p99` | K0 | carbon price from `K0_cap` x 0.99 |
| `K0_p101` | K0 | carbon price from `K0_cap` x 1.01 |

### `public_rate`

K5 with grid finance at KEPCO's 6.0% instead of 4.5%.

Runs: `K5_pub6`. Settings: carbon price from `K0_cap`; `grid.rate_public` = 0.06.

### `days25`

25 representative days instead of 13.

Runs: `K0_d25`, `K1_d25`, `K2_d25`, `K3_d25`, `K4_d25`, `K5_d25`, `K6_d25`. Settings: carbon price from `K0_cap`; 25 days.

### `rate_shock`

Interest-rate and credit-spread shock of 1.7 points, with investment chosen again.

Runs: `K0_shock_rs`, `K3_shock_rs`, `K5_shock_rs`. Settings: carbon price from `K0_cap`; cost of capital +1.7 points.

### `load_and_cap`

Two by two: with and without the new loads (M, N), with and without the caps, all under K0 rules. K0_cap is the fourth cell.

| Run | Bundle | Settings |
|---|---|---|
| `N0_off` | K0 | no new loads |
| `N0_cap` | K0 | no new loads; emissions caps |
| `M0_off` | K0 | current rules |
| `N0` | K0 | no new loads; carbon price from `K0_cap` |

### `carbon_from_K3`

Common carbon price taken from K3 instead of K0.

Runs: `K0_cpK3`, `K1_cpK3`, `K2_cpK3`, `K3_cpK3`, `K4_cpK3`, `K5_cpK3`, `K6_cpK3`. Settings: carbon price from `K3_cap`.

### `fixed_grid`

Control runs without paid grid expansion beyond access reform.

| Run | Bundle | Settings |
|---|---|---|
| `FX_K0_cap` | K0 | emissions caps; no paid grid expansion |
| `FX_K3_cap` | K3 | emissions caps; no paid grid expansion |
| `FX_K0` | K0 | carbon price from `FX_K0_cap`; no paid grid expansion |
| `FX_K3` | K3 | carbon price from `FX_K0_cap`; no paid grid expansion |
| `FX_K4` | K4 | carbon price from `FX_K0_cap`; no paid grid expansion |

Institutional ledgers are calculated for `K0`, `K1`, `K2`, `K3`, `K4`, `K5`, `K6`, `K7`, `K0_cap`, `K3_cap`, `K5_cap`, `K6_cap`, `K5_pub6`.
