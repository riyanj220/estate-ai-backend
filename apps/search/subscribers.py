"""Event subscribers of `search`."""

from apps.listings.events import ListingDeleted
from apps.search.semantic import store


def on_listing_deleted(event: ListingDeleted) -> None:
    store.remove(event.listing_id)
