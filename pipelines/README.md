# Downloading public statistics

`fetch/` holds the scripts behind several observed inputs. The model does not need them: the values it uses are already in
`data/inputs/assumptions.yaml`.

| Script | Source | Key |
|---|---|---|
| `kepco_dart.py` | KEPCO financial statements, DART | `DART_API_KEY` |
| `bond_yields.py` | Bond yields, KOFIA | |
| `power_market.py` | SMP, settlement prices, REC trades | |
| `capacity.py` | Generation capacity and utilisation, EPSIS | |
| `supply_demand.py` | Demand, sales, trade and peak load, EPSIS | |
| `fuel_fx_carbon.py` | Fuel cost, exchange rate, allowance prices | `ECOS_API_KEY` (without it the sample key is used, ten rows per request) |

```bash
pip install -e ".[fetch]"
export DART_API_KEY=...            # never commit keys
python pipelines/fetch/kepco_dart.py
```

Files go to `data/raw/`, which git ignores. `data/raw/MANIFEST.csv` records source, date and checksum. The files stay under the terms of their
publishers, so check these before sharing. Requests are made slowly on purpose; please keep it that way.

The scripts were not run again after being moved here (see [limitations](../docs/limitations.md)).
