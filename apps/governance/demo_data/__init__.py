"""A demo marketplace for manual testing and the final-year demonstration: 100 varied Listings
and five accounts with simple credentials.

It is separate from the fixed sample set in `apps.listings.sample_data` (which tests rely on) and
reuses its machinery: accounts are created through the identity service on the reserved sample
domain, every Listing is a Draft completed with `apply_updates`, given real photographs through
`upload_image` and published as the system actor with `kind="seed"`. So `seed_sample_data
--reset` removes this data too, and nothing here can run in production (`require_allowed`).
Everything is deterministic: two runs make the same Listings.
"""

from apps.governance.demo_data.accounts import ACCOUNTS, credentials
from apps.governance.demo_data.build import DEFAULT_COUNT, seed

__all__ = ["ACCOUNTS", "DEFAULT_COUNT", "credentials", "seed"]
