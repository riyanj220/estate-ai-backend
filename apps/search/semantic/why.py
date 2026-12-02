"""Why a Listing matched the soft wishes: the sentence of its own public description that is
closest in meaning. Computed on demand for one Listing (a few short embeddings), never stored."""

import re

from apps.kernel.actor import Actor
from apps.kernel.ai.known_values import known_values_for
from apps.kernel.ai.redaction import KnownValues
from apps.listings.selectors import PublicEntry
from apps.search.semantic import ranking

MAX_SENTENCES = 8
MIN_CHARS, MAX_CHARS = 12, 300
MIN_SCORE = 0.25  # below this nothing in the text is close enough to be called a reason
_SPLIT = re.compile(r"(?<=[.!?۔])\s+|\n+")


def sentences(description: str | None) -> list[str]:
    parts = (" ".join(p.split()) for p in _SPLIT.split(description or ""))
    return [p for p in parts if MIN_CHARS <= len(p) <= MAX_CHARS][:MAX_SENTENCES]


def best_sentence(actor: Actor, entry: PublicEntry, meaning: str) -> str:
    """ "" when the description has nothing close to `meaning` or the model cannot be used."""
    candidates = sentences(entry.listing.description)
    meaning = " ".join(meaning.split())[: ranking.MAX_MEANING]
    if not candidates or not meaning:
        return ""
    wanted = ranking._vectors(actor, [meaning], known_values_for(actor))
    held = ranking._vectors(actor, candidates, KnownValues())
    if wanted is None or held is None:
        return ""
    score, sentence = max(
        ((ranking.cosine(wanted[0], v), s) for v, s in zip(held, candidates, strict=True)),
        key=lambda pair: pair[0],
    )
    return sentence if score >= MIN_SCORE else ""
