# Model formulation

The model has two linked parts. A **capacity-expansion and dispatch optimisation** finds the least-cost power system for each
solution year. An **institutional ledger** then turns each solution into yearly accounts for KEPCO, government, the policy
bank and electricity users.

1. [Notation](#1-notation)
2. [Power-system optimisation](#2-power-system-optimisation)
3. [Cost of capital and policy bundles](#3-cost-of-capital-and-policy-bundles)
4. [Emissions constraint and carbon price](#4-emissions-constraint-and-carbon-price)
5. [Cost measures](#5-cost-measures)
6. [Institutional ledgers](#6-institutional-ledgers)
7. [Equation-to-code map](#7-equation-to-code-map)

Parameter values and their evidence are in [assumptions.md](assumptions.md).

## 1. Notation

| Sets | |
|---|---|
| $`p \in P`$ | 17 provinces; $`P_r`$ are the provinces of region $`r \in \{\text{Seoul, Chung, Yeong, Honam}\}`$ |
| $`t \in T`$ | hourly snapshots of the representative days, with weight $`w_t`$ and $`\sum_t w_t = 8760`$ |
| $`y \in \{2027, 2030, 2035\}`$ | solution years, solved in sequence |
| $`c \in C`$ | generation technologies; $`N \subset C`$ can be built: solar, onshore wind, offshore wind, LNG |
| $`s \in S`$ | storage: pumped hydro, battery (can be built), flexible data-centre load |
| $`k \in \{t_0, t_1, t_2, \text{off}\}`$ | grid-expansion tiers |
| $`l \in L`$ | directed inter-provincial links from $`o(l)`$ to $`d(l)`$ |

| Decision variables | | Unit |
|---|---|---|
| $`q_{p,c,t}`$ | generation | MW |
| $`K_{p,c}`$ | cumulative new capacity of technology $`c`$, or of the battery | MW |
| $`G_{r,k}`$ | grid expansion in tier $`k`$ | MW |
| $`f_{l,t}`$ | flow on link $`l`$ | MW |
| $`h^{+}_{p,s,t},\ h^{-}_{p,s,t},\ e_{p,s,t}`$ | storage charging, discharging and energy level | MW, MWh |
| $`u_{p,t}`$ | unserved demand | MW |
| $`x`$ | emissions above the cap (capped runs only) | t |

Subscript $`y`$ is left out where one solution year is meant.

## 2. Power-system optimisation

### Objective

Each year minimises annualised investment, grid, operating and unserved-energy cost:

```math
\min \;\; \sum_{p,\,c \in N} a_{c,y} K_{p,c} \;+\; \sum_{p} a_{\text{bat},y} K_{p,\text{bat}} \;+\; \sum_{r,k} \kappa_k G_{r,k}
\;+\; \sum_{p,c,t} w_t\, m_{c,y}\, q_{p,c,t} \;+\; V \sum_{p,t} w_t\, u_{p,t} \;+\; M x
\tag{1}
```

Fixed charges use the annuity factor $`A(\rho, n) = \rho / \left(1 - (1+\rho)^{-n}\right)`$:

```math
a_{c,y} = I_{c,y} \left[ A(\rho_c, n_c) + \phi_c \right], \qquad
I_{\text{bat},y} = I^{\text{power}}_y + H_{\text{bat}}\, I^{\text{energy}}_y, \qquad
\kappa_k = I_k\, A(\rho_{\text{grid}}, n_{\text{grid}})
\tag{2}
```

In the optimisation all new capacity is valued at the prices of year $`y`$. Here $`I`$ is capital cost, $`n`$ asset life and $`\phi`$ fixed operating cost as a share of capital cost. The marginal cost is

```math
m_{c,y} = \text{fuel price} \times \text{heat rate} \times \text{exchange rate} + \text{VOM}_c + \pi_y\, \varepsilon_c
\tag{3}
```

with carbon price $`\pi_y`$ and emission factor $`\varepsilon_c`$.

### Constraints

**Energy balance**, for every province and hour:

```math
\sum_c q_{p,c,t} + \sum_s \left(h^{-}_{p,s,t} - h^{+}_{p,s,t}\right) + \sum_{l:\,d(l)=p} \eta_l f_{l,t} - \sum_{l:\,o(l)=p} f_{l,t} + u_{p,t} = D_{p,t} + D^{\text{new}}_{p,t}
\tag{4}
```

**Generation and flow limits.** $`\bar K_{p,c}`$ is existing and planned capacity, $`\alpha`$ hourly availability:

```math
0 \le q_{p,c,t} \le \alpha_{p,c,t} \bar K_{p,c} + \alpha^{\text{new}}_{p,c,t} K_{p,c}, \qquad 0 \le f_{l,t} \le F_{l,y}
\tag{5}
```

Fuel cells also have a minimum output. Coal plants have an annual limit $`\sum_t w_t q_{p,\text{coal},t} \le 8760\, \beta\, \bar K_{p,\text{coal}}`$.
Output of planned solar and wind is reduced by province-level bottlenecks, which grow with national deployment.

**Storage**, with round-trip efficiency $`\eta_s`$ and duration $`H_s`$. Representative days are not consecutive, so the energy
level must be the same at the end of every day $`d`$:

```math
\begin{gathered}
e_{p,s,t} = e_{p,s,t-1} + \sqrt{\eta_s}\, h^{+}_{p,s,t} - \frac{h^{-}_{p,s,t}}{\sqrt{\eta_s}}, \qquad e_{p,s,\text{end}(d)} = e_{p,s,\text{end}(d-1)} \\
0 \le h^{\pm}_{p,s,t} \le K_{p,s}, \qquad 0 \le e_{p,s,t} \le H_s K_{p,s}
\end{gathered}
\tag{6}
```

**Grid hosting capacity.** New solar and onshore wind in a region cannot exceed the free hosting limit $`\bar G_{r,y}`$ plus purchased
expansion. Offshore wind has its own limit and tier. Lead times enter as $`\gamma_{k,y} = 0`$ in early years:

```math
\sum_{p \in P_r} \left(K_{p,\text{solar}} + K_{p,\text{wind}}\right) \le \bar G_{r,y} + \sum_{k} G_{r,k}, \qquad
0 \le G_{r,k} \le \gamma_{k,y}\, \bar G_{r,y}
\tag{7}
```

**Investment dynamics.** Years are solved in sequence without foresight, and nothing built is retired before 2035:

```math
K_{p,c,y} \ge K_{p,c,y'}, \qquad G_{r,k,y} \ge G_{r,k,y'}, \qquad y' = \text{previous solution year}
\tag{8}
```

### Demand and time

Baseline demand scales a fixed hourly and provincial pattern to the national path. The new load of segment $`j`$ (semiconductors, data
centres) ramps up linearly to its announced 2040 level $`\hat L_j`$, of which a share $`\sigma`$ is assumed to be built:

```math
L_{j,y} = \sigma\, \hat L_j \min\!\left(1, \frac{y - y^{0}_j}{2040 - y^{0}_j}\right), \qquad
D^{\text{new}}_{p,t} = \sum_j s_{j,p}\, L_{j,y} \times
\begin{cases} 1 & \text{peak day} \\ \text{load factor}_j & \text{other days} \end{cases}
\tag{9}
```

A year is represented by 13 days: for every month the day closest to its mean demand, plus the day of the annual peak. The `days25` runs split
every month in two and use 25 days. Profiles of planned solar and wind are rescaled so that their mean over the chosen days matches the annual mean.
New plants keep the provincial hourly pattern, scaled to the capacity factors in [assumptions.md](assumptions.md#existing-and-planned-supply).

## 3. Cost of capital and policy bundles

Policies change investment through the real cost of capital of new solar and wind. Under current rules a share $`s`$ of projects
holds fixed-price contracts:

```math
\rho_{\text{current}} = s \left(\rho_{\text{contract}} + \delta\right) + (1 - s)\, \rho_{\text{merchant}}
\tag{10}
```

```math
\rho_{\text{investor}} = \begin{cases} \rho_{\text{contract}} & \text{long-term contracts} \\ \rho_{\text{current}} & \text{otherwise} \end{cases}
\;\;-\;\; \underbrace{d\, \Delta i}_{\text{interest support}}
- \underbrace{\left(\Delta_{\text{loan}} + \Delta_{\text{guarantee}}\right)}_{\text{policy finance}}
- \underbrace{\Delta_{\text{foreign}}}_{\text{foreign capital}}
\tag{11}
```

$`d`$ is the debt share and $`\Delta i`$ the interest subsidy. Each deduction applies only in bundles that contain the instrument. Investment grants enter the ledgers, not the investment decision.

| Bundle | Instruments added to current rules | $`\rho_{\text{investor}}`$ | $`\rho_{\text{social}}`$ |
|---|---|---|---|
| K0 | none | 6.52% | 6.52% |
| K1 | grants, interest support | 5.12% | 6.52% |
| K2 | policy loans, credit guarantees | 5.42% | 6.52% |
| K3 | long-term contracts | 5.50% | 5.50% |
| K4 | long-term contracts, grants, interest support | 4.10% | 5.50% |
| K5 | long-term contracts, government-financed grid | 5.50% | 5.50% |
| K6 | long-term contracts, allowance-market reform, foreign capital | 5.00% | 5.50% |
| K7 | K6 and cost-reflective tariffs with an industry rebate | 5.00% | 5.50% |

## 4. Emissions constraint and carbon price

**Capped runs** limit emissions from coal and LNG, with a penalty $`M`$ on any excess:

```math
\sum_{p,c,t} w_t\, \varepsilon_c\, q_{p,c,t} - x \le \bar E_y \qquad (\lambda_y)
\tag{12}
```

**Common-carbon-price runs**, the main comparison, drop the cap. Every bundle faces the shadow price of the cap under current rules, $`\lambda^{K0}_y`$,
plus the current allowance price $`\pi^0`$. Emissions can then differ between bundles, and all bundles face the same incentive:

```math
\pi_y = \max\!\left(\lambda^{K0}_y + \pi^0,\; \pi^{\text{floor}}_y \cdot \mathbf{1}[\text{allowance-market reform}]\right)
\tag{13}
```

## 5. Cost measures

System cost in year $`y`$ adds operating cost without allowance payments (a transfer), unserved energy, grid expansion and the capital cost of new plants. Plants are
valued at the prices of the year they were built (vintage $`v`$):

```math
C^{b}_y = \sum_{p,c,t} w_t \left(m_{c,y} - \pi_y \varepsilon_c\right) q_{p,c,t} + V \sum_{p,t} w_t u_{p,t} + \sum_{r,k} \kappa_k G_{r,k}
+ \sum_{v \le y} \sum_{p,c} a_{c,v}(\rho^{b})\, \Delta K_{p,c,v}
\tag{14}
```

The basis $`b`$ sets the cost of capital of solar and wind:

| Basis | Cost of capital | Reading |
|---|---|---|
| Social | $`\rho_{\text{contract}}`$ with contracts, $`\rho_{\text{current}}`$ without | Lower risk is a real saving. Subsidies, policy loans, guarantees and foreign capital shift cost and do not count |
| Investor | $`\rho_{\text{investor}}`$ | What has to be recovered from the power purchaser |
| Common | $`\rho_{\text{current}}`$ in every bundle | Separates physical from financial differences |

Totals cover 2027-2035, with linear interpolation between solution years. *Cost including emissions* adds $`\pi_y E_y`$. Present values use 2026 as the base year and real rates of
2.0, 4.5 and 5.5%.

## 6. Institutional ledgers

Ledgers run yearly from 2026 to 2035 in constant 2025 prices.

### Power purchase

The wholesale price (SMP) moves with the LNG fuel cost $`g_y`$ and falls with the solar and wind share $`v_y`$. Unit prices by source follow the SMP with slopes fitted
to 2021-2025:

```math
\begin{aligned}
\text{SMP}_y &= \left[\text{SMP}_{25} + b\,(g_y - g_{25})\right]\left[1 + \epsilon\,(v_y - v_{25})\right] \\
P^{\text{ref}}_y &= \sum_c Q_{c,y} \left[\bar u_c + b_c (\text{SMP}_y - \text{SMP}_{25})\right] + \text{adjustments}_y
\end{aligned}
\tag{15}
```

KEPCO recovers generators' costs. Its purchase cost is that of the reference run without new loads, plus the scenario's change in investor-basis
generation cost $`C^{\text{gen}}`$ and in auctioned allowances $`\Theta`$, less the annuity value $`\Gamma`$ of grants:

```math
P_y = P^{\text{ref}}_y + \left(C^{\text{gen}}_y - C^{\text{gen,ref}}_y\right) + \left(\Theta_y - \Theta^{\text{ref}}_y\right) - \Gamma_y, \qquad
\Theta_y = \theta_y\, \pi_y E_y
\tag{16}
```

where $`\theta_y`$ is the auctioned share of allowances.

### KEPCO

With tariff $`T_y`$, sales $`S_y`$, bond stock $`B_y`$, interest rate $`i`$ and maturity $`m`$:

```math
\begin{aligned}
\text{NI}_y &= T_y S_y + R^{\text{other}} - P_y - O_y - \text{Dep}_y + \text{Deferred}_y - i B_{y-1} - \text{Tax}_y \\
\text{FCF}_y &= \text{NI}_y + \text{Dep}_y - \text{Deferred}_y - \text{Capex}_y + \text{Contributions}_y \\
\text{Issue}_y &= \max\!\left(0,\; \underline{\text{Cash}} - \text{Cash}_{y-1} - \text{FCF}_y + B_{y-1}/m\right) \\
B_y &= B_{y-1} - B_{y-1}/m + \text{Issue}_y
\end{aligned}
\tag{17}
```

*Contributions* are payments by new users for their connections and by government for hosting expansion in K5; they are recognised as income over the life
of the asset (*Deferred*). New large users pay the average tariff times a premium.

Next year's tariff recovers a share $`\psi`$ of the cash shortfall, within a yearly limit $`\bar\Delta`$:

```math
T_{y+1} = T_y + \text{clip}\!\left(-\psi_y\, \frac{\text{FCF}_y}{S_y},\; -\bar\Delta,\; \bar\Delta\right)
\tag{18}
```

$`\psi`$ is halved in the year after a tariff rise that adds more than 0.3 points to consumer prices, except under cost-reflective tariffs. Bonds are compared with the statutory limit of
$`\mu_y \times (\text{capital} + \text{reserves})`$, with $`\mu = 5`$ to 2027 and 2 from 2028. The limit is reported, not enforced.

### Grants, policy bank and government

In K1 and K4 the grant share $`\sigma_g`$ is the smallest that satisfies lenders' debt-service coverage and gives investors a zero net present value:

```math
\sigma_g = \min\!\left\{\bar\sigma,\; \max\!\left(0,\; 1 - \frac{\text{CF}}{\text{DSCR} \cdot \text{DS}},\; 1 - \frac{\text{CF}}{A(\rho_{\text{investor}}, n)\, I}\right)\right\}
\tag{19}
```

with yearly cash flow CF and debt service DS per kW. The policy bank absorbs its share of KEPCO's profit or loss, and government restores its capital when the ratio to risk-weighted assets
falls below the floor $`\underline{\chi}`$:

```math
\text{Injection}_y = \max\!\left(0,\; \underline{\chi}\, \text{RWA} - \text{Equity}_{y-1} - \Pi^{\text{other}} - \omega\, \text{NI}_y\right)
\tag{20}
```

Government net spending is grid support, grants, interest support, bank capital and tariff rebates, less auction revenue. Every flow has a payer and a payee in
[`results/ledger_flows.csv`](../results/ledger_flows.csv).

### The year 2026

2026 has no solution of its own and uses that of 2027, with three adjustments: the extra generation cost is scaled by the ratio of new load in 2026 to 2027, allowances
are sold at the current price, and half of the hosting expansion of 2027 is spent in 2026.

### Calibration

Two constants, a yearly operating-cost adjustment and baseline investment, are set so that the ledger without new loads meets KEPCO's published 2027 plan for equity and bonds.
Investment in hosting expansion of that run counts towards the plan, so scenarios add only what they build beyond it.

## 7. Equation-to-code map

| Equations | Code |
|---|---|
| 1, 4-6 | [`network.py`](../src/kpfm/network.py): `build`; [`optimise.py`](../src/kpfm/optimise.py): `_operating_constraints` |
| 2, 3, 10, 11, 13 | [`finance.py`](../src/kpfm/finance.py) |
| 7, 8 | [`optimise.py`](../src/kpfm/optimise.py): `GridExpansion`, `run` |
| 9 | [`demand.py`](../src/kpfm/demand.py), [`network_data.py`](../src/kpfm/network_data.py): `representative_days` |
| 12 | [`optimise.py`](../src/kpfm/optimise.py): `_operating_constraints`; [`scenarios.py`](../src/kpfm/scenarios.py): `carbon_path` |
| 14 | [`optimise.py`](../src/kpfm/optimise.py): `_investment_cost_bn`; [`analyze.py`](../src/kpfm/analyze.py) |
| 15 | [`settlement.py`](../src/kpfm/settlement.py) |
| 16-20 | [`ledger.py`](../src/kpfm/ledger.py) |
