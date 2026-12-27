"""Stored runs against the published tables in results/. Needs runs on the restricted network data:

    KPFM_NETWORK_DATA=... KPFM_OUTPUT=... kpfm run --all --workers 4
    KPFM_NETWORK_DATA=... KPFM_OUTPUT=... pytest tests/regression

Runs that have not been solved are skipped. Tolerances: objective and cost 1e-6 relative, emissions 0.01 Mt,
capacity 1 MW, ledger 1e-5 relative (at least 0.0001 trillion KRW).
Curtailment has a wider tolerance, explained below.
"""

import pandas as pd
import pytest

from kpfm import analyze, paths, runner, scenarios

REFERENCE = paths.ROOT / "results"


def _stored(rid: str) -> bool:
    try:
        return not runner.read(rid)["synthetic_data"]
    except FileNotFoundError:
        return False


SOLVED = [r for r in scenarios.all_scenarios() if _stored(r)]
pytestmark = pytest.mark.skipif(not SOLVED, reason="no stored runs on the reference network data")


def _reference(name: str) -> pd.DataFrame:
    return pd.read_csv(REFERENCE / name)


def _compare(model: pd.DataFrame, name: str, keys: list[str], tolerance) -> None:
    """tolerance(column) = (relative, absolute)."""
    ref = _reference(name)
    ref = ref[ref["run"].isin(set(model["run"]))] if "run" in ref else ref
    both = ref.merge(model, on=keys, how="left", suffixes=("", "_model"), validate="one_to_one", indicator=True)
    assert (both["_merge"] == "both").all(), f"{name}: rows missing from the model"
    bad = []
    for c in [c for c in ref.select_dtypes("number") if c not in keys]:
        if c not in model:  # e.g. carbon-price columns while only capped runs are stored
            bad += [f"{c}: missing from the model"] if both[c].notna().any() else []
            continue
        x, y = both[c].astype(float), both[f"{c}_model"].astype(float)
        rel, absolute = tolerance(c)
        wrong = ((x - y).abs() > (rel * x.abs()).clip(lower=absolute)) | (x.isna() != y.isna())
        bad += [f"{[both.at[i, k] for k in keys]} {c}: reference {x[i]} model {y[i]}" for i in both.index[wrong]]
    assert not bad, f"{name}: {len(bad)} differences\n" + "\n".join(bad[:20])


def _comparison_tolerance(c: str) -> tuple[float, float]:
    if c.startswith("cost_per_"):
        return 1e-4, 100.0  # ratio of two small differences
    if c.startswith(("co2", "diff_co2")):
        return 0.0, 0.05 if "2027_2035" in c else 0.01
    if c.endswith("_gw"):
        return 0.0, 0.001
    if c == "curtailed_2035_twh":
        return 0.0, 0.2  # not unique: surplus output can be curtailed or lost in storage and links at the same cost
    if c.endswith("_twh"):
        return 1e-6, 0.01
    if c.endswith("_trn"):
        return 1e-6, 5e-4  # differences of totals near 400 trillion
    return 1e-6, 1e-6


def _run_tolerance(c: str) -> tuple[float, float]:
    if c.endswith("_twh"):
        return 0.0, 0.2  # see the note on curtailment above
    if c.startswith("new_"):
        return 0.0, 1.0
    return (0.0, 0.01) if c == "co2_mt" else (1e-6, 1e-6)


def test_every_run():
    _compare(analyze.runs_table(SOLVED), "runs.csv", ["run", "year"], _run_tolerance)


def test_comparison_table():
    _compare(analyze.comparison(SOLVED), "comparison.csv", ["run"], _comparison_tolerance)


def test_grid_table():
    def tolerance(c):
        return (1e-6, 1.0) if c.endswith("_mw") else (1e-6, 1.0 if c.startswith("value") else 1e-9)

    ids = [r for r in SOLVED if r in set(_reference("grid.csv")["run"])]
    _compare(analyze.grid_table(ids), "grid.csv", ["run", "year", "region", "kind"], tolerance)


def test_carbon_path():
    if "K0_cap" not in SOLVED:
        pytest.skip("K0_cap not solved")
    _compare(analyze.carbon_path(), "carbon_path.csv", ["year"], lambda c: (1e-6, 1e-6))


def test_wacc_table():
    _compare(analyze.wacc_by_tech(), "wacc_by_tech.csv", ["bundle"], lambda c: (1e-8, 0.0))


def test_ledgers():
    if not {"REF", "S1"} <= set(SOLVED):
        pytest.skip("REF and S1 not solved")
    ids = [r for r in scenarios.ledger_runs() if r in SOLVED]
    table, _, _ = analyze.ledgers(ids)
    is_k1 = table["run"] == "K1"
    _compare(table[~is_k1], "ledger.csv", ["run", "year"], lambda c: (1e-5, 1e-4))
    # Grants in K1 depend on the wholesale price and so, slightly, on curtailment, which is not unique.
    _compare(table[is_k1], "ledger.csv", ["run", "year"], lambda c: (1e-5, 2e-3))
