# Contributing

Issues and pull requests are welcome, especially better evidence for inputs marked *assumed* in [docs/assumptions.md](docs/assumptions.md).

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check .
pytest tests/unit          # seconds
pytest tests/identities    # solves six runs on synthetic data, about five minutes
```

- **Inputs** live only in `data/inputs/assumptions.yaml`. Each needs a unit, a status, a source id from `data/register/sources.csv` (unless it is *assumed* or
  *design*) and a note. Then run `python scripts/build_docs.py`.
- **Scenarios** live in `src/kpfm/scenarios.yaml`. A variant of an input is a `changes:` line, not new code.
- **Model changes** that alter the optimisation raise `MODEL_REVISION` in `src/kpfm/runner.py` and update [docs/model.md](docs/model.md).
- Never commit restricted network data, downloaded raw data or API keys.
