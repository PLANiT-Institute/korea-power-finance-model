"""Stored runs against reference/. Needs runs on the restricted network data:

    KPFM_NETWORK_DATA=... KPFM_OUTPUT=... kpfm run --all --workers 4
    KPFM_NETWORK_DATA=... KPFM_OUTPUT=... pytest tests/regression

Runs that have not been solved are skipped. Tolerances: objective and cost 1e-6 relative, emissions 0.01 Mt,
capacity 1 MW, ledger 1e-5 relative (at least 0.0001 trillion KRW). Curtailment has a wider tolerance, explained below.
"""

import pandas as pd
import pytest

from kpfm import analyze, assumptions, optimise, paths, runner, scenarios

REFERENCE = paths.ROOT / "reference"


def _stored(rid: str) -> bool:
    try:
        return not runner.read(rid)["synthetic_data"]
    except FileNotFoundError:
        return False


SOLVED = [r for r in scenarios.all_scenarios() if _stored(r)]
pytestmark = pytest.mark.skipif(not SOLVED, reason="no stored runs on the reference network data")


def _reference(name: str) -> pd.DataFrame:
    return pd.read_csv(REFERENCE / name)


def _compare(model: pd.DataFrame, name: str, keys: list[str], tolerance, ignore=()) -> None:
    """tolerance(column) = (relative, absolute)."""
    ref = _reference(name)
    ref = ref[ref["run"].isin(set(model["run"]))] if "run" in ref else ref
    both = ref.merge(model, on=keys, how="left", suffixes=("", "_model"), validate="one_to_one", indicator=True)
    assert (both["_merge"] == "both").all(), f"{name}: rows missing from the model"
    bad = []
    for c in [c for c in ref if c not in keys and c not in ignore]:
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
    if c.startswith("new_"):
        return 0.0, 1.0
    return (0.0, 0.01) if c == "co2_mt" else (1e-6, 1e-6)


def test_every_run():
    rows = []
    for rid in SOLVED:
        for y, r in runner.read(rid)["years"].items():
            built = {t: sum(v for k, v in r["built_mw"].items() if k.endswith(f" {t}_new")) for t in analyze.TECHS}
            rows.append(
                {
                    "run": rid,
                    "year": y,
                    "objective_krw": r["objective_krw"],
                    "co2_mt": r["co2_mt"],
                    "running_cost_bn": r["running_cost_bn"],
                    "investor_cost_bn": r["investment_cost_bn"]["investor"],
                    **{f"new_{t}_mw": v for t, v in built.items()},
                }
            )
    model = pd.DataFrame(rows)
    _compare(model[~model["run"].isin(["K7"])], "runs.csv", ["run", "year"], _run_tolerance)


def _read_as_in_reference(rid: str) -> dict:
    """Rate-shock runs with new plants valued without the shock in the social cost (docs/known_issues.md, KI-4)."""
    obj = _READ(rid)
    s = scenarios.all_scenarios()[rid]
    if s["wacc_shock"]:
        a = assumptions.load()
        before, vintages = {}, []
        for y, r in obj["years"].items():
            for plant, mw in r["built_mw"].items():
                vintages.append((plant, plant.split(" ", 1)[1].removesuffix("_new"), y, mw - before.get(plant, 0.0)))
            before = r["built_mw"]
            unshocked = optimise._investment_cost_bn(a, a["bundles"][s["bundle"]], vintages)
            r["investment_cost_bn"]["social"] = unshocked["social"]
    return obj


_READ = runner.read


def test_comparison_table(monkeypatch):
    monkeypatch.setattr(runner, "read", _read_as_in_reference)
    table = analyze.comparison(SOLVED)
    # The reference compares the +/-1% carbon-price runs with themselves; here they are compared with K0.
    differences = [c for c in table if c.startswith("diff_") and "S1" not in c] + ["cost_per_extra_tonne_krw"]
    is_check = table["group"] == "carbon price +/-1%"
    _compare(table[~is_check], "comparison.csv", ["run"], _comparison_tolerance)
    if is_check.any():
        _compare(table[is_check], "comparison.csv", ["run"], _comparison_tolerance, ignore=differences)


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
    _compare(analyze.wacc_by_tech(), "wacc_by_tech.csv", ["bundle"], lambda c: (1e-9, 0.0))


def test_ledgers():
    assert assumptions.load()["emissions"]["reproduce_2026_allowance_issues"], "the reference includes KI-1 and KI-2"
    if not {"REF", "S1"} <= set(SOLVED):
        pytest.skip("REF and S1 not solved")
    ids = [r for r in scenarios.ledger_runs() if r in SOLVED]
    table, _, _ = analyze.ledgers(ids)
    is_k1 = table["run"] == "K1"
    _compare(table[~is_k1], "ledger.csv", ["run", "year"], lambda c: (1e-5, 1e-4))
    # Grants in K1 depend on the wholesale price and so, slightly, on curtailment, which is not unique.
    _compare(table[is_k1], "ledger.csv", ["run", "year"], lambda c: (1e-5, 2e-3))
