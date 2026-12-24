# korea-power-finance-model

[한국어](README.ko.md)

An open model of the Korean power system and of the institutions that pay for it. It asks one question: when large
semiconductor and data-centre loads connect, how do different policy bundles change **what is built, what it costs, how
much CO2 is emitted, and who pays**?

The model has two steps:

1. **Power system.** A linear optimisation (PyPSA, HiGHS) chooses new plants, batteries and grid expansion and runs the
   system in 17 provinces for 2027, 2030 and 2035.
2. **Ledgers.** The results are turned into yearly accounts for 2026-2035: KEPCO (the single buyer), government, the
   policy bank and electricity users, including KEPCO's bonds and its legal bond limit.

## What you can and cannot reproduce

| | With this repository alone |
|---|---|
| Run every scenario on a **synthetic example** network | Yes. The numbers have no meaning; they show that the model works |
| Read and change every assumption | Yes: [`data/inputs/assumptions.yaml`](data/inputs/assumptions.yaml) |
| Reproduce the tables in [`reference/`](reference/SOURCE.md) | **No.** They need province-level network data that we cannot redistribute. With that data, `pytest tests/regression` checks every number |
| Use your own network data | Yes: eight files, described in [`docs/network_data.md`](docs/network_data.md) |

## Quick start

Needs Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

kpfm list                            # scenario sets
kpfm run --ids REF,S1,K0,K3 --workers 4   # also solves K0_cap, which sets the carbon price
kpfm analyze                         # tables in output/tables
pytest tests/unit                    # quick checks, no solving
```

The five runs take about five minutes on four cores. One run (three years) takes about two to four minutes on one core, about ten with 25 representative days. Stored runs are used again as long as inputs, network data
and scenario stay the same.

## Policy bundles

| Bundle | What changes against K0 |
|---|---|
| K0 | Current rules |
| K1 | Investment grants and interest support |
| K2 | Policy loans and credit guarantees |
| K3 | Long-term fixed-price contracts for new solar and wind |
| K4 | K3 + investment grants and interest support |
| K5 | K3 + government pays for grid expansion |
| K6 | K3 + emissions-trading reform and foreign capital |
| K7 | K6 + cost-reflective tariffs with a rebate for energy-intensive industry |

In the main comparison all bundles face the same carbon price and no emissions cap, so differences come from the
bundle. All 58 scenarios are in [`docs/scenarios.md`](docs/scenarios.md).

## Read before using results

Of the 144 documented inputs, 105 are assumptions and 88 of those have no source. The most important ones are grid expansion costs, the
cost of capital under each policy, and the assumed 4.5% rate for public grid finance. Results show how the parts fit
together under these assumptions; they are not forecasts. See [`docs/limitations.md`](docs/limitations.md) and
[`docs/known_issues.md`](docs/known_issues.md).

## Contents

| Folder | |
|---|---|
| `src/kpfm` | The model. `network.py` and `optimise.py` = power system, `settlement.py` and `ledger.py` = accounts |
| `data/inputs` | One file with every assumption: value, unit, status, source, note |
| `data/register` | Assumption table (generated) and list of sources |
| `data/example` | Synthetic network data |
| `reference` | Result tables used as the target of the regression test |
| `pipelines/fetch` | Scripts that download public statistics. Not needed to run the model |
| `docs` | [Method](docs/methodology.md), [scenarios](docs/scenarios.md), [assumptions](docs/assumptions.md), [limitations](docs/limitations.md), [known issues](docs/known_issues.md), [network data](docs/network_data.md) |

## Changing assumptions

Copy `data/inputs/assumptions.yaml`, change values, and point `KPFM_ASSUMPTIONS` at the copy. To change the file in the
repository, edit it and run `kpfm register build-docs`; a test checks that the generated table is up to date. Variants
of single inputs can also be written as scenarios in `src/kpfm/scenarios.yaml` (`changes:`).

## Licence and citation

Code: MIT. Documentation, input values and tables: CC BY 4.0. Synthetic example: CC0. See [`LICENSE`](LICENSE) and
[`LICENSE-DATA.md`](LICENSE-DATA.md). To cite, use [`CITATION.cff`](CITATION.cff).

The code was written with the help of an AI coding assistant.
