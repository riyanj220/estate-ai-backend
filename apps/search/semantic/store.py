"""Stored Listing vectors: read, write and remove. Rows follow the public Listing, not the other
way round: a row of a Listing that is gone or no longer public is removed by the retention job."""

from datetime import datetime

from apps.listings import selectors as listings
from apps.search.models import ListingEmbedding


def current(listing_ids, model: str) -> dict:
    """{listing id: (source hash, vector)} of the rows made by `model`."""
    rows = ListingEmbedding.objects.filter(listing_id__in=list(listing_ids), embedding_model=model)
    return {r.listing_id: (r.source_hash, r.embedding) for r in rows}


def save(listing_id, source_hash: str, model: str, vector: list[float]) -> None:
    ListingEmbedding.objects.update_or_create(
        listing_id=listing_id,
        defaults={"source_hash": source_hash, "embedding_model": model, "embedding": vector},
    )


def remove(listing_id) -> None:
    ListingEmbedding.objects.filter(listing_id=listing_id).delete()


def purge_stale(now: datetime, dry_run: bool = False) -> int:
    """Remove the vectors of Listings that are deleted or no longer public."""
    stored = set(ListingEmbedding.objects.values_list("listing_id", flat=True))
    keep = listings.public_listing_ids(stored)
    gone = stored - keep
    if not dry_run and gone:
        ListingEmbedding.objects.filter(listing_id__in=gone).delete()
    return len(gone)
