# Messages and live updates inside

## Tables

| Table | Holds |
| --- | --- |
| `Conversation` | listing, the two accounts, `last_seq`, how far each side has read and cleared |
| `Message` | conversation, `seq`, sender, text, the browser's message id, `deleted_at` |

There is one conversation per listing and enquirer. Messages are numbered 1, 2, 3... inside it, so
"read up to 7" is one number and a client that reconnects asks for "everything after 7".

## Sending

One transaction: lock the sender, claim the idempotency key, lock the conversation, check it still
accepts messages, take the next number, save. A repeat returns the same message. Deleting erases the
text and leaves a "deleted" mark.

## Live updates

```mermaid
sequenceDiagram
    participant A as Sender
    participant S as Server
    participant B as Recipient
    B->>S: open WebSocket (session cookie)
    A->>S: POST message
    S->>S: save and commit
    S-->>B: {type: message.created, conversation_id, message_id, seq}
    B->>S: GET messages?after=6
```

The socket carries **ids only, never text**, so who may read a message is decided in one place, REST.
It only sends; a client that sends on it is disconnected.

| Setting | Value |
| --- | --- |
| sockets per account | 5 |
| session re-checked | every 30 seconds (closed if signed out or suspended) |
| closed when quiet | after 15 minutes; the browser reconnects |

The channel layer is **in memory**, so the server runs as one process. Running several would need a
shared layer such as Redis. Event shapes are committed in `events.schema.json`.
