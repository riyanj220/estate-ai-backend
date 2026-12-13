# AI assistant (`apps/assistant`)

A chat that fills in a draft listing with the seller. It understands English, Roman Urdu and Urdu.

The idea that shapes everything: **the model proposes, the application decides.** The model reads a
message and suggests values; ordinary code checks them, saves them through the same path as the
form, and chooses what to ask next.

## How it works inside

| Page | Answers |
| --- | --- |
| [One message, step by step](assistant/turn.md) | what is sent to the model, how the answer is checked and saved |
| [What it asks](assistant/questions.md) | the order of questions, choices, languages |
| [Writing the description](assistant/description.md) | how invented claims are kept out |
| [Knowledge base](assistant/knowledge-base.md) | what it contains, how passages are found |
| [What is stored](assistant/storage.md) | tables, columns, retention |

## One turn

```mermaid
sequenceDiagram
    participant U as Seller
    participant A as assistant
    participant M as Language model
    participant L as listings
    U->>A: "160 gaz house in clifton, 6 crore"
    A->>A: redact; was it a tap on a choice?
    A->>M: one call: reply + facts (strict schema)
    M-->>A: structured answer (untrusted)
    A->>L: apply_updates(origin = AI)
    A->>A: what is still missing?
    A-->>U: reply + next question + tap choices
```

- **One model call per message.** Tapping an offered choice needs none.
- Only fields marked `ai_extractable` in the [registry](catalog.md) can be filled. City and area are
  matched by code against the catalogue (`places.py`), never picked by the model.
- AI-filled values are stored **unconfirmed**. Purpose, type, price, area and location must be
  confirmed on the review page before publishing.
- A value the seller changed while the model was thinking is not overwritten.

## What gets asked, and in what order

`planner.py` decides, from the draft itself, so it never asks for something already known:

1. area or society
2. size and unit
3. price
4. bedrooms, bathrooms
5. title (one is suggested)
6. then optional details that make the listing stand out, mostly tap answers (`enrich.py`), skippable
7. photos, then review and publish

A progress figure shows how complete the listing is.

## Language

`language.py` detects the seller's language in code, because models get it wrong too often. The
application's own sentences in Roman Urdu and Urdu are in `localized.py`; the model's instructions
are constants in `prompts.py`.

## Writing the description

`description.py` asks the model to write from **confirmed facts only**, sentence by sentence, each
naming the facts it rests on. A sentence that states a number or amenity the facts do not hold,
claims something is verified or contains contact details is dropped. The seller reviews the result.

## Questions about the product

If a message looks like a question ("how long does a draft last?"), the closest passages from the
[knowledge base](catalog.md#knowledge-passages) are given to the model with their sources.

## Limits, privacy, retention

- 30 messages an hour, 2,000 characters each; part of the daily AI budget is kept for this feature.
- Only redacted text is stored, and only for answered turns. Only the owner can read a session.
- History is deleted with the draft, or 90 days after the listing is first published.
- If the model is unavailable, the seller carries on with the form. Nothing is lost.

## Files

`services.py` (sessions and turns) · `extraction.py` (answer to draft) · `planner.py` ·
`enrich.py` · `description.py` · `facts.py` · `places.py` · `language.py` · `localized.py` ·
`prompts.py` · `selectors.py` · `retention.py`. Data: `AssistantSession`, `AssistantTurn`.

## Tests

```bash
uv run pytest tests/assistant
```
