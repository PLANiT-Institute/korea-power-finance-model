# Known issues

## 2026 allowance revenue: repeated here on purpose

The reference results contain two small errors in the ledgers. The model repeats them by default so that the regression test can
compare every number. Set `emissions.reproduce_2026_allowance_issues` to `false` to correct both. No other year and no
power-system result is affected directly; KEPCO balances carry the 2026 difference forward.

**KI-1. Auction revenue of K6 and K7 in 2026 is zero.** In runs with the common carbon price, the 2026 allowance price of
bundles with allowance reform was missing, so revenue is zero instead of about 0.25 trillion KRW, the value in K0.

**KI-2. The auction cost of the reference run in 2026 is too small.** It is multiplied by the current allowance price and divided by the
scenario's 2027 carbon price, although the reference run already uses the current price. This raises the 2026 purchase cost of
every common-carbon-price run by about 0.25 trillion KRW.

**Effect of correcting KI-1 and KI-2.** For K0 to K5, KEPCO bonds at the end of 2026 fall by about 0.21 trillion KRW and the 2027 tariff by
0.22 KRW/kWh; both effects fade to almost nothing by 2035. For K6 and K7 the two errors nearly cancel for KEPCO, and government receives about
0.25 trillion KRW more in 2026.

## Corrected here

**KI-3. Grid cost of fixed-grid runs.** In the original code the grid cost of the fixed-grid control runs (`FX_*`) was not converted from KRW to billion
KRW, which made their cost columns wrong. The unit is right in this repository. The cost columns of these runs are not part of `reference/`.

**KI-4. Social cost of the interest-rate shock runs.** In the reference results, `cost_social` of the three `*_shock_rs` runs values new plants at
the cost of capital *without* the shock, but grid expansion *with* it. Here both include the shock. The regression test recalculates
the original version and matches it. With emissions valued at the common carbon price, difference to K0 over 2027-2035, trillion KRW:

| Run | Reference | This model |
|---|---|---|
| `K3_shock_rs` | -3.41 | -1.82 |
| `K5_shock_rs` | -4.46 | -2.76 |

The order of the bundles does not change, but the advantage of contracts under the shock is smaller. No other run is affected.
