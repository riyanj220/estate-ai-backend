"""The price trends are learnt from a synthetic sales history and tested on years they never saw."""

import json
import math

from apps.valuation.data import localities, sales, trends


def test_the_sales_history_is_reproducible_and_spans_the_years():
    first = sales.generate(sales=2000)
    assert first == sales.generate(sales=2000)
    assert {row["year"] for row in first} == set(sales.YEARS)
    assert {row["subtype"] for row in first} == {"house", "apartment", "residential_plot"}
    assert all(row["price"] > 0 for row in first)


def test_the_committed_trends_cover_every_locality_and_match_a_fresh_training():
    committed = json.loads(trends.PATH.read_text())
    assert set(committed["localities"]) == set(localities.load().base_rates)
    fresh = trends.train()
    for name, place in fresh["localities"].items():
        held = committed["localities"][name]
        assert held["sales"] == place["sales"]
        assert math.isclose(held["slope"], place["slope"], abs_tol=1e-3), name


def test_the_forecast_beats_both_simple_guesses_on_years_it_never_saw():
    miss = json.loads(trends.PATH.read_text())["backtest"]["mape"]
    assert miss["learned"] < miss["fixed_rates"] < miss["no_change"]
    assert miss["learned"] < 0.08


def test_the_training_recovers_the_growth_hidden_in_the_sales():
    """The sales are drawn from per-locality price levels the training never sees."""
    hidden = sales.levels()
    committed = json.loads(trends.PATH.read_text())["localities"]
    errors = []
    for name, place in committed.items():
        truth = math.log(hidden[name][sales.LAST_YEAR] / hidden[name][2021]) / 5
        learnt = math.log(place["index"][-1] / place["index"][-6]) / 5
        errors.append(abs(learnt - truth))
    assert sum(errors) / len(errors) < 0.02  # within two points of yearly growth on average
