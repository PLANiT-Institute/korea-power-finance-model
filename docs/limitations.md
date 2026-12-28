# Limitations

## Evidence

- **Many inputs are judgements.** [assumptions.md](assumptions.md#evidence) gives the evidence status of each one.
- **Grid expansion** cost, limits and lead times have no Korean source, yet they decide how much solar and wind can connect.
- **Policy effects on the cost of capital** are assumed for guarantees, policy loans and foreign capital. The gap between contracted and merchant projects comes from British estimates.
- **Public grid finance** at 4.5% against 6.0% for KEPCO is an assumption, and the only reason why K5 performs better than K3.
- **The national plan is a draft.** Planned capacity follows press reports of the draft 12th Basic Plan.
- **Fuel prices, the exchange rate and the current allowance price** are constant. The allowance price of 10,000 KRW/t is well below the market price of 29,200 KRW/t in November 2026.

## Emissions

- The cap of 78 Mt in 2035 translates an official range of about 70-88 Mt for the whole power sector to coal and LNG. It is lenient for that scope and is not a government target.
- In 2027 and 2030 the common carbon price lies where coal and LNG switch places, so emissions and cost in those years react strongly to small price changes ([results.md](results.md#sensitivity)).
- The price floor in K6 and K7 lies below the common carbon price and does not affect dispatch.

## Method

- **Time.** 13 representative days understate storage: with 25 days the model builds about twice as many batteries, and emissions in 2035 are 4-5 Mt higher in K0, K3 and K5. Results have not been checked against a full year of hours.
- **Grid physics.** Provinces are linked by transport capacities. There is no power flow, unit commitment, reserve or inertia requirement.
- **Foresight.** Solution years are solved one after the other, without anticipation. Years in between are interpolated.
- **Grants** enter the ledgers but not the investment decision, so K1 and K4 may understate what grants would build.
- **Demand does not respond to tariffs**, and there is no link to the wider economy. K7 therefore shares its power system with K6.
- **KEPCO calibration** meets the published 2027 plan in the run without new loads. The two fitted constants are held fixed to 2035 and in every scenario.
- **Curtailment is not unique**: surplus output can be curtailed or lost in storage at equal cost. Values can differ by up to 0.2 TWh between computers.

## Reproduction

- Published tables cannot be recomputed without the provincial network data ([network-data.md](network-data.md)).
- The download scripts in `pipelines/fetch` have not been run since they were moved to this repository. They may need changes where websites have changed.
