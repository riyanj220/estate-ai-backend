"""Create the demo marketplace: five accounts (`user1` to `user5`) and up to 100 varied Listings.

    python manage.py seed_demo_data [--listings N]

Development settings only (same guard as `seed_sample_data`; `SEED_ALLOWED` for a remote
development database). Safe to repeat. The demo records sit on the reserved sample domain, so
`seed_sample_data --reset` removes them too.
"""

from django.core.management.base import BaseCommand, CommandError

from apps.governance import demo_data
from apps.listings import sample_data as base


class Command(BaseCommand):
    help = "Create the test accounts user1..user5 and 100 varied Listings. Development only."

    def add_arguments(self, parser):
        parser.add_argument("--listings", type=int, default=demo_data.DEFAULT_COUNT)

    def handle(self, *args, listings, **options):
        try:
            report = demo_data.seed(listings)
        except base.SeedRefused as refusal:
            raise CommandError(str(refusal)) from None
        self.stdout.write(
            f"Accounts created {report.accounts_created}, existing {report.accounts_existing}; "
            f"Listings created {report.listings_created}, photos {report.images_created}."
        )
        self.stdout.write("Sign in with:")
        for address, password in demo_data.credentials():
            self.stdout.write(f"  {address}  /  {password}")
