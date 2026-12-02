"""The text a public Listing is embedded from: public fields only (AD-5), never an address."""

import hashlib

from apps.listings.selectors import PublicEntry

MAX_CHARS = 1000


def listing_text(entry: PublicEntry) -> str:
    view = entry.listing
    where = ", ".join(p.name for p in (entry.locality, entry.city) if p is not None)
    parts = [
        view.title,
        f"{view.subtype.replace('_', ' ')} for {view.purpose}" + (f" in {where}" if where else ""),
        view.description,
    ]
    return " . ".join(part.strip() for part in parts if part and part.strip())[:MAX_CHARS]


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
