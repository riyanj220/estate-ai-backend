# Publishing, step by step

`publish` in [`publication.py`](../../../apps/listings/publication.py).

```mermaid
flowchart TD
    A[publish with base_revision and Idempotency-Key] --> B{key seen before?}
    B -->|yes| R[return the earlier result, charge nothing]
    B -->|no| C[lock account and listing] --> D{revision, draft,<br>account allowed?} --> E{complete?} --> F{allowance left?} --> G[event + status + history + audit] --> H[after commit: ListingPublished]
```

## Completeness (`completeness.py`)

All problems are returned at once, per field:

- every field the registry marks required for this type has a value
- every stored value passes today's validation
- at least one photo
- `confirm_required`: an AI-written value that is sensitive (type, price, area, size, private or
  counted fields) has not been confirmed

## The monthly allowance

The `PublicationEvent` table is the ledger: kind (initial, free or counted republish), whether it
counted, an `identity_fingerprint` and the idempotency key. Used = counted events this calendar month
(Karachi time). The limit comes from `ListingQuotaPolicy` (default 2 individual, 10 agency), which an
administrator can change. Deleting a listing does not give the allowance back.

The **fingerprint** is a hash of purpose, category, subtype, area, unit, city and locality: "is this
still the same property?". Republishing an archived listing is free if it was last counted this month
with the same fingerprint; otherwise it costs one.

## Correction window

For 24 hours after a counted publication, the locality and area may be corrected **once**, with no
extra charge. Other identity fields stay locked while published.

## After publishing

The `ListingPublished` event makes the [price model](../valuation.md) compute an estimate in the
background. Subscribers run only after the transaction commits.

## Status moves

| From | Owner may move to |
| --- | --- |
| published | archived, sold (sales), rented (rentals) |
| sold, rented | archived |
| archived | published (republish) |

Removing, restoring and restricting belong to [administrators](../governance.md). A restricted
listing is frozen and hidden.
