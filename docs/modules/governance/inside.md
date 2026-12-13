# Reports, moderation and closure inside

## Tables

| Table | Holds |
| --- | --- |
| `Report`, `ReportTransition` | what was reported, by whom, a **snapshot** taken then, each status change |
| `ModerationAction` | action, administrator, reason, status before and after |
| `ListingFlag` | advisory flags |
| `VerificationRequest`, `VerificationDecision` | agency verification |
| `SupportRequest`, `SupportMessage` | help requests and their thread |
| `ClosureRequest` | requests to close an account |

A report keeps its own copy (the listing as the public saw it, or the chosen messages), so it can
still be judged after the content changes or is deleted.

## Acting on a listing

```mermaid
flowchart LR
    A[administrator + reason] --> C[listings.moderation<br>changes the listing] --> R[ModerationAction row] --> N[notification to the owner]
```

All in one transaction. Governance never writes listing tables itself.

## Flags

Two fixed rules, no model, run nightly by `manage.py run_flags` (and on publish):

- **duplicate**: two published listings of one owner with the same purpose, category, area and size,
  and a price within 2% or a title at least 90% alike
- **suspicious**: open reports from two different people within 7 days

A flag only draws attention; it changes nothing.

## Closing an account

Approval, in one transaction: deactivate, then `erasure.erase_all` asks **every module** to delete or
anonymise what it holds for that account, and the person is emailed.
