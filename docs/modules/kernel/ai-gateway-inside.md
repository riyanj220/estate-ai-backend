# One AI call, step by step

Every model call in the system goes through
[`gateway.py`](../../../apps/kernel/ai/gateway.py). No module talks to a provider itself.

```mermaid
flowchart TD
    F[feature builds a request from redacted text] --> A{flags on?} --> B{rate limit?} --> C{daily budget?}
    C --> D[background slot with timeout] --> E[adapter: Groq, Gemini, local or stub] --> G[log outcome, no text]
```

## Redaction is enforced by type

Providers accept only `RedactedText`, and only `redact()` can create one. It removes your own stored
phone, email and address first, then anything shaped like one. Code that forgets to redact does not
run.

## Features

| Feature | Timeout | Limit |
| --- | --- | --- |
| `assistant_turn`, `listing_description` | 20 s, 2,000 characters | 30 messages an hour, signed in |
| `search_query` | 12 s, 1,100 characters | 30 an hour signed in, 10 a minute visitor |
| `voice_search` | 12 s, 2 MiB of audio | separate voice limits |
| embeddings | 12 s | |

## Budget

`AiBudgetLedger` counts requests per provider per UTC day (default 450). At least half is reserved for
signed-in listing creation, so public search cannot use it all. If the count cannot be checked the
call is refused.

## Providers (`adapters.py`)

| Port | Used for | Choices |
| --- | --- | --- |
| llm | search | stub, Groq, Gemini |
| assistant | chat and description (may override) | stub, Groq, Gemini |
| speech | voice | stub, Groq, Gemini |
| embeddings | knowledge and ranking | stub, local, Gemini |

The **stub** is the default: fixed, offline answers, so development and tests need no key.

**Groq specifics:** temperature 0; reference passages are marked as data; strict JSON schema, falling
back to plain JSON mode; on a per-minute limit a second model is tried, then one short wait; speech
uses Whisper. Groq has no embedding model, which is why embeddings are local.

Only listed hosts may be called (Groq, Gemini, and the two OpenStreetMap services).

Failures come back as an outcome (`timeout`, `busy`, `budget_exhausted`, `blocked`, `error`), never an
exception, so every feature can offer the manual path instead.
