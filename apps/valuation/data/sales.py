"""A synthetic history of Karachi property sales, 2018 to 2026, that the price trends are learnt
from. Standard library only, reproducible from a seed; every number is invented for the project
(`docs/modules/valuation.md`), none is market data.

Each sale is a property like those of `generator`, priced as today's model world would price it
and then moved back in time by its locality's price level of that year. The levels differ per
locality: each has its own growth, a swing shared by the whole city and noise of its own. The
trend training never sees these levels, only the sales.
"""

import math
import random

from apps.valuation.data import generator, localities

SEED = 20261212
SALES = 40_000
FIRST_YEAR, LAST_YEAR = 2018, 2026
YEARS = tuple(range(FIRST_YEAR, LAST_YEAR + 1))

# The typical yearly growth of a locality of each tier; each locality draws its own around it.
TIER_GROWTH = {"premium": 0.10, "upper_mid": 0.09, "mid": 0.075, "affordable": 0.06}
LOCALITY_SPREAD = 0.025
# A swing of the whole city on top, per year: a slow 2019-20, a boom, a cooling in 2023.
CITY_SWING = {2019: -0.02, 2020: -0.05, 2021: 0.05, 2022: 0.06, 2023: -0.04, 2025: 0.01}


def levels(seed: int = SEED) -> dict[str, dict[int, float]]:
    """{locality: {year: price level, 1.0 in the last year}}. What the sales are drawn from."""
    rng = random.Random(seed)  # noqa: S311 - synthetic data, not cryptography
    table = localities.load()
    found = {}
    for name in sorted(table.base_rates):
        growth = rng.gauss(TIER_GROWTH[table.tiers[name]], LOCALITY_SPREAD)
        wobble = rng.uniform(0.01, 0.04)  # some places are steadier than others
        log_level, path = 0.0, {FIRST_YEAR: 0.0}
        for year in YEARS[1:]:
            log_level += math.log1p(growth + CITY_SWING.get(year, 0.0)) + rng.gauss(0, wobble)
            path[year] = log_level
        found[name] = {year: math.exp(path[year] - path[LAST_YEAR]) for year in YEARS}
    return found


def generate(seed: int = SEED, sales: int = SALES) -> list[dict]:
    """`sales` rows: the fields of a Listing plus `year` and `price` (what it sold for, PKR)."""
    rng = random.Random(seed + 1)  # noqa: S311
    history = levels(seed)
    homes = generator.generate(seed + 2, sales)
    rows = []
    for home in homes:
        year = rng.choice(YEARS)
        price = home["price"] * history[home["locality"]][year]
        rows.append({**home, "year": year, "price": round(price, -3)})
    return rows
