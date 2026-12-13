# Moderation and support (`apps/governance`)

Everything about keeping the marketplace trustworthy, and the administrator's work. It sits above
the other modules because it acts on all of them.

## Reports

```mermaid
stateDiagram-v2
    [*] --> pending: a user reports
    pending --> reviewing
    reviewing --> resolved
    reviewing --> dismissed
```

A user can report a listing or a conversation. A report changes nothing by itself: it keeps a
snapshot of what was reported, and an administrator decides. The reporter is told the outcome.

## Acting on a listing

| Action | Effect |
| --- | --- |
| Restrict | hidden and frozen until lifted |
| Remove | published becomes removed |
| Restore | removed goes back to published |
| Archive | removed becomes archived |

`moderation.py` records the decision, notifies the owner and asks
[listings](listings.md) to make the change. Separately, an account can be **suspended**
([accounts](identity.md)), which hides all its listings.

## Flags

`flags.py` points administrators at likely problems using two fixed rules, no AI:

- **duplicate**: two published listings of one owner with the same purpose, type, locality and size, and
  nearly the same price or title
- **suspicious**: open reports from two different people within 7 days

A new listing is checked at once; `manage.py run_flags` checks everything nightly.

## Agency verification

An agency sends its business details; an administrator approves, rejects or later revokes. It is a
light formality: nothing is checked against an outside register. Approval shows a badge.

## Support and account closure

- **Support**: a user writes to the platform team and both sides reply until it is closed.
  Suspended users can still write. At most 5 new requests a day.
- **Closure**: a user asks, an administrator approves. In one transaction the account is
  deactivated and every module erases or anonymises its share.

```mermaid
flowchart LR
    A[approve] --> D[deactivate account] --> E[each module erases its data] --> M[confirmation email]
```

## Privacy

Queues never show private text. To read a support conversation's details, a reported message or a
private address, the administrator states a reason, which is written to the audit trail first.

## How it works inside

[Reports, moderation and closure](governance/inside.md): tables, snapshots, flag rules.

## Files and data

`reports.py`, `moderation.py`, `flags.py`, `services.py` and `selectors.py` (verification),
`support.py`, `closure.py`, `retention.py`. Tables: `VerificationRequest`, `VerificationDecision`,
`Report`, `ReportTransition`, `ModerationAction`, `ListingFlag`, `ClosureRequest`,
`SupportRequest`, `SupportMessage`.

It also holds the sample-data commands (`seed_demo_data`, `seed_sample_data`), because building a
sample marketplace touches every module.

## Tests

```bash
cd tests/api && uv run pytest test_reports_api.py test_flags_api.py test_closure_api.py test_support_api.py test_verification_api.py
```
