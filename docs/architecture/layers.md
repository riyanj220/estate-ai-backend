# Layers and rules

The modules form layers. **A module may use the layers below it, never one above.**

```mermaid
flowchart TB
    P[presentation<br>HTTP and WebSocket]
    G[governance<br>moderation, support, closure]
    V[valuation]
    S[search]
    A[assistant]
    MS[messaging]
    L[listings]
    I[identity]
    C[catalog]
    K[kernel]
    P --> G --> V & S & A & MS
    V & S & A & MS --> L --> I --> C --> K
```

`valuation`, `search`, `assistant` and `messaging` sit side by side and never import each other.

## The rules

1. **Only a module touches its own tables.** Others go through its `services` (writes) and
   `selectors` (reads).
2. **Selectors return plain values**, not database objects, so a caller cannot save by accident.
3. **Services take the actor first**: `publish(actor, listing_id, ...)`. They check permission
   themselves and never look at the HTTP request.
4. **Upward communication uses events.** `listings` cannot call `valuation`; it announces
   `listing.published` and `valuation` reacts.
5. **A few things have exactly one home**: who may see a listing (`listings/policy.py`), setting a
   listing to Published (`listings/publication.py`), phone and address patterns
   (`kernel/privacy/patterns.py`), outbound calls (`kernel/ai/`).

## Who enforces them

The rules are checked automatically, so they hold without anyone remembering them.

| Check | Where |
| --- | --- |
| Layer and model-import rules | `pyproject.toml` (`[tool.importlinter]`), run with `uv run lint-imports` |
| Single-writer, egress and privacy rules | `tests/architecture/` and `tests/privacy/` |
| Every API route declares who may call it | `tests/authz/` |

## Events

An event is a small immutable record of something that happened, holding ids only.

```mermaid
sequenceDiagram
    participant S as listings service
    participant DB as PostgreSQL
    participant Bus as kernel/events.py
    participant H as subscribers
    S->>DB: change rows
    S->>Bus: emit(ListingPublished)
    S->>DB: commit
    Bus->>H: run each handler, after commit
```

A rolled-back change announces nothing, and a failing handler does not undo the change. So events
are only for things that can be repeated or repaired (an estimate, a cached vector, an email that
can be asked for again). Anything that must not be lost is written inside the same transaction.

| Event | Who reacts |
| --- | --- |
| Listing published | valuation (estimate), governance (duplicate flags), listings (area map) |
| Listing deleted | assistant, search, valuation, governance clean up |
| Price-relevant details changed | valuation |
| Message sent, deleted, typing | live updates |
| Account registered, password reset asked | identity sends the email |
| Session ended | live updates close the socket |

Subscriptions are made in each module's `apps.py` or `subscribers.py`.
