# Reference results

Result tables used as the target of `tests/regression`. They come from the research version of this model (private
repository, commit `ecc5ba2`, 2026-12-21) and were made with network data that are not public
([`docs/network_data.md`](../docs/network_data.md)). Column and province names were translated; values were not changed.

| File | Content |
|---|---|
| `runs.csv` | Objective, emissions, costs and new capacity of 57 solved runs in 2027, 2030 and 2035 |
| `comparison.csv` | Main table: emissions, costs, differences to the comparison run |
| `carbon_path.csv` | How the common carbon price is formed |
| `wacc_by_tech.csv` | Cost of capital and generation cost by bundle |
| `grid.csv` | Hosting limits, use and expansion by region |
| `ledger.csv` | Yearly ledgers. Includes the two errors described in [`docs/known_issues.md`](../docs/known_issues.md) |

Costs are in trillion KRW (`trn`), billion KRW (`bn`) or KRW as named, constant 2025 prices. Column definitions are in the
docstring of [`src/kpfm/analyze.py`](../src/kpfm/analyze.py).

These are research results under many assumptions. Read [`docs/limitations.md`](../docs/limitations.md) before quoting them.

Reproduce and compare (about one hour on four cores):

```bash
export KPFM_NETWORK_DATA=/path/to/network KPFM_OUTPUT=/path/to/output
kpfm run --all --workers 4
pytest tests/regression
```
