"""The demo marketplace (`apps.governance.demo_data`): 100 varied Listings and five accounts."""

import io
from collections import Counter

import pytest
from django.core.management import call_command

from apps.catalog import filters
from apps.catalog import selectors as catalog
from apps.governance.demo_data import ACCOUNTS, credentials, rows, seed
from apps.identity import passwords
from apps.listings import selectors
from apps.listings.models import PropertyListing
from tests.listings.support import seed_cap, seed_media_policies


@pytest.fixture
def known():
    return {loc.name for loc in catalog.list_localities(catalog.list_cities()[0].id)}


@pytest.mark.django_db
def test_the_rows_are_one_hundred_varied_and_stable(known):
    first = rows.build_rows(known)
    assert first == rows.build_rows(known)  # the same data every run
    assert len(first) == 100
    assert len({row["title"] for row in first}) == 100
    kinds = Counter(row["kind"][2] for row in first)
    assert set(kinds) == {
        "house", "apartment", "residential_plot", "commercial_plot", "plot_file", "shop", "office",
    }  # fmt: skip
    assert len({row["locality"] for row in first}) >= 25
    assert {row["owner"] for row in first} == {a[1] for a in ACCOUNTS}
    assert min(len(row["text"]) for row in first) >= 250  # a paragraph, not a line
    assert len({row["text"] for row in first}) == 100
    assert len({a for row in first for a in row["amenities"]}) >= 15


def test_the_demo_passwords_meet_the_password_policy():
    for address, password in credentials():
        assert passwords.password_error(password, address) is None


@pytest.mark.django_db
def test_seeding_creates_published_listings_with_photos_and_repeats_safely():
    seed_cap()
    seed_media_policies()
    made = seed(6)
    assert made.accounts_created == 5 and made.listings_created == 6
    assert made.images_created >= 12
    again = seed(6)
    assert again.listings_created == 0 and again.accounts_existing == 5
    public = selectors.public_candidates(filters.parse({}), 50)
    assert len(public) == 6 and PropertyListing.objects.count() == 6


@pytest.mark.django_db
def test_the_command_prints_the_demo_sign_ins():
    seed_cap()
    seed_media_policies()
    out = io.StringIO()
    call_command("seed_demo_data", "--listings", "2", stdout=out)
    text = out.getvalue()
    assert "user1@sample.estate-ai.invalid  /  user1user1" in text
    assert "user5@sample.estate-ai.invalid  /  user5user5" in text
