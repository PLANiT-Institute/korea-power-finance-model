# Published results

Tables of version 1.1.0, discussed in [docs/results.md](../docs/results.md). Units are in the column names: `trn` and `bn` are trillion and billion KRW in constant 2025 prices.

| File | Content |
|---|---|
| `runs.csv` | Emissions, generation, new capacity and cost of 57 solved runs, by year |
| `comparison.csv` | One row per scenario: emissions, capacity, cost on three bases, differences (`diff_`) to the run in `compare_to` |
| `carbon_path.csv` | Derivation of the common carbon price |
| `wacc_by_tech.csv` | Cost of capital and levelised cost by bundle |
| `grid.csv` | Hosting limit, use and expansion by region and year |
| `ledger.csv` | Institutional ledgers by scenario and year |
| `ledger_summary.csv` | Ledger totals and present values |
| `ledger_flows.csv` | Payments by payer, payee and year |

The tables were computed with provincial network data that are not public ([docs/network-data.md](../docs/network-data.md)). To recompute and compare them, which takes about one hour on four cores:

```bash
export KPFM_NETWORK_DATA=/path/to/network KPFM_OUTPUT=/path/to/output
kpfm run --all --workers 4
pytest tests/regression
```
