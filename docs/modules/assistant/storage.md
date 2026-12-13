# What the assistant stores

## Its own two tables

**`AssistantSession`**: one conversation about one draft; at most one open per listing.

| Column | Holds |
| --- | --- |
| `account_id`, `listing_id` | whose, and about what (plain ids) |
| `registry_version`, `schema_version` | the field definitions it started with |
| `skipped` | fields the seller chose to leave, for example `["condition", "__done__"]` |
| `created_at`, `closed_at` | |

**`AssistantTurn`**: one message and its reply.

| Column | Holds |
| --- | --- |
| `sequence`, `client_turn_id` | order, and the browser's id for repeats |
| `user_text`, `reply_text` | **redacted** text; an empty reply means "being answered" |
| `sources` | `[{"title": "...", "source": "...", "version": 1}]` |
| `result` | what the turn did (below) |

```json
{"applied": [{"field": "area_value", "value": "160.0000"}],
 "rejected": [], "conflicts": [], "notices": [], "message": "", "language": "en"}
```

## Where the property values go

Not here. They are written to the [listing's own tables](../listings.md), like form input. Three
things record that the AI did it:

- `PropertyListing.provenance`: per field, `{"origin": "ai", "confirmed": false}`
- `ListingRevision`: a history row with `origin = ai` and what changed
- the turn's `result.applied`

Confirming on the review page saves the same value again as `manual`, `confirmed: true`.

## Also written

| Table | What |
| --- | --- |
| `AiRequestLog` | feature, provider, model, milliseconds, outcome. **No text** |
| `AiBudgetLedger` | requests used per provider per day |
| `RateLimitCounter` | messages this hour, under a hashed key |

## Never stored

The message before redaction, the instructions sent, and the provider's raw answer.

## Deletion

Sessions and turns are deleted when the draft is deleted, 90 days after the listing is first
published, and when the account is closed (`retention.py`, `erasure.py`).
