# Listings (`apps/listings`)

The centre of the system: a property offered for sale or rent, from first draft to sold.

## Lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: create
    draft --> published: publish
    published --> archived
    published --> sold
    published --> rented
    sold --> archived
    rented --> archived
    archived --> published: republish
    published --> removed: moderation
    removed --> published: moderation
    removed --> archived: moderation
```

- The owner may edit `draft`, `published` and `archived` listings; `sold`, `rented` and `removed`
  are view only.
- `restricted` is a separate flag set by moderation: the listing is hidden and frozen until lifted.
- The moves are defined in `status.py` and `lifecycle.py`.

## Who can see a listing

```mermaid
flowchart LR
    L[listing] --> Q{published, not restricted,<br>owner active?}
    Q -->|yes| E[everyone]
    Q -->|no| O{the owner?}
    O -->|yes| S[owner only]
    O -->|no| N[not found]
```

`policy.py` is the **only** place this is decided. Lists, search, detail pages, photos, favourites
and chat all use it.

## Editing

All field changes go through `services.apply_updates(actor, id, base_revision, updates)`:

1. `validation.py` checks each value against the [field registry](catalog.md)
2. the revision must still be current
3. a published listing must stay complete
4. the change and who made it are written to `ListingRevision`

Each value remembers its **origin**: typed by hand or filled by the AI. An AI-filled important value
must be confirmed by the seller before publishing.

## Publishing

`publication.py` is the only code that sets `published`. In one transaction it checks the revision,
account state and completeness (`completeness.py`: required fields and at least one photo), then uses
one publication from the monthly allowance. See
[a request's journey](../architecture/request-journey.md).

| Rule | Detail |
| --- | --- |
| Monthly allowance | individual 2, agency 10, counted by Karachi calendar month; administrators can change it |
| Republishing | free in the same month if the property's identity has not changed |
| Correction | area and size may be fixed once within 24 hours of publishing |
| Photos | up to 10; one is the cover; an optional floor plan |
| Idle drafts | owner is told after 180 days, draft is deleted 30 days later |
| View counts | one per browser per 30 minutes; the owner is not counted |

## Other features here

- **Favourites** (`services.save_favourite`).
- **Public browsing** (`selectors.search_public`): the only query that applies search filters.
- **Agency portfolio** (`portfolio.py`): totals and view counts for the dashboard.
- **Area** (`area.py`): square yards, marla and acres are all stored also as square feet.

## Files

| File | Role |
| --- | --- |
| `services.py` | every change |
| `selectors.py` | every read, private and public views |
| `publication.py` | publish, republish, correct |
| `status.py`, `lifecycle.py` | statuses and allowed moves |
| `moderation.py` | restrict, remove, restore |
| `policy.py` | visibility |
| `validation.py`, `fields.py`, `completeness.py` | rules |
| `quota.py`, `quota_admin.py` | the allowance |
| `retention.py`, `erasure.py` | cleanup |
| `sample_data.py` | sample listings |

## Data

`PropertyListing` with side tables (`ListingTerms`, `ListingArea`, `ListingResidential`,
`ListingPlot`, `ListingCommercial`, `ListingLocation`, `ListingPrivateAddress`, `ListingAmenity`,
`ListingImage`, `ListingFloorPlan`, `ListingRevision`), plus `ListingQuotaPolicy`,
`PublicationEvent`, `SavedListing` and view counts.

## Events

Announces published, deleted, status changed and price-relevant details changed.

## Rules to keep

- Only the files above write listing rows; only `publication.py` publishes, only `moderation.py`
  restricts or removes. Tests in `tests/architecture` enforce it.
- The private address never appears in a public view.

## How it works inside

| Page | Answers |
| --- | --- |
| [Where a listing is stored](listings/storage.md) | tables, revisions, who wrote each value |
| [Publishing](listings/publishing.md) | checks, allowance, correction, status moves |
| [Photos and clean-up](listings/photos-and-cleanup.md) | upload, serving, views, idle drafts |

## Tests

```bash
uv run pytest tests/listings
```
