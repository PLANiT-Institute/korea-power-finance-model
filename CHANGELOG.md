# Changelog

## 1.1.0 (2026-12-28)

Corrections after a full check of code, inputs, tables and documentation. All 57 runs were solved again. The ranking of current rules, subsidies and long-term
contracts is unchanged; the numbers below differ from 1.0.0.

**Corrections that change results**

- **New solar** now has the documented capacity factor of 13.5%. The optimisation used 15-18% from the network data, while the ledgers used 13.5%. New solar in 2035
  falls from 44.5 to 33.1 GW in K0 and new batteries from 10.1 to 3.0 GW; onshore wind rises from 28.0 to 39.4 GW. The cost advantage of K3 over K0 including
  emissions is 3.8 instead of 3.4 trillion KRW.
- **New wind** reaches its capacity factor exactly after hourly output is capped. Offshore wind was up to 2 points too low in runs with 25 days.
- **Auctioned allowances** follow the yearly shares of the fourth allocation plan (15, 20, 30, 40 and 50%) instead of a straight line from 15 to 50%.
- **Hosting expansion** that also occurs without new loads was counted twice in KEPCO's investment: in the baseline and in the scenario.
- **KEPCO calibration** was fitted again. With the previous constants the run without new loads missed the 2027 plan.
- **Wholesale price** now also responds to new offshore wind.

**Corrections without effect on published results**

- `grid.rate_kepco` had no effect when changed, and changing `financing.wacc_thermal` moved both grid rates.
- Capacity that only catches up with S1 could be counted as supported by a bundle.
- `diff_S1_cost_common_trn` compared runs with 25 days or an interest-rate shock with S1 without them. It is now empty for those runs.

**Checks added**

- `kpfm analyze` stops if inputs changed since a run was solved. Changes in ledger inputs no longer require solving again.
- Incomplete input files, shares that do not add up to 1 and unknown provinces are rejected instead of being dropped silently.
- `build_docs.py` stops if a value shown in the documentation differs from the input file.

## 1.0.0 (2026-12-27)

First public release.

Ledger and cost tables differ from earlier working versions of this research in two places:

- **2026 allowance revenue.** Auction revenue in K6 and K7 is no longer zero in 2026, and allowance cost in the reference run is no longer scaled by the 2027 carbon
  price. This changes 2026 values by about 0.25 trillion KRW; the effect on KEPCO's bonds and tariffs is close to zero by 2035.
- **Interest-rate shock runs.** Social cost now includes the shock for new plants as well as for the grid. The advantage of K3 over K0 under the shock is 1.8 instead of 3.4 trillion KRW.
