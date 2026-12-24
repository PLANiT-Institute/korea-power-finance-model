import numpy as np
import pandas as pd
import pytest

from kpfm import assumptions, demand, finance, network_data, scenarios, settlement


@pytest.fixture
def a():
    return assumptions.load()


def test_annuity():
    assert finance.annuity(0.06, 40) == pytest.approx(0.0664615, abs=1e-6)
    assert finance.annuity(0.0, 40) == 1 / 40


def test_present_value():
    assert finance.present_value({2026: 100, 2027: 105}, 0.05) == pytest.approx(200)


def test_interpolation_holds_ends():
    p = {2027: 1.0, 2030: 4.0}
    assert [assumptions.interpolate(p, y) for y in (2020, 2027, 2028, 2030, 2040)] == [1, 1, 2, 4, 4]


@pytest.mark.parametrize(
    ("bundle", "investor", "social"),
    [
        (None, 0.0652, 0.0652),
        ("K0", 0.0652, 0.0652),
        ("K1", 0.0512, 0.0652),  # interest support 2.0 points on 70% debt
        ("K2", 0.0542, 0.0652),
        ("K3", 0.0550, 0.0550),
        ("K4", 0.0410, 0.0550),
        ("K6", 0.0500, 0.0550),
    ],
)
def test_cost_of_capital(a, bundle, investor, social):
    b = a["bundles"][bundle] if bundle else None
    assert finance.wacc_investor(a, b) == pytest.approx(investor)
    assert finance.wacc_social(a, b) == pytest.approx(social)


def test_carbon_price(a):
    path = {2027: 100_000, 2030: 40_000, 2035: 250_000}
    k0, k6 = a["bundles"]["K0"], a["bundles"]["K6"]
    assert finance.carbon_price(a, k0, 2030) == 10_000
    assert finance.carbon_price(a, k0, 2030, path) == 40_000
    assert finance.carbon_price(a, k6, 2030, path) == 50_000  # reform floor binds


def test_auction_share(a):
    assert [finance.auction_share(a, None, y) for y in (2026, 2028, 2030, 2035)] == pytest.approx(
        [0.15, 0.325, 0.5, 0.5]
    )
    assert finance.auction_share(a, a["bundles"]["K6"], 2035) == pytest.approx(0.7)


def test_public_grid_finance_is_cheaper_and_shocks_shift_both(a):
    k3, k5 = a["bundles"]["K3"], a["bundles"]["K5"]
    assert (finance.grid_rate(a, k3), finance.grid_rate(a, k5)) == (0.06, 0.045)
    a["financing"]["wacc_thermal"] += 0.01
    assert finance.grid_rate(a, k5) == pytest.approx(0.055)


def test_demand_cases(a):
    d0 = demand.by_province(a, 2035)
    d3 = demand.by_province(a, 2035, case="D3")
    assert demand.total_twh(a, 2035, case="D1") < demand.total_twh(a, 2035)
    assert d3["Seoul"]["dc_avg_gw"] < d0["Seoul"]["dc_avg_gw"]
    for segment in demand.SEGMENTS:
        for case in demand.FLEXIBILITY:
            assert sum(demand.province_shares(a, segment, case).values()) == pytest.approx(1)


def test_settlement_reproduces_history(a):
    for row in settlement.history_check(a):
        assert abs(row["error"]) < 0.10, row


@pytest.mark.parametrize("days", [13, 25, 37])
def test_representative_days(days):
    hours = np.arange(8760)
    load = pd.DataFrame({"x": 100 + 10 * np.sin(hours / 200) + (hours == 5000) * 50.0})
    starts, weights = network_data.representative_days(load, days)
    assert len(starts) == days
    assert sum(weights) == 365
    assert starts[-1] == 5000 // 24 * 24
    with pytest.raises(ValueError, match="12k"):
        network_data.representative_days(load, 14)


def test_scenarios_are_complete(a):
    runs = scenarios.all_scenarios()
    for rid, s in runs.items():
        scenarios.apply(s, a)
        assert s["bundle"] is None or s["bundle"] in a["bundles"]
        assert s["compare_to"] is None or s["compare_to"] in runs
        order = scenarios.with_dependencies([rid])
        assert order[-1] == rid
        assert all(order.index(d) < order.index(rid) for d in scenarios.dependencies(rid))
    assert set(scenarios.ledger_runs()) <= set(runs)


def test_apply_leaves_inputs_alone(a):
    before = assumptions.fingerprint(a)
    changed = scenarios.apply(scenarios.all_scenarios()["K5_pub6"], a)
    assert changed["grid"]["rate_public"] == 0.06
    assert assumptions.fingerprint(a) == before


def test_unknown_input_is_rejected(a):
    s = scenarios.all_scenarios()["K0"] | {"changes": {"grid.rate_publik": 0.05}}
    with pytest.raises(KeyError, match="unknown input"):
        scenarios.apply(s, a)
