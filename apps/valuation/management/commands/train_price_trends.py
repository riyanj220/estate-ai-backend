"""Learn the price trend of every locality from the synthetic sales history and write
`data/artifacts/price-trends-<n>.json`, which the 5-year forecast reads.

Prints how far off a forecast of recent years would have been, beside two simple guesses.
"""

from django.core.management.base import BaseCommand

from apps.valuation.data import trends


class Command(BaseCommand):
    help = "Train the locality price trends from the synthetic sales history."

    def handle(self, *args, **options):
        found = trends.save()
        test = found["backtest"]
        self.stdout.write(f"Learnt from {found['sales']['rows']} sales into {trends.PATH.name}.")
        self.stdout.write(
            f"Test: learnt up to {test['learned_until']}, forecast {test['forecast_year']}. "
            "Average miss:"
        )
        for method, miss in test["mape"].items():
            self.stdout.write(f"  {method.replace('_', ' ')}: {miss:.1%}")
