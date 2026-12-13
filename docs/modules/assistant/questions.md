# How it decides what to ask

No model is involved. [`planner.next_step`](../../../apps/assistant/planner.py) looks at the draft
and the field registry and returns **one** next step. Because it reads the draft, a value typed in
the form is never asked for in the chat.

```mermaid
flowchart TD
    A[a required field missing?] -->|yes| Q[ask it]
    A -->|no| B[an optional topic left?] -->|yes| T[ask it, with choices]
    B -->|no| C[no photo?] -->|yes| P[ask for photos]
    C -->|no| D[something skipped?] -->|yes| F[send to the form]
    D -->|no| R[ready to review]
```

## Required fields, in this order

1. area or society (with buttons for popular areas)
2. size and unit
3. price
4. bedrooms
5. bathrooms
6. title (a suggestion is offered, built from the draft: "3 bedroom house for sale in Clifton")
7. any other required field (for example price basis), in registry order

For a house for sale the registry requires title, price, price basis, area, unit, bedrooms,
bathrooms, city and locality, besides the type chosen when the draft was started.

## Optional topics (`enrich.py`)

Asked once the required ones are done, one per turn, and only those that apply to the property:
amenities and what is nearby (pick several), condition, furnishing, parking, lift, balcony, backup
electricity, servant quarter, construction year, corner plot, park facing, boundary wall, possession,
road, negotiable price, move-in time, ownership document, deposit, who may rent, pets.

## The progress figure

`strength` = (required filled + optional topics answered + 1 if there is a photo) as a share of all of
them that apply.

## Language

`language.py` decides, in code:

1. an explicit wish ("in roman urdu") wins
2. any Urdu script means Urdu
3. otherwise common words are counted: two or more Roman Urdu or English words decide
4. a short message ("5 marla") shows nothing, so the previous language stays

The application's own questions and replies are translated in `localized.py`. A sentence without a
translation stays English.
