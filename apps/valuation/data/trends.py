"""Learn how each locality's prices moved, from the sales history, and test it.

Two steps. First, one regression explains each sale's price per square foot by what the property
is (size, type, rooms, age, condition, ...), where it is, and the year. That separates real price
movement from "more big houses happened to sell that year". What is left over, averaged per
locality and year, gives each locality its own price index.

Second, a straight line through the logarithm of that index is the locality's yearly growth, and
how far the years stray from the line is its uncertainty. A tree model cannot do this step: it
never predicts beyond the years it has seen.

The test (`backtest`) learns from the sales up to 2023 only and compares its forecast of 2026 with
what the full history shows, beside two simple guesses.
"""

import json
import math
from datetime import UTC, datetime
from pathlib import Path

from apps.valuation import features
from apps.valuation.data import forecast, localities, sales

VERSION = 1
PATH = Path(__file__).resolve().parent / "artifacts" / f"price-trends-{VERSION}.json"
BACKTEST_UNTIL = 2023
HORIZON = 5
SHRINK_SALES = 15  # a locality-year with few sales leans towards the city's
OWN_WEIGHT = 0.7  # a locality's own growth against its tier's
RANGE_Z = 1.28  # low and high span about 80% of outcomes

_NUMERIC = (
    "bedrooms", "bathrooms", "covered_area_sqft", "building_age", "condition", "corner_plot",
    "road_width_ft", "development", "amenity_count",
)  # fmt: skip


def _design(rows: list[dict], names: list[str], years: list[int]):
    """The regression's inputs: property details (a blank is its own signal), locality and year."""
    import numpy as np

    built = [features.build_features(row) for row in rows]
    columns = [np.array([f["log_area_sqft"] for f in built])]
    for subtype in features.SUBTYPES[1:]:
        columns.append(np.array([float(f["subtype"] == subtype) for f in built]))
    for name in _NUMERIC:
        values = np.array([f[name] for f in built], dtype=float)
        blank = np.isnan(values)
        known = values[~blank].mean() if (~blank).any() else 0.0
        columns.append(np.where(blank, known, values))
        columns.append(blank.astype(float))
    where = np.array([names.index(f["locality"]) for f in built])
    when = np.array([years.index(row["year"]) for row in rows])
    places = np.zeros((len(rows), len(names)))
    places[np.arange(len(rows)), where] = 1.0
    periods = np.zeros((len(rows), len(years)))
    periods[np.arange(len(rows)), when] = 1.0
    x = np.column_stack([*columns, places, periods[:, 1:]])
    y = np.log(np.array([row["price"] for row in rows])) - columns[0]  # log price per sq ft
    return x, y, where, when


def index_of(rows: list[dict]) -> tuple[dict[str, list[float]], list[int], dict[str, int]]:
    """({locality: log price level per year, 0 in the last}, the years, sales per locality)."""
    import numpy as np
    from threadpoolctl import threadpool_limits

    names = sorted(localities.load().base_rates)
    years = sorted({row["year"] for row in rows})
    x, y, where, when = _design(rows, names, years)
    with threadpool_limits(limits=1):
        weights, *_ = np.linalg.lstsq(x, y, rcond=None)
    left = y - x @ weights
    city = np.concatenate([[0.0], weights[-(len(years) - 1) :]])
    found, counts = {}, {}
    for number, name in enumerate(names):
        here = where == number
        counts[name] = int(here.sum())
        path = []
        for position in range(len(years)):
            cell = left[here & (when == position)]
            own = cell.sum() / (len(cell) + SHRINK_SALES)  # few sales: close to the city's year
            path.append(float(city[position] + own))
        found[name] = [value - path[-1] for value in path]
    return found, years, counts


def _line(values: list[float]) -> float:
    """The slope per year of a least-squares line through `values`."""
    count = len(values)
    middle, mean = (count - 1) / 2, sum(values) / count
    spread = sum((i - middle) ** 2 for i in range(count))
    return sum((i - middle) * (v - mean) for i, v in enumerate(values)) / spread


def trends_of(index: dict[str, list[float]]) -> dict[str, dict]:
    """{locality: {"slope": yearly log growth, "wobble": its uncertainty}}."""
    tiers = localities.load().tiers
    slopes = {name: _line(path) for name, path in index.items()}
    by_tier = {
        tier: sum(s for n, s in slopes.items() if tiers[n] == tier)
        / max(1, sum(tiers[n] == tier for n in slopes))
        for tier in localities.TIERS
    }
    found = {}
    for name, path in index.items():
        slope = OWN_WEIGHT * slopes[name] + (1 - OWN_WEIGHT) * by_tier[tiers[name]]
        steps = [b - a - slopes[name] for a, b in zip(path, path[1:], strict=False)]
        wobble = math.sqrt(sum(s * s for s in steps) / len(steps))
        found[name] = {"slope": slope, "wobble": wobble}
    return found


def backtest(rows: list[dict]) -> dict:
    """Learn up to `BACKTEST_UNTIL`, forecast the last year, and measure the miss (as a share of
    the price) against what the whole history shows, with two simple guesses beside it."""
    index, years, _ = index_of(rows)
    earlier, _, _ = index_of([row for row in rows if row["year"] <= BACKTEST_UNTIL])
    learnt = trends_of(earlier)
    ahead = years[-1] - BACKTEST_UNTIL
    fixed = forecast.load(1).annual_growth
    tiers = localities.load().tiers
    misses = {"learned": [], "fixed_rates": [], "no_change": []}
    for name, path in index.items():
        actual = math.exp(path[-1] - path[years.index(BACKTEST_UNTIL)])
        guesses = {
            "learned": math.exp(learnt[name]["slope"] * ahead),
            "fixed_rates": float((1 + fixed[tiers[name]].base) ** ahead),
            "no_change": 1.0,
        }
        for method, guess in guesses.items():
            misses[method].append(abs(guess - actual) / actual)
    return {
        "learned_until": BACKTEST_UNTIL,
        "forecast_year": years[-1],
        "mape": {method: round(sum(m) / len(m), 4) for method, m in misses.items()},
    }


def train(rows: list[dict] | None = None) -> dict:
    """The whole artifact."""
    rows = rows if rows is not None else sales.generate()
    index, years, counts = index_of(rows)
    learnt = trends_of(index)
    return {
        "version": VERSION,
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "sales": {"rows": len(rows), "seed": sales.SEED, "years": [years[0], years[-1]]},
        "localities_version": localities.load().version,
        "backtest": backtest(rows),
        "localities": {
            name: {
                "sales": counts[name],
                "index": [round(math.exp(v), 4) for v in index[name]],
                "slope": round(learnt[name]["slope"], 5),
                "wobble": round(learnt[name]["wobble"], 5),
            }
            for name in sorted(index)
        },
    }


def save(path: Path = PATH) -> dict:
    found = train()
    path.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    return found
