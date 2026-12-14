"""Rank the Listings that satisfy the hard filters by how close their meaning is to what the
buyer described (the "soft" wishes: quiet, family friendly, sunny, close to schools).

The hard filters stay SQL, so nothing outside them can appear. The pool is the newest
`POOL` matches; each has a stored vector made from public text (made now when missing or stale,
a few at a time) and the best `RESULTS` by cosine similarity are returned. The comparison is
done in process, as for the assistant's knowledge base; pgvector is the upgrade path.
Whatever goes wrong with the embedding model, the answer is "not ranked" and the caller keeps
the ordinary results.
"""

import math
from dataclasses import dataclass

from apps.kernel.actor import Actor
from apps.kernel.ai import gateway
from apps.kernel.ai.known_values import known_values_for
from apps.kernel.ai.redaction import KnownValues, redact
from apps.listings import selectors as listings
from apps.search.semantic import store, text

POOL = 300
RESULTS = 30
EMBED_AT_MOST = 60  # missing vectors made during one search; the backfill command makes the rest
MAX_MEANING = 300


@dataclass(frozen=True)
class Ranked:
    entries: tuple = ()
    ranked: bool = False  # False: the embedding model was not usable


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=False))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


def _vectors(actor: Actor, texts: list[str], known, timeout=None) -> list[list[float]] | None:
    result = gateway.embed(actor, [redact(t, known) for t in texts], timeout=timeout)
    if not result.ok or len(result.value) != len(texts):
        return None
    return result.value


def ensure_vectors(
    actor: Actor, entries, budget: int = EMBED_AT_MOST, timeout: float | None = None
) -> dict:
    """{listing id: vector} for `entries`; up to `budget` missing or stale ones are made first.
    Ones that could not be made are left out. `timeout` is for the backfill command."""
    model = gateway.embedding_model_key()
    texts = {e.listing.id: text.listing_text(e) for e in entries}
    held = store.current(texts, model)
    found = {
        i: held[i][1] for i, t in texts.items() if i in held and held[i][0] == text.text_hash(t)
    }
    todo = [i for i in texts if i not in found][:budget]
    if todo:
        made = _vectors(actor, [texts[i] for i in todo], KnownValues(), timeout)
        for listing_id, vector in zip(todo, made or [], strict=False):
            store.save(listing_id, text.text_hash(texts[listing_id]), model, vector)
            found[listing_id] = vector
    return found


def rank(actor: Actor, spec, meaning: str, limit: int = RESULTS) -> Ranked:
    meaning = " ".join(meaning.split())[:MAX_MEANING]
    if not meaning:
        return Ranked()
    entries = listings.public_candidates(spec, POOL)
    if not entries:
        return Ranked((), True)
    wanted = _vectors(actor, [meaning], known_values_for(actor))
    if wanted is None:
        return Ranked()
    vectors = ensure_vectors(actor, entries)
    scored = [
        (cosine(wanted[0], vectors[e.listing.id]), e) for e in entries if e.listing.id in vectors
    ]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    best = [entry for _, entry in scored[:limit]]
    rest = [e for e in entries if e.listing.id not in vectors][: max(0, limit - len(best))]
    return Ranked(tuple(best + rest), True)
