import numpy as np
import pandas as pd
import pytest

from kpfm import assumptions, demand, finance, ledger, network, network_data, paths, scenarios, settlement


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
    if bundle:  # the table in docs/model.md is written by hand
        text = (paths.ROOT / "docs" / "model.md").read_text(encoding="utf-8")
        row = next(line for line in text.splitlines() if line.startswith(f"| {bundle} |"))
        assert row.endswith(f"| {investor:.2%} | {social:.2%} |")


def test_carbon_price(a):
    path = {2027: 100_000, 2030: 40_000, 2035: 250_000}
    k0, k6 = a["bundles"]["K0"], a["bundles"]["K6"]
    assert finance.carbon_price(a, k0, 2030) == 10_000
    assert finance.carbon_price(a, k0, 2030, path) == 40_000
    assert finance.carbon_price(a, k6, 2030, path) == 50_000  # reform floor binds


def test_auction_share(a):
    assert [finance.auction_share(a, None, y) for y in (2026, 2027, 2028, 2030, 2035)] == [0.15, 0.2, 0.3, 0.5, 0.5]
    assert finance.auction_share(a, a["bundles"]["K6"], 2035) == pytest.approx(0.7)


def test_public_grid_finance_is_cheaper_and_shocks_shift_both(a):
    k3, k5 = a["bundles"]["K3"], a["bundles"]["K5"]
    assert (finance.grid_rate(a, k3), finance.grid_rate(a, k5)) == (0.06, 0.045)
    shocked = scenarios.apply(scenarios.all_scenarios()["K5_shock_rs"], a)
    assert (finance.grid_rate(shocked, k3), finance.grid_rate(shocked, k5)) == pytest.approx((0.077, 0.062))
    a["grid"]["rate_kepco"] = 0.07
    assert (finance.grid_rate(a, k3), finance.grid_rate(a, k5)) == (0.07, 0.045)


def test_new_plants_reach_their_capacity_factor(a):
    data = network_data.load(paths.EXAMPLE_NETWORK)
    for days in (13, 25):
        t = data.time_slices(a, days)
        for tech, target in a["supply"]["capacity_factor"].items():
            for p in data.provinces:
                mean = (t["profiles"][(f"{tech}_new", p)] * t["weights"]).sum() / t["weights"].sum()
                assert mean == pytest.approx(target, abs=1e-9), (tech, p, days)
    a["supply"]["capacity_factor"]["wind"] = 0.99
    with pytest.raises(ValueError, match="cannot be reached"):
        data.time_slices(a, 13)


def _run(solar, offshore=0.0):
    zero = dict.fromkeys(range(2026, 2036), 0.0)
    return {"new_solar_gw": {**zero, **solar}, "new_wind_gw": zero, "new_offshore_gw": {**zero, 2035: offshore}}


def test_only_capacity_above_s1_is_supported(a):
    """Capacity that catches up with S1, or returns to an earlier level, is not supported again."""
    settled = {y: {"unit": {"renewable": 120.0}} for y in range(2026, 2036)}
    s1 = _run({y: 5.0 for y in range(2026, 2036)})
    run = _run({2026: 1.0, 2027: 4.0, 2028: 8.0, 2029: 6.0, 2030: 7.0, **{y: 7.0 for y in range(2031, 2036)}})
    support = ledger.project_support(a, a["bundles"]["K3"], run, s1, settled)
    capex_2028 = finance.capex_at(a["tech"]["solar"]["capex"], 2028)
    assert [y for y, r in support.items() if r["capex"]] == [2028]
    assert support[2028]["capex"] == pytest.approx(3e6 * capex_2028 / 1e8)


def test_incomplete_assumptions_file_is_rejected(tmp_path):
    text = paths.DEFAULT_ASSUMPTIONS.read_text(encoding="utf-8")
    file = tmp_path / "a.yaml"
    file.write_text(text.replace("  lng_usd_mmbtu:", "  lng_usd_mmbtuu:"), encoding="utf-8")
    with pytest.raises(ValueError, match="missing fuel.lng_usd_mmbtu, unknown fuel.lng_usd_mmbtuu"):
        assumptions.load(file)
    file = tmp_path / "b.yaml"
    file.write_text("fuel: {value: [", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid YAML"):
        assumptions.load(file)


def test_inputs_that_do_not_fit_are_rejected(a):
    data = network_data.load(paths.EXAMPLE_NETWORK)
    network.check_inputs(a, data)
    a["new_load"]["datacentre"]["province_share"] = {"Gyeonggi": 0.5, "Kyonggi": 0.4}
    del a["emissions"]["cap_mt"][2030]
    with pytest.raises(ValueError, match="0.900 instead of 1.*Kyonggi.*cap_mt lacks 2030"):
        network.check_inputs(a, data)


def test_offshore_wind_lowers_the_wholesale_price(a):
    zero = dict.fromkeys(range(2026, 2036), 0.0)
    cal, smp = settlement.calibrate(a), {}
    for tech in ("solar", "offshore", "other_re"):
        series = {f"gen_{c}": zero for c in settlement.SOURCE_OF} | {"battery_cost_bn": zero}
        series |= {"gen_lng": dict.fromkeys(zero, 80.0), f"gen_{tech}": dict.fromkeys(zero, 20.0)}
        smp[tech] = settlement.settle(a, series, cal)[2035]["smp"]
    assert smp["offshore"] == smp["solar"] < smp["other_re"]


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
