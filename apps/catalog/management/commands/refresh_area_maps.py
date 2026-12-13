"""Fetches the maps of the areas that have none (`--name` fetches one again)."""

from django.core.management.base import BaseCommand

from apps.catalog.maps import fetching


class Command(BaseCommand):
    help = "Fetch area maps from OpenStreetMap for the localities that have none."

    def add_arguments(self, parser):
        parser.add_argument("--name", default="", help="fetch this locality's map again")

    def handle(self, *args, name: str, **options):
        rows = fetching.missing_localities(name)
        if not rows:
            self.stdout.write("Every area has its map." if not name else "No such area.")
            return
        for locality_id, locality in rows:
            result = fetching.fetch_map(locality_id, force=bool(name))
            self.stdout.write(f"{locality}: {result}")
