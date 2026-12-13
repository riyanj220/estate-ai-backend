# Search (`apps/search`)

Finding listings from a sentence or a voice note: *"3 bed flat in Gulshan under 2 crore, quiet,
near a school"*.

Ordinary filtering does **not** live here. It is `catalog/filters.py` and
`listings.selectors.search_public`. This module only turns words into those filters, and can then
rank the results by meaning.

## How a sentence becomes results

```mermaid
sequenceDiagram
    participant W as Website
    participant S as search
    participant M as Language model
    participant L as listings
    W->>S: POST /public/search (the sentence)
    S->>M: redacted sentence + known places
    M-->>S: what was asked, as structured data
    S-->>W: filters + soft wishes + what could not be done
    W->>L: GET /public/listings?filters
    L-->>W: results (and the filters can be edited, no AI)
```

The model only says **what was asked**. Code decides everything that matters
(`interpretation.py`): unit conversion, which places a name means, which criteria are strict, and
whether each parameter is a valid public filter. Model text cannot become anything else.

Because the answer is just filters, the buyer sees what was understood and can change it.

## Soft wishes: ranking by meaning

"Quiet" or "family friendly" is not a filter. For those:

```mermaid
flowchart LR
    F[strict filters in SQL] --> P[newest 300 matches] --> R[compare vectors] --> T[best 30]
```

- Each listing has a vector made from its **public text only** (`semantic/text.py`), stored in
  `ListingEmbedding` and remade when the text changes.
- Vectors come from a small multilingual model that runs inside the backend (or a provider, by
  setting). Missing ones are made as searches need them, a few at a time; `manage.py index_listings`
  makes them all.
- "Why it matches" shows the sentence of the description closest to the wish.

Ranking only reorders what already passed the filters; it can never add a listing.

## Voice search

The recording (type checked from its bytes, size capped) goes to a speech model and comes back as
text for the user to check. Then it is an ordinary search. Audio cannot be redacted, and the website
says it is sent to an outside service.

## How it works inside

| Page | Answers |
| --- | --- |
| [From a sentence to filters](search/reading-a-request.md) | what the model returns and what code does with it |
| [Meaning and voice](search/meaning-and-voice.md) | where vectors are stored, when they are made, how ranking works |

## Limits and failures

10 searches a minute for visitors, 30 an hour signed in. If the model is unavailable the page says
so and the ordinary filters keep working. Neither the sentence nor the recording is stored or logged.

## Files

| File | Role |
| --- | --- |
| `services.py` | interpret, rank, explain, transcribe |
| `interpretation.py` | the prompt, answer schema and the code that judges it |
| `semantic/` | vectors: text, store, ranking, "why" |
| `audio.py` | accepted recordings |
| `labelled_queries.yaml`, `labelled.py`, `wer.py` | measuring quality |

## Tests and measurement

```bash
uv run pytest tests/search
```

Tests use the stub model. To measure a real one (this spends your provider allowance):
`manage.py evaluate_search` and `manage.py evaluate_speech`.
