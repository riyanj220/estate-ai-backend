from django.contrib.postgres.fields import ArrayField
from django.db import models


class ListingEmbedding(models.Model):
    """The vector of one public Listing's text, for ranking a search by meaning.

    Made from public fields only (never an address or any private field) and never compared across
    models: `embedding_model` names the model, `source_hash` the text it was made from, so an
    edited Listing is recognised as stale and embedded again. No foreign key: `search` reads
    Listings only through `listings.selectors`; the row is removed when the Listing is deleted.
    """

    listing_id = models.UUIDField(primary_key=True)
    source_hash = models.CharField(max_length=64)
    embedding_model = models.CharField(max_length=100)
    embedding = ArrayField(models.FloatField())
    updated_at = models.DateTimeField(auto_now=True)
