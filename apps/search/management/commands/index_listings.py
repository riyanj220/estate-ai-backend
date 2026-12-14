"""Make the vectors of every public Listing (the backfill for ranking by meaning).

Searches make a few missing vectors on the way; this makes all of them, and makes again those
whose text changed or whose model differs from the one `AI_EMBEDDING_PROVIDER` names now.
Safe to run again.
"""

from django.core.management.base import BaseCommand, CommandError

from apps.catalog import filters
from apps.kernel.actor import Actor
from apps.kernel.ai import gateway
from apps.listings import selectors as listings
from apps.search.semantic import ranking

CHUNK = 25


class Command(BaseCommand):
    help = "Embed every public Listing's public text for ranking by meaning."

    def handle(self, *args, **options):
        actor = Actor.system()
        entries = listings.public_candidates(filters.parse({}), 100_000)
        self.stdout.write(f"{len(entries)} public Listings; model {gateway.embedding_model_key()}")
        made = 0
        for start in range(0, len(entries), CHUNK):
            chunk = entries[start : start + CHUNK]
            found = ranking.ensure_vectors(
                actor, chunk, budget=CHUNK, timeout=gateway.BACKFILL_EMBEDDING_TIMEOUT
            )
            if len(found) < len(chunk):
                raise CommandError("The embedding model could not be used; nothing more was made.")
            made += len(chunk)
        self.stdout.write(f"Done: {made} vectors are current.")
