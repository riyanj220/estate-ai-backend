# Writing the description

[`write_description`](../../../apps/assistant/services.py) and
[`description.py`](../../../apps/assistant/description.py).
Route: `POST /api/v1/assistant/sessions/{id}/description`.

```mermaid
flowchart LR
    F[confirmed facts only] --> M[model: sentences,<br>each citing facts] --> C[check every sentence] --> S[save as an unconfirmed AI value]
```

1. **Facts** are the draft's public values as text (`facts.py`), for example `bedrooms: 3`,
   `locality: Clifton`. Unconfirmed values are left out and reported back to you. Private fields
   never appear.
2. The model is told to state only those facts, without praise words, price or title, and to list for
   **each sentence** which facts it rests on.
3. **Each sentence is checked** and dropped if it:
   - cites nothing, or a fact that was not given
   - contains a number that its cited facts do not
   - names an amenity or facility its cited facts do not
   - says verified, approved, guaranteed, certified or legal
   - contains contact details, or is over 300 characters
4. At least two paragraphs, or three good sentences, must survive; otherwise one more attempt, then
   an honest "I could not write one".

The check cannot judge adjectives, so the seller reviews the text. A description you wrote yourself is
not replaced unless you ask. It counts as one assistant message.
