"""Event subscribers of `listings`."""

from apps.catalog.maps import fetching as area_maps
from apps.listings.events import ListingPublished
from apps.listings.models import ListingLocation


def on_listing_published(event: ListingPublished) -> None:
    """A Listing in a locality with no map yet gets one fetched."""
    location = ListingLocation.objects.filter(listing_id=event.listing_id).only("locality").first()
    if location is not None:
        area_maps.request_map(location.locality)
