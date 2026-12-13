# Ranking by meaning, and voice

## The vectors

**Where:** table `search_listingembedding`, one row per listing.

| Column | Holds |
| --- | --- |
| `listing_id` | which listing |
| `embedding` | the vector, a float array (384 numbers with the local model) |
| `embedding_model` | which model made it; different models are never compared |
| `source_hash` | hash of the text it was made from, to notice edits |
| `updated_at` | |

**From what text** (`semantic/text.py`, up to 1,000 characters):
`title . subtype for purpose in area, city . description`. Public fields only.

**When:** not at publish time. A search makes up to 60 missing or outdated vectors among its
candidates and saves them; `manage.py index_listings` makes them all in advance (the Docker first
start does). The cleanup job removes vectors of listings that are no longer public.

**The local model** is `paraphrase-multilingual-MiniLM-L12-v2`, run inside the backend with
`fastembed`. It is an embedding model, not a chat model: it turns text into numbers. It is downloaded
once (`download_embedding_model`) into `.models/`.

## A ranked search

```mermaid
flowchart LR
    Q["meaning: 'quiet'"] --> V[vector]
    F[strict filters, SQL] --> P[newest 300] --> C[cosine similarity<br>in Python]
    V --> C --> B[best 30]
```

Preferences are not filtered here; only the strict criteria are. Listings with no vector yet fill any
remaining places. The ranked cards come back in the search answer as `matches`.

## "Why it matches"

Asked per listing: its description is split into sentences (up to 8), each is compared with the wish,
and the closest is shown if the similarity is at least 0.25. Nothing is stored.

## Voice

```mermaid
flowchart LR
    R[recording] --> T[check type from bytes,<br>max 2 MiB] --> W[speech model] --> E[user reads and edits] --> S[normal search]
```

WebM, Ogg, MP4 and WAV are accepted. The recording stays in memory and is never written to disk or
database. Sound tags such as `<noise>` are removed from the transcript. 10 recordings a minute for
visitors, 30 an hour signed in, counted separately from searches.
