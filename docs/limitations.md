# Limitations

Please read these before quoting a result.

**Inputs**

- 105 of 144 documented inputs are assumptions; 88 have no source. [`assumptions.md`](assumptions.md) marks each one.
- Grid expansion costs, tier limits and lead times have no Korean source. They decide how much solar and wind is built.
- K5 finances the grid at 4.5% against KEPCO's 6.0%. That gap is assumed. The run `K5_pub6` uses 6.0% for K5, which
  makes its power-system result the same as K3.
- The effects of guarantees, policy loans and foreign capital on the cost of capital are assumed. The gap between contract
  and merchant projects comes from British evidence.
- Planned capacity follows press reports of the draft 12th plan, which is not final.
- The current allowance price is 10,000 KRW/t. The market price was 29,200 KRW/t in November 2026.
- Fuel prices and the exchange rate are constant.

**Emissions**

- The caps are the authors' translation of official ranges, see [`methodology.md`](methodology.md).
- The common carbon price sits at a switching point between coal and LNG in 2027 and 2030. In the reference results, a price only 1%
  lower raises K0 emissions in 2030 from 122 to 154 Mt (`K0_p99`). Use emissions and costs in those years with care.
- The price floor under allowance reform (K6, K7) lies below the common carbon price and has no effect on dispatch.

**Method**

- 13 representative days understate the value of storage. With 25 days (`days25`) the model builds clearly more batteries. An
  hourly check over the full year has not been done for these scenarios.
- Transport capacities between provinces, no power flow, no unit commitment, no reserve or inertia requirement.
- Grants in K1 and K4 enter the ledgers but not the investment choice, so K1 and K4 may understate what grants would build.
- K7 uses the power-system results of K6. Higher tariffs do not reduce demand.
- The KEPCO calibration was fitted once, on an earlier reference run, and is held fixed. `kpfm calibrate` on the current reference run
  gives 1.97 instead of 1.74 trillion KRW a year for the operating-cost adjustment.
- Curtailment is not unique: surplus output can be curtailed or lost in storage at the same cost. Differences of up to about 0.2 TWh between
  computers are normal, and grants in K1 can move by about 0.001 trillion KRW with them.
- Results between 2027, 2030 and 2035 are interpolated.

**Reproduction**

- `reference/` cannot be reproduced without the restricted network data.
- The download scripts in `pipelines/fetch` were moved to this repository without being run again, because the websites could not be
  reached from the machine used. They may need changes if a website has changed.
