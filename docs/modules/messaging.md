# Messaging (`apps/messaging`)

Private conversations between someone interested in a listing and its owner. There is one
conversation per listing and enquirer.

## Sending a message

```mermaid
sequenceDiagram
    participant B as Buyer
    participant M as messaging
    participant DB as PostgreSQL
    participant WS as Live channel
    participant O as Owner
    B->>M: POST message (idempotency key)
    M->>DB: lock, check, number, store
    M--)WS: after commit: message sent (ids only)
    WS--)O: event
    O->>M: GET messages after the last number seen
    M-->>O: the text
```

- The live channel carries **ids and numbers, never text**. The text is read over the API, where the
  "only the two participants" rule is checked. A browser that lost its connection resumes the same
  way, by asking for everything after the last number it has.
- Each message has a sequence number within its conversation; read marks use it.

## How it works inside

[Messages and live updates](messaging/inside.md): tables, numbering, the WebSocket.

## Rules

| Rule | Detail |
| --- | --- |
| Who can read | only the two participants, not even an administrator |
| Who can send | an active account with a verified email |
| Read only | when the listing is no longer public or an account is not active |
| Limits | 2,000 characters; 60 messages a minute; 20 new conversations a day |
| Delete a message | by its sender, for both; a "deleted" mark stays |
| Delete a chat | hides it from your view only, until a new message arrives |

Phone numbers **are** allowed in messages: this is where people exchange them.

An administrator sees message text only through a [report](governance.md), which keeps the reported
messages and a few before them.

## Files and data

`services.py` (send, read marks, delete, typing), `selectors.py` (inbox, history, report evidence),
`events.py`. Tables: `Conversation`, `Message`. Delivery over the WebSocket is in
[presentation](presentation.md#live-updates). When an account is closed, conversations are kept for
the other participant.

## Tests

```bash
uv run pytest tests/messaging
```
