"""OpenStreetMap's public services, for the maps of areas. Not an AI provider: it lives here
because this package is the one place that opens outbound connections (AD-8). Only the names of
localities and cities (public reference data) and coordinates made from them are ever sent.

Both services are free and shared: callers keep to one request a second.
"""

from urllib.parse import urlencode

from apps.kernel.ai.transport import request_json

SEARCH_URL = "https://nominatim.openstreetmap.org/search"
AROUND_URL = "https://overpass-api.de/api/interpreter"
# both services ask for an agent that names the application; it names no person
HEADERS = {"User-Agent": "estate-area-maps/1.0", "Accept-Language": "en"}
TIMEOUT = 30.0


def search(query: str) -> list:
    """Places matching `query` in Pakistan, best first (Nominatim)."""
    params = {"q": query, "format": "jsonv2", "limit": 5, "countrycodes": "pk"}
    url = f"{SEARCH_URL}?{urlencode(params)}"
    return request_json(url, HEADERS, timeout=TIMEOUT, expect=list)


def around(lat: float, lon: float, radius_m: int) -> list:
    """Named mosques, schools, hospitals, parks and gyms within `radius_m` (Overpass)."""
    near = f"(around:{int(radius_m)},{float(lat):.6f},{float(lon):.6f})"
    query = (
        "[out:json][timeout:25];("
        f'nwr{near}["amenity"~"^(place_of_worship|school|hospital)$"]["name"];'
        f'nwr{near}["leisure"~"^(park|fitness_centre)$"]["name"];'
        ");out center 300;"
    )
    url = f"{AROUND_URL}?{urlencode({'data': query})}"
    found = request_json(url, HEADERS, timeout=TIMEOUT).get("elements")
    return found if isinstance(found, list) else []
