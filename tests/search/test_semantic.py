"""Ranking by meaning (the stub's bag-of-words vectors stand in for the real model)."""

import io
import json
import time
import uuid
from datetime import UTC, datetime

import pytest
from django.core.management import call_command
from django.test import Client

from apps.catalog import filters
from apps.kernel import runtime
from apps.kernel.actor import Actor
from apps.kernel.ai import gateway
from apps.kernel.ai.stub import stub
from apps.listings import selectors as listings
from apps.search.models import ListingEmbedding
from apps.search.semantic import ranking, store, text
from tests.api.test_public_search_api import published
from tests.listings.support import make_account, random_email, seed_cap

pytestmark = pytest.mark.django_db
SYSTEM = Actor.system()


@pytest.fixture(autouse=True)
def clean_stub():
    seed_cap(200)
    stub.reset()
    yield
    runtime.shutdown()
    stub.reset()


def set_text(listing_id, **fields):
    from apps.listings.models import PropertyListing

    PropertyListing.objects.filter(id=listing_id).update(**fields)


def three():
    owner = make_account(random_email())
    quiet = published(owner, 1)
    busy = published(owner, 2)
    other = published(owner, 3)
    set_text(quiet, description="quiet street garden family friendly home with trees")
    set_text(busy, description="noisy main road shop front traffic")
    set_text(other, description="modern kitchen marble floors")
    return quiet, busy, other


def test_the_closest_meaning_comes_first_and_vectors_are_kept():
    quiet, busy, other = three()
    result = ranking.rank(SYSTEM, filters.parse({}), "quiet family friendly garden")
    assert result.ranked
    assert str(result.entries[0].listing.id) == quiet
    assert ListingEmbedding.objects.count() == 3
    assert {r.embedding_model for r in ListingEmbedding.objects.all()} == {
        gateway.embedding_model_key()
    }


def test_the_hard_filters_still_decide_who_can_appear():
    quiet, busy, other = three()
    set_text(quiet, purpose="rent")
    result = ranking.rank(SYSTEM, filters.parse({"purpose": ["sale"]}), "quiet family garden")
    assert quiet not in {str(e.listing.id) for e in result.entries}


def test_an_edited_listing_is_embedded_again_and_an_unchanged_one_is_not():
    quiet, busy, other = three()
    ranking.rank(SYSTEM, filters.parse({}), "garden")
    stub.requests.clear()
    ranking.rank(SYSTEM, filters.parse({}), "garden")
    assert sum(len(r.texts) for r in stub.requests) == 1  # only the meaning itself
    set_text(busy, description="now a quiet garden house")
    stub.requests.clear()
    ranking.rank(SYSTEM, filters.parse({}), "garden")
    assert sum(len(r.texts) for r in stub.requests) == 2  # the meaning and the one edited text


def test_the_text_is_public_fields_only():
    quiet, *_ = three()
    entry = listings.public_candidates(filters.parse({}), 10)[0]
    sent = text.listing_text(entry)
    assert entry.listing.title in sent and "@" not in sent


def test_without_a_usable_model_nothing_is_ranked():
    three()
    stub.fail_with = RuntimeError("boom")
    result = ranking.rank(SYSTEM, filters.parse({}), "garden")
    assert not result.ranked and result.entries == ()


def test_no_meaning_is_no_ranking():
    three()
    assert not ranking.rank(SYSTEM, filters.parse({}), "   ").ranked


def test_a_deleted_or_hidden_listing_loses_its_vector():
    quiet, busy, other = three()
    ranking.rank(SYSTEM, filters.parse({}), "garden")
    store.remove(uuid.UUID(busy))
    assert ListingEmbedding.objects.count() == 2
    ListingEmbedding.objects.create(
        listing_id=uuid.uuid4(), source_hash="x", embedding_model="m", embedding=[0.0]
    )
    assert store.purge_stale(datetime.now(UTC)) == 1
    assert ListingEmbedding.objects.count() == 2


def test_the_search_answer_carries_matches_for_the_soft_wishes():
    quiet, busy, other = three()
    stub.reply = json.dumps({"categories": [], "meaning": "quiet family friendly garden"})
    response = Client().post(
        "/api/v1/public/search",
        json.dumps({"query": "ghar jo shant aur family ke liye ho"}),
        "application/json",
    )
    body = response.json()
    assert body["meaning"] == "quiet family friendly garden"
    assert body["matches"][0]["id"] == quiet


def test_why_is_the_closest_sentence_of_the_listings_own_description():
    quiet, busy, other = three()
    set_text(
        quiet,
        description="Close to the market and shops. A quiet street with a family friendly garden.",
    )
    response = Client().post(
        "/api/v1/public/search/why",
        json.dumps({"listing_id": quiet, "meaning": "quiet family friendly garden"}),
        "application/json",
    )
    assert response.status_code == 200, response.content
    assert response.json() == {"sentence": "A quiet street with a family friendly garden."}


def test_why_has_no_sentence_when_nothing_is_close_and_is_404_for_a_hidden_listing():
    quiet, *_ = three()
    post = lambda body: Client().post(  # noqa: E731
        "/api/v1/public/search/why", json.dumps(body), "application/json"
    )
    assert post({"listing_id": quiet, "meaning": "swimming pool"}).json() == {"sentence": ""}
    assert post({"listing_id": str(uuid.uuid4()), "meaning": "garden"}).status_code == 404
    assert post({"listing_id": quiet}).status_code == 400


def test_the_backfill_waits_longer_than_a_search_does(monkeypatch):
    """A slow computer loading the local model must not fail the first start."""
    three()
    quick = stub.embed

    def slow(texts, *, timeout):
        time.sleep(0.2)
        return quick(texts, timeout=timeout)

    monkeypatch.setattr(gateway, "EMBEDDING_TIMEOUT", 0.05)
    monkeypatch.setattr(stub, "embed", slow)
    call_command("index_listings", stdout=io.StringIO())
    assert ListingEmbedding.objects.count() == 3
