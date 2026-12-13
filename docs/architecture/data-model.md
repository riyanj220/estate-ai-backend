# Data model

A map of the main tables. Each module owns its tables; a reference to another module's row is a
plain id, not a foreign key.

```mermaid
erDiagram
    ACCOUNT ||--o| INDIVIDUAL_PROFILE : has
    ACCOUNT ||--o| AGENCY_PROFILE : has
    ACCOUNT ||--o{ SESSION : "signs in"
    ACCOUNT ||--o{ LISTING : owns
    LISTING ||--o| TERMS : "price"
    LISTING ||--o| AREA : size
    LISTING ||--o| LOCATION : "public place"
    LISTING ||--o| PRIVATE_ADDRESS : "exact address"
    LISTING ||--o{ IMAGE : photos
    LISTING ||--o{ REVISION : history
    LISTING ||--o{ PRICE_ESTIMATE : "estimated by"
    LISTING ||--o{ CONVERSATION : about
    CONVERSATION ||--o{ MESSAGE : holds
    LISTING ||--o| ASSISTANT_SESSION : "drafted with"
    ASSISTANT_SESSION ||--o{ TURN : holds
    CITY ||--o{ LOCALITY : contains
    LOCALITY ||--o| AREA_MAP : "mapped by"
```

For every table and file, see [where data lives](where-data-lives.md).

## A listing is several tables

`PropertyListing` holds status, title, description and revision. Details live in side tables created
when first needed: `ListingResidential`, `ListingPlot`, `ListingCommercial` (which one depends on the
type), `ListingAmenity`, `ListingTerms`, `ListingArea`, `ListingLocation`.

`ListingPrivateAddress` is deliberately separate: street, house number and coordinates are read only
by the owner, or by an administrator who states a reason.

## By module

| Module | Tables |
| --- | --- |
| kernel | rate limits, idempotency, feature flags, AI log and budget, audit, notifications, media files |
| catalog | cities, localities, amenities, knowledge passages, area maps |
| identity | accounts, profiles, sessions, one-time tokens, second factor |
| listings | listings and side tables, favourites, view counts, publication events, quota policy |
| valuation | registered models, price estimates |
| search | listing vectors |
| assistant | sessions, turns |
| messaging | conversations, messages |
| governance | verification, reports, moderation actions, flags, support, closure requests |

Each module's page describes its own tables. Changes are Django migrations in the module's
`migrations/` folder.

## Database roles

| Role | Can | Used by |
| --- | --- | --- |
| `migrator` | own and change the schema | `migrate` |
| `runtime` | read and write rows | the running application |
| `purger` | delete expired history | retention commands only |

History tables (audit, publication events, moderation and verification decisions) are append-only
for `runtime`, so a bug or an intruder in the application cannot rewrite them.
