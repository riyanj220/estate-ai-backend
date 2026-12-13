"""Getting a locality's map from OpenStreetMap, by itself, when a locality is added or a Listing
is published in one that has none. It is derived, repairable data (AD-23): a failure stores
nothing and is tried again at the next chance, or by `manage.py refresh_area_maps`.

A map is only kept when the match is believable: a place or an area (never a shop or a road that
happens to share the name) within reach of its city. Anything else is stored as `not_found`, which
shows no map, and is looked for again after a month.
"""

import logging
import math
import threading
import time
from datetime import timedelta
from functools import lru_cache

from django.conf import settings
from django.db import connections
from django.utils import timezone

from apps.catalog.models import AreaMap, Locality
from apps.kernel.ai import openstreetmap
from apps.kernel.ai.transport import ProviderError

logger = logging.getLogger("estate.maps")

RADIUS_M = 1500
PER_KIND = 3
CITY_REACH_KM = 60
RETRY_NOT_FOUND = timedelta(days=30)
RETRY_NO_PLACES = timedelta(days=1)  # a centre stored while the places service was down
_SPACING_S = 1.1  # the services ask for at most one request a second
_RETRY_AFTER_S = 5.0  # the free places service is often busy for a moment
_AREA_CATEGORIES = frozenset({"place", "boundary", "landuse"})
_LEISURE = {"park": "park", "fitness_centre": "gym"}
_one_at_a_time = threading.Lock()


def _spaced(call, *args):
    try:
        result = call(*args)
    except ProviderError as error:
        if error.category not in ("server", "timeout", "quota"):
            raise
        time.sleep(_RETRY_AFTER_S)
        result = call(*args)
    time.sleep(_SPACING_S)
    return result


def _km(a_lat: float, a_lon: float, b_lat: float, b_lon: float) -> float:
    lat = math.radians((a_lat + b_lat) / 2)
    return 111.2 * math.hypot(a_lat - b_lat, (a_lon - b_lon) * math.cos(lat))


def _point(row) -> tuple[float, float] | None:
    try:
        return float(row["lat"]), float(row["lon"])
    except (KeyError, TypeError, ValueError):
        return None


@lru_cache(maxsize=32)
def _city_centre(city: str) -> tuple[float, float]:
    for row in _spaced(openstreetmap.search, f"{city}, Pakistan"):
        if point := _point(row):
            return point
    raise ProviderError("not_found")  # not cached: asked again next time


def _centre(name: str, city: str) -> tuple[float, float] | None:
    middle = _city_centre(city)
    for row in _spaced(openstreetmap.search, f"{name}, {city}, Pakistan"):
        point = _point(row)
        if (
            point
            and row.get("category") in _AREA_CATEGORIES
            and _km(*middle, *point) <= CITY_REACH_KM
        ):
            return point
    return None


def _kind(tags: dict) -> str | None:
    amenity = tags.get("amenity")
    if amenity == "place_of_worship":
        return "mosque" if tags.get("religion") == "muslim" else None
    if amenity in ("school", "hospital"):
        return amenity
    return _LEISURE.get(tags.get("leisure"))


def nearest_places(elements: list, lat: float, lon: float) -> list[dict]:
    """The `PER_KIND` closest named places of each kind, nearest first."""
    found = []
    for element in elements:
        if not isinstance(element, dict):
            continue
        tags = element.get("tags") or {}
        kind = _kind(tags)
        name = str(tags.get("name:en") or tags.get("name") or "").strip()[:80]
        point = _point(element if "lat" in element else element.get("center") or {})
        if kind and name and point:
            metres = round(_km(lat, lon, *point) * 1000)
            found.append(
                {"kind": kind, "name": name, "metres": metres, "lat": point[0], "lon": point[1]}
            )
    found.sort(key=lambda place: (place["metres"], place["name"]))
    kept, counts, seen = [], {}, set()
    for place in found:
        key = (place["kind"], place["name"].casefold())
        if key not in seen and counts.get(place["kind"], 0) < PER_KIND:
            seen.add(key)
            counts[place["kind"]] = counts.get(place["kind"], 0) + 1
            kept.append(place)
    return kept


def _wanted(locality_id, force: bool):
    """The locality to look up; None when it has what it needs."""
    row = (
        Locality.objects.filter(id=locality_id, is_active=True)
        .select_related("city")
        .only("id", "name", "city__name")
        .first()
    )
    if row is None:
        return None
    held = AreaMap.objects.filter(locality_id=row.id).first()
    if force or held is None:
        return row
    if held.status == "ready" and held.places:
        return None
    wait = RETRY_NOT_FOUND if held.status == "not_found" else RETRY_NO_PLACES
    return row if timezone.now() - held.fetched_at > wait else None


def fetch_map(locality_id, force: bool = False) -> str:
    """Looks up and stores one locality's map: "ready", "no_places" (the centre is stored, what is
    around it could not be asked and is tried again), "not_found", "unavailable" (nothing could be
    asked; nothing is stored) or "unchanged"."""
    with _one_at_a_time:
        row = _wanted(locality_id, force)
        if row is None:
            return "unchanged"
        try:
            centre = _centre(row.name, row.city.name)
        except ProviderError as error:
            logger.warning("area map unavailable", extra={"category": error.category})
            return "unavailable"
        places, result = [], "ready" if centre else "not_found"
        if centre:
            try:
                places = nearest_places(_spaced(openstreetmap.around, *centre, RADIUS_M), *centre)
            except ProviderError as error:  # the circle is still worth showing
                logger.warning("area places unavailable", extra={"category": error.category})
                if AreaMap.objects.filter(locality_id=row.id, status="ready").exists():
                    return "unavailable"  # keep the fuller map already held
                result = "no_places"
        AreaMap.objects.update_or_create(
            locality_id=row.id,
            defaults={
                "status": "ready" if centre else "not_found",
                "lat": centre[0] if centre else None,
                "lon": centre[1] if centre else None,
                "places": places,
            },
        )
        return result


def _fetch_and_close(locality_id) -> None:
    try:
        fetch_map(locality_id)
    except Exception as exc:  # only the class: the text may hold anything
        logger.error("area map failed", extra={"exception_class": type(exc).__name__})
    finally:
        connections.close_all()  # this thread's own connections


def request_map(locality_id) -> None:
    """Fetches the map beside the request that asked, so nobody waits for OpenStreetMap."""
    if settings.AREA_MAPS_FETCH and locality_id is not None:
        threading.Thread(target=_fetch_and_close, args=(locality_id,), daemon=True).start()


def forget_map(locality_id) -> None:
    """Drops the stored map, for a locality whose name has changed."""
    AreaMap.objects.filter(locality_id=locality_id).delete()


def missing_localities(force_name: str = "") -> list[tuple[object, str]]:
    """(id, name) of the active localities the command should look up."""
    rows = Locality.objects.filter(is_active=True, city__is_active=True).order_by("name")
    if force_name:
        rows = rows.filter(name__iexact=force_name)
    else:
        rows = rows.exclude(area_map__status="ready", area_map__places__gt=[])
    return list(rows.values_list("id", "name"))
