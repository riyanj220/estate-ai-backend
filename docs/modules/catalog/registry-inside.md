# How the field registry drives everything

One YAML entry is enough for a field to appear in several places. There are 101 fields, at registry
version 12.

```mermaid
flowchart TD
    Y[fields.yaml] --> L[registry.py<br>loads once, frozen objects]
    L --> V["listings/validation.py<br>type, range, cross-field rules"]
    L --> C["completeness.py<br>required_for_publication"]
    L --> F["filters.py<br>searchable public fields"]
    L --> X["extraction.py<br>ai_extractable fields"]
    L --> M["valuation features<br>valuation_input"]
    L --> Q["publication fingerprint<br>quota_identity"]
    L --> API["GET /api/v1/registry<br>the website builds its forms"]
```

| Key | Meaning |
| --- | --- |
| `type` | enum, text, money, integer, decimal, boolean, date, reference, amenities, url |
| `requirement` | required for publication, recommended or optional |
| `applicability` | which purposes, categories and subtypes; empty lists mean all |
| `class` | public or private |
| `section` | where a form groups it |

The counted identity fields are purpose, category, subtype, area value, area unit, city and area.

**Adding a field:** add the entry, raise `version`, run the lock script, and, if it needs its own
database column, add it to a listing side table with a migration; otherwise it lives in
`ListingTerms.extra_attributes`. The [steps](../../guides/common-changes.md) cover it.

The lock file (`fields.lock`) holds the version and a hash of the content, so a change without a
version bump fails.
