"""The 5-Year Price Forecast (Story 4.7): where this estimate has come from and where its
locality's own price trend would take it.

The trend is learnt from the sales history (`data.trends`, a committed artifact). Here it is only
applied: the past is the estimate moved back by the locality's price index, the future is the
estimate grown by its learnt yearly rate, and low and high widen with how unsteady the locality
has been. Pure and reproducible; never a promise.
"""

import json
import math
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache

from apps.valuation.data import trends

FORECAST_VERSION = 2  # 1 was one assumed growth rate per tier
PAST_YEARS = 5  # what "rose by x% a year" looks back over


@lru_cache(maxsize=1)
def _artifact() -> dict:
    return json.loads(trends.PATH.read_text(encoding="utf-8"))


def _money(amount: float) -> str:
    """To the nearest PKR 1 000, as a decimal string."""
    thousands = (Decimal(str(amount)) / 1000).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    return f"{thousands * 1000:.2f}"


def _percent(ratio: float) -> str:
    return f"{(ratio - 1) * 100:.1f}"


def compute(value: Decimal, locality: str) -> dict:
    """The stored and served shape; money as decimal strings. `locality` is a covered name."""
    data = _artifact()
    place = data["localities"][locality]
    today = float(value)
    first, last = data["sales"]["years"]
    index, slope, wobble = place["index"], place["slope"], place["wobble"]

    def ahead(years: int) -> dict:
        middle = today * math.exp(slope * years)
        spread = math.exp(trends.RANGE_Z * wobble * math.sqrt(years))
        return {
            "year": last + years,
            "low": _money(middle / spread),
            "base": _money(middle),
            "high": _money(middle * spread),
        }

    projection = [ahead(n) for n in range(1, trends.HORIZON + 1)]
    end = projection[-1]
    return {
        "version": FORECAST_VERSION,
        "horizon_years": trends.HORIZON,
        "low": end["low"],
        "base": end["base"],
        "high": end["high"],
        "annual_growth_percent": _percent(math.exp(slope)),
        "past_growth_percent": _percent((index[-1] / index[-1 - PAST_YEARS]) ** (1 / PAST_YEARS)),
        "sales": place["sales"],
        "history": [
            {"year": year, "value": _money(today * level / index[-1])}
            for year, level in zip(range(first, last + 1), index, strict=True)
        ],
        "projection": projection,
    }
