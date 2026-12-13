# How one message is handled

Everything here is `send_turn` in [`services.py`](../../../apps/assistant/services.py).
The route is `POST /api/v1/assistant/sessions/{id}/turns` with `{message, client_turn_id}`.

```mermaid
flowchart TD
    A[message arrives] --> B[check owner, draft, length] --> C[redact] --> D[reserve a turn row]
    D -->|already answered| Z[return the stored turn]
    D --> E{skip / done?}
    E -->|yes| S[remember it, ask the next question]
    E --> F{exactly a tap choice?}
    F -->|yes| T[save the value, no model]
    F --> G[knowledge lookup, if a question] --> H[detect language] --> I[call the model]
    I --> J[parse and clean the answer] --> K[one transaction: save values and turn] --> L[next question]
```

## 1. Checks and redaction

The session must be yours and the listing still a draft. The message is 1 to 2,000 characters.
Then `redact` replaces your own phone, email and address, and anything shaped like one, with
`[phone removed]` and so on. **Only this redacted text is used from here on.**

## 2. Reserve the turn

Before any model call a row is written to `AssistantTurn` with an empty reply, while the session row
is locked. This gives three guarantees:

- the same `client_turn_id` again returns the stored answer, without calling the model
- a second message while one is in flight is refused (`conflict`)
- if the call fails, the row is deleted, so nothing half-finished remains (a row left by a crash is
  removed after 90 seconds)

A session holds at most 200 turns.

## 3. Shortcuts that need no model

| You send | What happens |
| --- | --- |
| "skip", "later", "baad mein" | the field is added to the session's `skipped` list; the next question |
| "done", "bas" during optional questions | no more optional questions |
| exactly one of the offered choices ("3", "Marla", "Yes") | saved directly by code |
| "DHA" when asked for the area | offered the matching areas to tap |

## 4. The model call

Built in `_request`, sent through the [AI gateway](../kernel.md):

| Part | Content |
| --- | --- |
| system | the fixed instructions in `prompts.py`, plus "answer in <language>" |
| history | the last **3** answered turns, then the question the app had just asked |
| context | knowledge passages, only when the message is a question ([details](knowledge-base.md)) |
| input | your redacted message |
| schema | the exact JSON shape the answer must have |

**The draft's current values are not sent.** The model only reads what you just said.

The schema is generated from the field registry for this kind of property (a house for sale has 36
fillable fields, from `bedrooms` to `monthly_installment`):

```json
{
  "reply": "Great, a 160 gaz house in Clifton.",
  "language": "en",
  "clarify": null,
  "fields": {"area_value": "160", "area_unit": "sqyd", "asking_price": "60000000", "bedrooms": null},
  "nearby": [{"facility": "nearby_school", "state": "present"}],
  "unmatched_nearby": []
}
```

Every field is required and nullable: `null` means "not said". With Groq, the model is asked in
strict schema mode; if it refuses that, the schema is described in the instructions instead. When
the free per-minute limit is hit, a second model is tried, then a wait of up to 6 seconds.

## 5. Not trusting the answer

The answer is treated like input from a stranger (`extraction.py`):

- only fields in the schema are read; anything else is ignored
- a text value that redaction would change is rejected
- a nearby facility counts only if your message actually names it (`mosque` or `masjid`)
- area and unit (and city and locality) are saved together or not at all
- the reply is redacted again, cut to 4,000 characters, and its own questions are removed, so only
  the application asks

City and area are **not** in the schema. `places.py` matches the catalogue's area names against your
message. Two different areas named means nothing is guessed.

## 6. Saving

In one transaction the values go through `listings.services.apply_updates` with origin `ai`, the
same function the form uses, and the turn row is completed. If you changed the draft in another tab
while the model was thinking, your values win and you are told which ones were left alone.

What the browser gets back: the turn (reply, what was saved, rejected, notices, sources), the next
step and a summary of the draft.

## When the model is unavailable

Over the limit, out of daily budget, too slow (20 seconds) or an error: the answer is `200` with a
message and **no turn**. Nothing was stored and the same message can be sent again.
