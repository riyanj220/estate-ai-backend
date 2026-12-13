# Events, background work and safety records

## Events

A service announces what happened; other modules react without being imported by it.

```mermaid
sequenceDiagram
    participant S as service
    participant DB as database
    participant H as subscriber
    S->>DB: changes (in a transaction)
    S->>S: emit(ListingPublished)
    S->>DB: commit
    DB-->>H: handler runs now, only if committed
```

`events.py`: an event is a frozen dataclass holding ids and plain values. It runs with
`transaction.on_commit`, in the same process: there is **no message queue**. A failing handler is
logged and does not affect the request, so events are only for things that can be rebuilt (an
estimate, a notification, a map). Anything that must not be lost is written in the original
transaction.

## Background work

`runtime.py`: one thread pool. Slow work (AI calls, re-encoding images, the price model) may use only
part of it, leaving reserved threads for chat and sign-in. If the slow slots are full the caller gets
"busy" at once instead of queueing. A second single worker, with a queue of 100, does work nobody
waits for.

## Records that protect the system

| Table | What it does |
| --- | --- |
| `RateLimitPolicy` / `RateLimitCounter` | limits per scope in fixed time windows; keys are stored hashed |
| `IdempotencyRecord` | remembers a request key and a hash of the request, so a repeat returns the first result and a different request with the same key is refused |
| `AuditRecord` | who did what to what; only ids, booleans, numbers and fixed words, never free text; kept 24 months |
| `FeatureFlag` | switches an administrator can flip |
| `Notification` | in-app notices per account, with a fixed list of kinds |
| `MediaAsset`, `StorageUsage` | stored files and each account's space used |
| `AiRequestLog`, `AiBudgetLedger` | AI calls (no text) and requests used per day |

## Files and mail

Files go through one storage interface with two implementations: a folder on disk (default) and S3
compatible storage (hosted). Names are decided only in `storage/keys.py`.

Mail is queued as an event inside the transaction and sent after commit on a background thread. It is
not retried: the person can ask for a new link.

## Clean-up

Each module registers a purge job with `retention.py`; `manage.py run_retention` runs them all.
Append-only history is deleted through a separate database role that may only read and delete those
tables.
