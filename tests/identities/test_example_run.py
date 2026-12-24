"""Solve a few scenarios on the synthetic example and check identities that must hold on any data."""

import pytest

from kpfm import analyze, assumptions, ledger, paths, runner, scenarios

RUNS = ["REF", "S1", "K0_cap", "K0", "K5", "K7"]


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """KPFM_OUTPUT with solved example runs. Set KPFM_TEST_OUTPUT to reuse a folder."""
    import os

    folder = os.environ.get("KPFM_TEST_OUTPUT") or tmp_path_factory.mktemp("output")
    with pytest.MonkeyPatch.context() as m:
        m.setenv("KPFM_OUTPUT", str(folder))
        m.setenv("KPFM_NETWORK_DATA", str(paths.EXAMPLE_NETWORK))
        runner.solve_many(RUNS, workers=os.cpu_count() or 1)
        yield {r: runner.read(r) for r in RUNS}


def _years(runs):
    return [(rid, y, r) for rid, obj in runs.items() for y, r in obj["years"].items()]


def test_optimal_and_all_demand_served(runs):
    for rid, y, r in _years(runs):
        assert r["status"].startswith("ok:optimal"), (rid, y)
        assert r["unserved_twh"] < 1e-6, (rid, y)
        assert abs(r["balance_error_mwh"]) < 1.0, (rid, y)


def test_objective_equals_sum_of_costs(runs):
    """The objective values all new plants at this year's prices, so only the first year can be compared."""
    for rid, y, r in _years(runs):
        if y != 2027:
            continue
        total = sum(r[k] for k in ("running_cost_bn", "allowance_cost_bn", "unserved_cost_bn"))
        total += r["investment_cost_bn"]["investor"] + r["grid"]["annual_cost_bn"]
        assert total * 1e9 == pytest.approx(r["objective_krw"], rel=1e-6), rid


def test_caps_hold(runs):
    cap = assumptions.load()["emissions"]["cap_mt"]
    for y, r in runs["K0_cap"]["years"].items():
        assert r["co2_mt"] <= cap[y] + 1e-6
        assert r["cap_excess_mt"] < 1e-6


def test_grid_expansion_is_paid_bounded_and_kept(runs):
    a = assumptions.load()
    for rid, obj in runs.items():
        before: dict = {}
        for y, r in obj["years"].items():
            for row in r["grid"]["rows"]:
                tiers = {t: row[f"{t}_mw"] for t in a["grid"]["tiers"] if f"{t}_mw" in row}
                assert row["used_mw"] <= row["limit_mw"] + sum(tiers.values()) + 1e-3, (rid, y)
                for t, mw in tiers.items():
                    assert mw <= a["grid"]["tiers"][t]["max_share"][y] * row["limit_mw"] + 1e-3, (rid, y, t)
                    assert mw >= before.get((t, row["region"]), 0.0) - 1e-3, (rid, y, t)
                    before[(t, row["region"])] = mw


def test_carbon_path_comes_from_capped_run(runs):
    s = scenarios.all_scenarios()["K0"]
    expected = scenarios.carbon_path(s, assumptions.load(), runs["K0_cap"]["years"])
    assert runs["K0"]["carbon_path"] == expected


def test_k7_uses_k6_dispatch(runs):
    assert scenarios.all_scenarios()["K7"]["dispatch_from"] == "K6"
    assert runs["K7"]["id"] == "K6"


def test_ledger_identities(runs):
    a = assumptions.load()
    k = a["kepco"]
    for rid in ("K0", "K5", "K7"):
        out = analyze.ledger_of(rid)
        cash, bonds, reserves = k["cash_end_eok"][-1], k["bonds_end_eok"][-1], k["reserves_eok"][-1]
        for r in out["rows"]:
            cash += r["kepco_free_cash"] + r["kepco_bonds_issued"] - r["kepco_bonds_redeemed"]
            bonds += r["kepco_bonds_issued"] - r["kepco_bonds_redeemed"]
            reserves += r["kepco_net_income"]
            assert (r["kepco_cash"], r["kepco_bonds"], r["kepco_reserves"]) == pytest.approx((cash, bonds, reserves))
            flows = [f for f in out["flows"] if f["year"] == r["year"]]
            paid = sum(f["amount"] for f in flows if f["payer"] == "government")
            assert paid == pytest.approx(r["gov_spending"])
            to_users = sum(f["amount"] for f in flows if f["payee"] == "consumers")
            from_users = sum(f["amount"] for f in flows if f["payer"] == "consumers")
            assert from_users - to_users == pytest.approx(r["consumer_bill"])


def test_who_pays_for_the_grid(runs):
    k0, k5 = (analyze.ledger_of(r)["rows"] for r in ("K0", "K5"))
    assert sum(r["gov_grid"] for r in k0) == 0
    assert sum(r["kepco_grid_investment"] for r in k5) == pytest.approx(0)
    spent = runs["K5"]["years"][2035]["grid"]["capex_krw"] / 1e8
    assert sum(r["gov_grid"] for r in k5) == pytest.approx(spent)


def test_2026_allowance_correction(runs):
    """KI-1: with the switch off, reform bundles also sell allowances at the current price in 2026."""
    a = assumptions.load()
    assert analyze.ledger_of("K7", a)["rows"][0]["auction_revenue"] == 0
    a["emissions"]["reproduce_2026_allowance_issues"] = False
    corrected = analyze.ledger_of("K7", a)["rows"][0]["auction_revenue"]
    price = runs["K7"]["carbon_path"][2027]
    expected = runs["K7"]["years"][2027]["allowance_cost_bn"] * 10 * 0.15 * 10_000 / price
    assert corrected == pytest.approx(expected)


def test_calibration_converges(runs):
    a = assumptions.load()
    out = ledger.calibrate_kepco(a, runs["REF"]["years"])
    assert out["bonds_2027"] == pytest.approx(a["kepco"]["target_2027_eok"]["bonds"], abs=1.0)


def test_tables_are_written(runs):
    written = {f.name for f in analyze.write_all()}
    assert {"comparison.csv", "ledger.csv", "ledger_summary.csv", "ledger_flows.csv", "carbon_path.csv"} <= written
