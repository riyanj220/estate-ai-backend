"""The outside hosts this package may reach (AD-8): the AI providers, and OpenStreetMap for the
maps of areas. A client passes every base URL through `check_url` and must not follow redirects."""

from urllib.parse import urlsplit

ALLOWED_HOSTS = frozenset(
    {
        "api.groq.com",
        "generativelanguage.googleapis.com",
        "nominatim.openstreetmap.org",
        "overpass-api.de",
    }
)


class EgressRefused(Exception):
    pass


def check_url(url: str) -> str:
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.hostname not in ALLOWED_HOSTS
        or parts.netloc not in (parts.hostname, f"{parts.hostname}:443")
    ):
        raise EgressRefused("this URL is not an allowed outside host")
    return url
