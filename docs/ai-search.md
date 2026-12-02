# AI search: the plan (agreed 2026-12-02)

Goal: make search understand people (any language, follow-ups, meaning), not just filters. The model never
searches or ranks: it proposes, code validates, SQL and vectors decide.

## Providers, one per job

| Job | Provider | Setting |
| --- | --- | --- |
| Understanding the sentence (structured JSON) | Groq (`openai/gpt-oss-20b`), Gemini as a fallback | `AI_LLM_PROVIDER` |
| Voice to text | Groq Whisper (`whisper-large-v3-turbo`) | `AI_SPEECH_PROVIDER` |
| Embeddings (listing vectors, assistant knowledge) | A free Hugging Face model run locally, no key | `AI_EMBEDDING_PROVIDER` |

Each falls back to `AI_PROVIDER` when unset. `stub` stays the default for tests. Vectors of different models are
never compared (`gateway.embedding_model_key`), so changing the embedding model means rebuilding the vectors.

## Flow of one search

```
text or voice, any language (voice: recording -> words in the spoken language)
  -> ONE LLM call: filters + "soft meaning" (English) + "we understood..." (user's language)
     + clarifying question if too vague; a follow-up also sends the current filters
  -> code validates the filters (apps/search/interpretation.py, unchanged rules)
  -> SQL applies the hard filters -> candidates
  -> with a soft meaning: embed it, compare with the candidates' vectors, rank by meaning
     together with the preferences already satisfied; the best 30 are shown
  -> results, with the understood filters as removable chips
```

## Listing vectors

Built from public fields only (never the private address), with contact details redacted. Written when a listing is
published or edited, removed when it is unpublished, deleted or its account is closed. A command fills the vectors
for existing listings. Vectors are stored in the database and compared in the server (a few thousand listings need
no vector index); pgvector is the upgrade path.

## Stages

1. Providers per job and the Groq adapter, with a side-by-side trial on the labelled queries.
2. Languages (English, Urdu, Roman Urdu), the "we understood" line, follow-ups.
3. Local embeddings, listing vectors, semantic ranking. The model download is approved separately.
4. "Why this matches" on demand, clarifying questions, the accuracy report.

## Rules that stay

Redaction before any provider; nothing a person typed or said is stored or logged; every failure falls back to
the ordinary filters; the daily budget and rate limits apply to every provider call.

## What the real Groq trial showed (2026-12-02)

- `openai/gpt-oss-20b` free tier: 1,000 requests a day and 8,000 tokens a minute. One search costs
  roughly 2,000 tokens, so about four searches a minute for the whole app: enough for a demo, so
  the daily budget and the rate limits stay on. Reasoning is set to `low` to spend fewer tokens.
- Strict structured output works with our schema; 4 of 4 extraction samples conformed, 0.8 to 1.9 s.
- Urdu script and Roman Urdu are understood once the prompt lists the catalogue's places: the model
  then gives "ڈی ایچ اے فیز 6" as DHA Phase 6. Without the list it guessed a city.
- Open miss: "teen bedroom" is read as a minimum instead of a preference.
- Trials need `--pause 20` (`evaluate_search --pause 20`) so the minute's tokens refill.
