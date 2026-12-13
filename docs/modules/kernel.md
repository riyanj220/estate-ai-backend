# Shared core (`apps/kernel`)

The bottom layer: services every other module needs, and nothing about property. It imports no
other module; where it must call upwards, the module **registers** itself at start-up.

## What is in it

| Need | File | In short |
| --- | --- | --- |
| Who is acting | `actor.py` | the `Actor` passed to every service |
| Calling AI | `ai/` | the only way out to a model (below) |
| Files | `storage/`, `media.py`, `images.py` | where uploads go (below) |
| Error codes | `errors.py` | one catalogue of codes and messages |
| Events | `events.py` | [announce and react](../architecture/layers.md#events) |
| Audit trail | `audit.py` | who did what, append-only |
| Notifications | `notifications.py` | the in-app bell |
| Email | `mail.py`, `mail_backend.py` | sent only after the change is committed |
| Rate limits | `ratelimit.py` | counters in PostgreSQL |
| Do-once | `idempotency.py` | a repeated request returns the first result |
| Feature switches | `flags.py` | declared in code, turned on or off in the database |
| Background work | `runtime.py` | a small thread pool |
| Cleanup and deletion | `retention.py`, `erasure.py` | modules register what to delete |
| Privacy | `privacy/` | contact-detail patterns and reasoned private reads |
| Web plumbing | `request_logging.py`, `security_headers.py`, `upload_limit.py` | middleware |

## The AI gateway

Every model call goes through `ai/gateway.py`, so limits and privacy cannot be forgotten.

```mermaid
flowchart LR
    F[a feature] --> R[redact text] --> G{gateway}
    G -->|switched off, over limit,<br>out of budget, too slow| FB[fallback answer]
    G --> A[adapter] --> P[Groq · Gemini · local model · stub]
    G --> L[(AI log and budget)]
```

- The gateway accepts only `RedactedText`, which only `ai/redaction.py` can create. It removes the
  user's own phone, email and address, then anything that looks like one.
- A call that cannot be served is **not an error**. The result says so and carries a message, and
  the feature falls back to the manual way.
- `ai/adapters.py` picks the provider per job (chat, speech, embeddings) from settings. The `stub`
  adapter is the default: recorded answers, no network.
- `ai/budget.py` counts requests per provider per day and keeps part of the allowance for sellers
  creating listings.
- `ai/egress.py` lists the only hosts that may be called. `ai/openstreetmap.py` is here for that
  reason, although maps are not AI.
- `ai/oversight.py` holds the switches an administrator can turn off without a restart.

## Files and pictures

```mermaid
flowchart LR
    U[upload] --> I[images.py<br>check and re-encode] --> M[media.py<br>cap and record] --> S[storage<br>folder or S3]
```

An upload is checked in this order, and refused with the code shown:

| Check | Code |
| --- | --- |
| at most 5 MB (5,242,880 bytes), before anything is decoded | `too_large` |
| really a JPEG, PNG or WebP (judged from the bytes; animations refused) | `unsupported_type` |
| at most 10,000 px a side and 40 megapixels | `too_large_dimensions` |
| at least 200 px a side | `too_small` |
| not corrupt | `invalid_image` |

- The picture is then turned upright, shrunk to at most 2,048 px and **encoded again**, so hidden
  metadata such as GPS position is gone. A server too busy to do it within 20 seconds answers `busy`.
- Each account has a storage allowance.
- `storage/keys.py` is the one place that decides folder names:
  `users/<account>/listings/<listing>/<random>` and `users/<account>/profile/<random>`.
- Storage never produces a public link. A file is served by an API route that checks access first.

## Records that protect the system

- **Audit**: each module declares its actions and exactly which details each may record; free text
  is refused. Rows are kept 24 months and only the purge role can delete them.
- **Notifications**: each kind declares its payload. The website writes the sentence. Read ones are
  removed after 90 days, all after 180.
- **Rate limits**: the `RateLimitPolicy` table is the only source of limits. Edit a row to change
  one. Addresses are stored only as keyed hashes.

## How it works inside

| Page | Answers |
| --- | --- |
| [One AI call](kernel/ai-gateway-inside.md) | redaction, limits, budget, providers |
| [Events and safety records](kernel/services-inside.md) | events, background work, idempotency, audit, files, mail |

## Data

`RateLimitPolicy`, `RateLimitCounter`, `IdempotencyRecord`, `FeatureFlag`, `AiRequestLog`,
`AiBudgetLedger`, `AuditRecord`, `Notification`, `MediaAsset`, `StorageUsage` (`models.py`).

## Rules to keep

- No outbound network call outside `ai/`.
- No model text, prompt or account id in the AI log or in log lines.
- New kinds of stored file get their folder in `storage/keys.py`.

## Tests

```bash
uv run pytest tests/kernel tests/ai tests/audit tests/ratelimit tests/idempotency tests/events tests/flags tests/runtime
```
