# What EstateAI does

A marketplace where people in Karachi list property for sale or rent, and others find it and ask
about it.

## Who uses it

| Who | What they can do |
| --- | --- |
| **Visitor** | Browse, search, see a listing, its map and price estimate |
| **Individual** | All of that, plus list property, save favourites, message sellers |
| **Agency** | An individual's abilities, plus an agency profile, dashboard and optional verification |
| **Administrator** | Review listings and reports, verify agencies, manage cities and limits |

Administrators are created from the command line only; nobody can register as one.

## A listing's life

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Published: publish
    Published --> Archived: archive
    Published --> Sold: mark sold (sale)
    Published --> Rented: mark rented (rent)
    Sold --> Archived
    Rented --> Archived
    Archived --> Published: republish
    Published --> Removed: administrator
    Removed --> Published: administrator restores
    Removed --> Archived: administrator
```

- Only **Published** listings are public.
- Publishing needs the required details, at least one photo and a confirmed email address, and uses
  one of the account's monthly publications.
- An administrator can also **restrict** a listing: it stays in its status but is hidden and frozen.

## The main journeys

**Selling.** Create a draft, then either fill in the form or talk to the assistant ("160 gaz house
in Clifton, 6 crore"). The assistant asks for what is missing, in English, Roman Urdu or Urdu, and
offers tappable choices. Review everything, add photos, publish.

**Buying.** Filter by city, area, price, size and type, or just write "a quiet 3 bed flat near a
school". Open a listing to see photos, details, a map of the area and an estimated value with a
five-year forecast. Save it, or message the seller.

**Keeping it trustworthy.** Anyone signed in can report a listing or a conversation. Administrators
review reports, restrict or remove listings, verify agencies and suspend accounts. Every such action
is recorded.

## Where AI is used

| Feature | What does the work |
| --- | --- |
| Assistant chat and written descriptions | A hosted language model (Groq or Gemini) |
| Natural-language search | The language model turns the sentence into filters |
| Voice search | A hosted speech model (Whisper on Groq, or Gemini) |
| "Meaning" ranking of results | A small model running inside the backend |
| Price estimate and forecast | The project's own trained model |

The application works without AI: forms, filters and browsing never depend on a model.

## Things it deliberately does not do

- No payments; the monthly publication allowance is a limit, not a purchase.
- A seller's **exact address is never public**. Buyers see the area only.
- Price figures are estimates from synthetic training data, not a professional valuation.
