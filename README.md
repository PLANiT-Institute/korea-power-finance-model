# Korea Power-Finance Model

[![CI](https://github.com/PLANiT-Institute/korea-power-finance-model/actions/workflows/ci.yml/badge.svg)](https://github.com/PLANiT-Institute/korea-power-finance-model/actions/workflows/ci.yml)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

An open model of the Korean power system and the institutions that finance it. It compares policy bundles for connecting large semiconductor and
data-centre loads: what gets built, what it costs, how much CO₂ is emitted, and **who pays**.

![Model structure](docs/figures/model.svg)

- **Power system.** Least-cost expansion and hourly dispatch of 17 provinces in 2027, 2030 and 2035, including storage and priced grid expansion. Built on
  [PyPSA](https://pypsa.org) and solved with [HiGHS](https://highs.dev).
- **Institutions.** Yearly ledgers to 2035 for KEPCO, government, the policy bank and electricity users, with tariffs, bonds and the statutory bond limit.
- **Policy.** Eight bundles that combine long-term contracts, grants, policy finance, public grid finance, allowance-market reform and tariff reform.

## Documentation

| Document | Contents |
|---|---|
| [**Model formulation**](docs/model.md) | Equations, notation, and where each equation is in the code |
| [**Data and assumptions**](docs/assumptions.md) | Every input with unit, value, evidence status and source |
| [**Scenarios**](docs/scenarios.md) | Policy bundles, demand cases and all 58 runs |
| [**Results**](docs/results.md) | Power system, cost, who pays, sensitivity |
| [**Limitations**](docs/limitations.md) | What the model leaves out and which inputs are weak |

## Main results

![Emissions and cost by bundle](docs/figures/headline.svg)

All bundles K0-K7 face the same carbon price. K0 keeps current rules; K1 and K2 add subsidies or policy finance; K3-K7 are built on long-term contracts.
On a social basis, only the bundles with long-term contracts cost less than K0. For investors every bundle is cheaper, because subsidies and policy finance move cost to others.
Read these as comparisons under the listed assumptions, not as forecasts: [80 of the 142 inputs](docs/assumptions.md#evidence) are judgement-based.

## Quick start

```bash
git clone https://github.com/PLANiT-Institute/korea-power-finance-model
cd korea-power-finance-model
python -m venv .venv && source .venv/bin/activate    # Python 3.12 or newer
pip install -e ".[dev]"

kpfm run --ids REF,S1,K0,K3 --workers 4               # about five minutes on four cores
kpfm analyze                                          # tables in output/tables
```

This uses the synthetic network in `data/example`, so the numbers have no meaning. `kpfm list` shows all scenarios.

**Change an assumption:** copy `data/inputs/assumptions.yaml`, edit it, and set `KPFM_ASSUMPTIONS` to the copy.
**Use your own network data:** follow [docs/network-data.md](docs/network-data.md) and set `KPFM_NETWORK_DATA`.

## Reproducibility

| Item | Available here |
|---|---|
| Code, all assumptions, all scenario definitions | Yes |
| Published result tables | Yes, in [`results/`](results/README.md) |
| Running every scenario on synthetic data | Yes |
| Recomputing the published tables | Requires provincial network data from a third party that cannot be redistributed |

With the network data, `pytest tests/regression` compares every published table with a new run. Unit tests and a solve on the synthetic data run in CI.

## Repository

```
data/inputs/assumptions.yaml   all inputs, one file
data/register/                 generated input register, list of sources
data/example/network/          synthetic network data
src/kpfm/                      model: network, optimise, finance, settlement, ledger, analyze
results/                       published tables
docs/                          documentation; assumptions, scenarios and results are generated
scripts/                       build_docs.py, make_example_data.py
pipelines/fetch/               download scripts for public statistics (optional)
tests/                         unit, identity and regression tests
```

## Citation and license

Jinsu Park (2026). *Korea Power-Finance Model*, version 1.1.0. See [`CITATION.cff`](CITATION.cff).

Code is released under the [MIT License](LICENSE). Documentation, input values and result tables are under CC BY 4.0, and the synthetic data under CC0; see
[`LICENSE-DATA.md`](LICENSE-DATA.md). Contributions are welcome: [`CONTRIBUTING.md`](CONTRIBUTING.md).
