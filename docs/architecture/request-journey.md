# A request's journey

What happens between a click and a saved change, using **publishing a listing** as the example.

```mermaid
sequenceDiagram
    participant W as Website
    participant M as Middleware
    participant V as View (presentation)
    participant S as listings.publication
    participant DB as PostgreSQL
    W->>M: POST /api/v1/listings/{id}/publish
    M->>M: request id, security headers, body limit, CSRF
    M->>V: route
    V->>V: session cookie becomes an Actor
    V->>S: publish(actor, id, revision, idempotency key)
    S->>DB: one transaction
    S-->>V: the published listing
    V-->>W: JSON
    S--)S: after commit: ListingPublished
```

## The steps

1. **Middleware** (`config/settings/base.py`, `apps/kernel/`) gives the request an id, adds security
   headers and refuses oversized bodies.
2. **The view** (`apps/presentation/api/listings.py`) turns the session cookie into an
   [`Actor`](../modules/identity.md): visitor, user, administrator or system. Every view declares who
   may call it; one that declares nothing is closed.
3. **The service** does the work in one transaction:
   - claim the idempotency key, so a double click publishes once
   - lock the account row, then the listing row
   - check the revision the browser saw is still current
   - check the account may publish and the listing is complete
   - use one publication from the monthly allowance
   - change the status, write the history and audit records
4. **After commit** the event runs: a price estimate is computed in the background and similar
   listings are flagged for administrators.

## When something is refused

Services raise a `DomainError` with a code from `apps/kernel/errors.py`. One handler
(`apps/presentation/api/exceptions.py`) turns every failure into the same shape:

```json
{"error": {"code": "conflict", "message": "...", "request_id": "...", "fields": {}}}
```

Messages come from the catalogue, never from exception text, so a submitted value is never echoed.
The website decides what to show from `code`; `request_id` finds the matching log line.

## Two ideas that appear everywhere

**Revision.** Every listing has a number that goes up on each change. A write states the number it
was based on; if it is old, the write is refused with the current listing, so two tabs cannot
silently overwrite each other.

**Idempotency key.** The browser sends a random key with actions that must happen once. A repeat
returns the first result.
