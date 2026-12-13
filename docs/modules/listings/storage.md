# Where a listing is stored

One listing is one row in `listings_propertylisting` plus small side tables, so that each kind of
data is read only when needed ([`models.py`](../../../apps/listings/models.py)).

```mermaid
erDiagram
    PropertyListing ||--o| ListingTerms : price
    PropertyListing ||--o| ListingArea : size
    PropertyListing ||--o| ListingResidential : rooms
    PropertyListing ||--o| ListingPlot : plot
    PropertyListing ||--o| ListingCommercial : commercial
    PropertyListing ||--o| ListingLocation : area
    PropertyListing ||--o| ListingPrivateAddress : address
    PropertyListing ||--o{ ListingAmenity : has
    PropertyListing ||--o{ ListingImage : photos
    PropertyListing ||--o| ListingFloorPlan : plan
    PropertyListing ||--o{ ListingRevision : history
```

| Table | Holds |
| --- | --- |
| `PropertyListing` | owner, status, type (purpose, category, subtype), title, description, video link, `provenance`, `revision`, moderation flags and dates |
| `ListingTerms` | price and basis, rent terms, utilities; `extra_attributes` (JSON) for newer fields without a column |
| `ListingArea` | value, unit, marla basis, and `area_sqft` **calculated by the server** |
| `ListingResidential` / `ListingPlot` / `ListingCommercial` | details by property type |
| `ListingLocation` | city, area (catalogue ids), society, phase, sector, block: **public** |
| `ListingPrivateAddress` | street, house number, exact coordinates: **owner only** |
| `ListingAmenity` | one row per amenity, `present` or `none` |
| `ListingImage`, `ListingFloorPlan` | a link to a stored file and its order |
| `ListingRevision` | who changed what, `manual` or `ai`, at which revision |

The private address has its own table so a public query cannot pick it up by accident.

`area_sqft`: sq yd × 9, acre × 43,560, marla × its basis, kanal × 20 marla. Marla with no basis
stays empty rather than guessed.

## Two columns worth knowing

- **`revision`** rises with every change. A save must send the revision it was based on; if it is
  old, the answer is `stale_revision` with the current values, so two tabs cannot overwrite each
  other.
- **`provenance`** is JSON per field: `{"bedrooms": {"origin": "ai", "confirmed": false}}`.

## Writing

The form, the assistant and corrections all end in the same function, `services.write_locked`. It
locks the row, validates every value against the [field registry](../catalog.md), writes the side
tables, updates provenance, raises the revision and records history, all in one transaction.
