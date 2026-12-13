"""The stored maps of localities: seeded, fetched when needed, kept only when believable."""

import pytest

from apps.catalog import selectors
from apps.catalog.maps import fetching
from apps.catalog.models import AreaMap, City, Locality
from apps.kernel.ai import openstreetmap
from apps.kernel.ai.transport import ProviderError

pytestmark = pytest.mark.django_db

CITY = {"lat": "24.8600", "lon": "67.0100", "category": "place"}


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr(fetching, "_SPACING_S", 0)
    monkeypatch.setattr(fetching, "_RETRY_AFTER_S", 0)
    fetching._city_centre.cache_clear()


def fake(monkeypatch, *, place=None, elements=(), fails=False):
    asked = []

    def search(query):
        asked.append(query)
        if fails:
            raise ProviderError("timeout")
        if query.count(",") == 1:  # "<city>, Pakistan"
            return [CITY]
        return [place] if place else []

    monkeypatch.setattr(openstreetmap, "search", search)
    monkeypatch.setattr(openstreetmap, "around", lambda lat, lon, radius: list(elements))
    return asked


def new_locality(name="Testing Town"):
    return Locality.objects.create(city=City.objects.get(name="Karachi"), name=name, kind="area")


def mosque(name, lat):
    tags = {"amenity": "place_of_worship", "religion": "muslim", "name": name}
    return {"lat": lat, "lon": 67.01, "tags": tags}


def test_the_seeded_localities_have_maps_without_fetching():
    clifton = Locality.objects.get(name="Clifton")
    (found,) = selectors.area_maps([str(clifton.id), "nonsense"])
    assert found.name == "Clifton" and 24 < found.lat < 25 and found.places


def test_a_locality_with_no_map_is_fetched_and_kept_with_the_nearest_places(monkeypatch):
    elements = [mosque(f"Mosque {n}", 24.86 + n / 1000) for n in (5, 1, 2, 3)]
    elements.append({"lat": 24.86, "lon": 67.01, "tags": {"amenity": "bank", "name": "A Bank"}})
    place = {"lat": "24.8600", "lon": "67.0100", "category": "place"}
    asked = fake(monkeypatch, place=place, elements=elements)
    row = new_locality()
    assert fetching.fetch_map(row.id) == "ready"
    (found,) = selectors.area_maps([row.id])
    assert [p["name"] for p in found.places] == ["Mosque 1", "Mosque 2", "Mosque 3"]
    assert asked == ["Karachi, Pakistan", "Testing Town, Karachi, Pakistan"]
    assert fetching.fetch_map(row.id) == "unchanged"


@pytest.mark.parametrize(
    "place",
    [
        None,
        {"lat": "24.8600", "lon": "67.0100", "category": "highway"},  # a road of that name
        {"lat": "31.5000", "lon": "74.3000", "category": "place"},  # in another city
    ],
)
def test_a_match_that_is_not_believable_shows_no_map(monkeypatch, place):
    fake(monkeypatch, place=place)
    row = new_locality()
    assert fetching.fetch_map(row.id) == "not_found"
    assert selectors.area_maps([row.id]) == ()
    assert fetching.fetch_map(row.id) == "unchanged"  # not asked again for a month


def test_when_the_service_cannot_be_asked_nothing_is_stored(monkeypatch):
    fake(monkeypatch, fails=True)
    row = new_locality()
    assert fetching.fetch_map(row.id) == "unavailable"
    assert not AreaMap.objects.filter(locality_id=row.id).exists()


def test_a_centre_is_kept_when_only_the_places_cannot_be_asked(monkeypatch):
    fake(monkeypatch, place={"lat": "24.8600", "lon": "67.0100", "category": "place"})

    def down(lat, lon, radius):
        raise ProviderError("server")

    monkeypatch.setattr(openstreetmap, "around", down)
    row = new_locality()
    assert fetching.fetch_map(row.id) == "no_places"
    (found,) = selectors.area_maps([row.id])
    assert found.places == () and (row.id, row.name) in fetching.missing_localities()


def test_the_public_endpoint_answers_the_maps_asked_for(client):
    clifton = Locality.objects.get(name="Clifton")
    body = client.get(f"/api/v1/public/areas?locality={clifton.id}&locality=x").json()
    assert [item["name"] for item in body["items"]] == ["Clifton"]
    assert set(body["items"][0]) == {"locality_id", "name", "lat", "lon", "places"}
    assert client.get("/api/v1/public/areas").json() == {"items": []}
