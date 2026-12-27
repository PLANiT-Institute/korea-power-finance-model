# Network data

The model reads one folder with eight files. `KPFM_NETWORK_DATA` points to it; the default is the synthetic example in
`data/example/network`, written by `scripts/make_example_data.py`.

| File | Content |
|---|---|
| `meta.yaml` | `name`, `synthetic` (true or false), `target_year` of the capacities, `nuclear_max_capacity_factor` (hourly limit), `coal_max_capacity_factor` (yearly limit) |
| `provinces.csv` | `province`, `region` (SEOUL, CHUNG, YEONG or HONAM), `pumped_hydro_mw` |
| `capacity_mw.csv` | One row per carrier (`nuclear`, `coal`, `lng`, `solar`, `wind`, `other_re`), one column per province. Only the shares between provinces are used |
| `links.csv` | `from`, `to`, `capacity_mw`, `efficiency`. One row per direction |
| `load_mw.csv` | 8,760 hours, one column per province. Only the pattern is used; the level comes from the assumptions |
| `profile_solar.csv`, `profile_wind.csv` | 8,760 hours of availability between 0 and 1: a `national` column and, optionally, one per province |
| `vre_realisation.csv` | `carrier`, `province`, `factor`: share of planned solar and wind output left after bottlenecks inside the province. Missing means 1 |

Province names must be those used in `data/inputs/assumptions.yaml` (Seoul, Gyeonggi, ..., Jeju). The model checks the folder
when it loads it.

## Data behind the published results

The tables in `results/` were computed with a 17-province aggregate of a synthetic nodal model of the Korean grid built on the
KPG193 test system. The aggregate comes from a third party and is not public, so it is not included. If you have access to it or
to a similar data set, save it in the format above **outside** this repository or in `data/network/`, which git ignores.
