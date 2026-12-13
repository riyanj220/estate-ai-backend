"""What to ask next (Story 5.10). No model call: the Draft and the Field registry decide, so a
value already there (typed in the chat or in the form) is never asked for again.

Missing required fields come first, one question at a time, those the chat can fill before those
only the form can. Then the optional details that make a listing stand out (`enrich`), then the
photos, and only then the review.
"""

from dataclasses import dataclass

from apps.assistant import enrich, places
from apps.catalog import registry
from apps.catalog import selectors as catalog
from apps.listings.completeness import SENSITIVE_FIELDS
from apps.listings.selectors import ListingView

_FIXED = frozenset({"purpose", "category", "subtype"})  # chosen when the Draft starts
OPTIONAL_LIMIT = 3
PHOTOS = "photos"
PHOTOS_QUESTION = "Now add some photos. Listings with photos get far more attention from buyers."
# Asked together, in this order; a required field not listed follows in registry order.
_GROUPS = (
    # first: where it is matters most to a buyer, and the suggested title needs it
    (("locality",), "Which area or society is it in?"),
    (("area_value", "area_unit"), "What is the area of the property, with its unit?"),
    (("asking_price",), "What price are you asking, in rupees?"),
    (("bedrooms",), "How many bedrooms does it have?"),
    (("bathrooms",), "How many bathrooms does it have?"),
    (("title",), "What title would you like for the listing (at least 10 characters)?"),
)
# One required detail on its own (the rest of its group is filled), asked as a person would.
_SINGLE = {
    "area_value": "How big is it? Just the number is fine.",
    "area_unit": "Which unit is that area in: marla, square yards or square feet?",
    "bedrooms": "How many bedrooms does it have?",
    "bathrooms": "How many bathrooms does it have?",
    "asking_price": "What price are you asking, in rupees?",
    "locality": "Which area or society is it in?",
    "city": "Which city is it in?",
}


def single_question(field_id: str) -> str:
    # "Could you tell me the ..." reads well for a singular or a plural name
    return _SINGLE.get(field_id, f"Could you tell me the {label(field_id)}?")


# How to answer, by the first field asked; plain examples the Seller can copy the shape of.
_HINTS = {
    "locality": "Tap one or type the name. Buyers see the area, never your address.",
    "area_value": "For example: 5 marla, 500 sq yd (gaz) or 1,200 sq ft. Roman Urdu is fine too.",
    "asking_price": "For example: 1.5 crore, 85 lakh, or 120000 a month for a rent.",
    "bedrooms": "Tap a number, or type it: teen bedroom do bathroom works too.",
    "bathrooms": "Tap a number, or type it.",
    "title": "A short, clear line a buyer will notice. Write your own.",
}


# Required choices the form sets that the chat can take as a tap: label -> stored value. The
# tap is applied by code (`choice_updates`), so it needs no model call and no registry change.
_ROOMS = {str(n): n for n in range(1, 7)}
_AREA_UNITS = {
    "Marla": "marla",
    "Square yards": "sqyd",
    "Square feet": "sqft",
    "Kanal": "kanal",
    "Acre": "acre",
}
_RENT_PERIODS = {"Per day": "day", "Per week": "week", "Per month": "month", "Per year": "year"}


_TITLE_WITH_SUGGESTION = (
    "A short, clear line a buyer will notice. Tap the suggestion, or write your own."
)
# the areas most listings are in; any other is typed
_POPULAR_AREAS = (
    "DHA Phase 6",
    "Clifton",
    "Gulshan-e-Iqbal",
    "Gulistan-e-Jauhar",
    "North Nazimabad",
    "PECHS",
    "Bahadurabad",
    "Bahria Town Karachi",
)


def _popular_areas() -> tuple[str, ...]:
    known = {ref.name for ref in catalog.active_localities()}
    return tuple(name for name in _POPULAR_AREAS if name in known)


def _locality_updates(text: str) -> dict | None:
    """The city and locality when `text` is nothing but the name of one area or society."""
    found = places.find_locality(text, [])
    if found is None or not places.same_name(text, found.name):
        return None
    return {"city": str(found.city_id), "locality": str(found.id)}


def _tap_choices(field_id: str, purpose: str) -> dict[str, object]:
    if field_id in ("bedrooms", "bathrooms"):
        return _ROOMS
    if field_id == "area_unit":
        return _AREA_UNITS
    if field_id == "rental_period":
        return _RENT_PERIODS
    if field_id == "price_basis":
        if purpose == "rent":
            return {"Rent for the rental period": "rental_period"}
        return {"Total price": "total", "Price per unit of area": "per_unit"}
    return {}


_TAP_QUESTIONS = {
    "price_basis": (
        "Is that the total price, or a price per unit of area?",
        "Most sellers mean the total price.",
    ),
    "rental_period": ("How often is the rent paid?", "Most homes are rented by the month."),
}


@dataclass(frozen=True)
class NextStep:
    kind: str  # "required", "enrich", "photos" or "review"
    question: str
    fields_asked: tuple[str, ...] = ()
    optional: tuple[str, ...] = ()
    in_form: bool = False
    hint: str = ""  # an example of how to answer, in friendly words
    choices: tuple[str, ...] = ()  # answers the Seller can tap, each sent as a message
    suggestion: str = ""  # a title made from the Draft's own facts, to accept with one tap
    done: int = 0  # required details filled in ...
    total: int = 0  # ... of all the Draft needs
    skippable: bool = False  # the Seller may leave this for the form
    multi: bool = False  # several of the choices may be picked at once
    strength: int = 0  # how complete the listing is, in percent


def label(field_id: str) -> str:
    """A field id in plain words."""
    return field_id.removesuffix("_ft").removesuffix("_sqft").replace("_", " ")


def _missing(listing: ListingView, requirement: str) -> list[registry.FieldDef]:
    purpose, category, subtype = (listing.fields[n] for n in ("purpose", "category", "subtype"))
    return [
        spec
        for spec in registry.fields()
        if spec.requirement == requirement
        and not spec.derived
        and spec.id not in _FIXED
        and spec.applies_to(purpose, category, subtype)
        and listing.fields.get(spec.id) in (None, "")
    ]


def _progress(listing: ListingView) -> tuple[int, int]:
    """(required details filled in, required details in all) for this Draft."""
    purpose, category, subtype = (listing.fields[n] for n in ("purpose", "category", "subtype"))
    needed = [
        spec
        for spec in registry.fields()
        if spec.requirement == "required_for_publication"
        and not spec.derived
        and spec.id not in _FIXED
        and spec.applies_to(purpose, category, subtype)
    ]
    missing = len(_missing(listing, "required_for_publication"))
    return len(needed) - missing, len(needed)


def suggested_title(listing: ListingView) -> str:
    """A title from the Draft's own confirmed-or-not facts; "" when there is not enough yet."""
    fields = listing.fields
    key = catalog.parse_uuid(fields.get("locality"))
    place = catalog.locality_names([key]).get(key, "") if key else ""
    subtype = str(fields.get("subtype", "")).replace("_", " ")
    if not place or not subtype:
        return ""
    rooms = fields.get("bedrooms")
    lead = f"{rooms} bedroom {subtype}" if isinstance(rooms, int) and rooms > 0 else subtype.title()
    title = f"{lead} for {fields.get('purpose', 'sale')} in {place}"
    return title[:100] if len(title) >= 10 else ""


def _choices(spec: registry.FieldDef, listing: ListingView) -> tuple[str, ...]:
    if spec.type == "boolean":
        return ("Yes", "No")
    if spec.type == "enum":
        values = spec.values_for(listing.fields["purpose"], listing.fields["subtype"])
        return tuple(str(value).replace("_", " ") for value in values)
    return ()


def next_step(listing: ListingView, skipped: tuple[str, ...] | list[str] = ()) -> NextStep | None:
    """None for a Listing that is no longer a Draft. A field the Seller skipped is not asked
    again; when only skipped ones are left, the step says so and points at the form."""
    if listing.status != "draft":
        return None
    done, total = _progress(listing)
    held = set(skipped)
    if "locality" in held:
        held.add("city")  # the two are one choice
    missing = {spec.id: spec for spec in _missing(listing, "required_for_publication")}
    for names, question in _GROUPS:
        asked = tuple(name for name in names if name in missing and name not in held)
        if asked:
            if len([n for n in names if n in missing]) < len(names):
                question = single_question(asked[0])
            suggestion = suggested_title(listing) if "title" in asked else ""
            choices = ()
            if asked == ("locality",):
                choices = _popular_areas()
            elif len(asked) == 1:  # one detail that has a few usual answers can be tapped
                choices = tuple(_tap_choices(asked[0], listing.fields["purpose"]))
            return NextStep(
                "required",
                question,
                asked,
                hint=_TITLE_WITH_SUGGESTION if suggestion else _HINTS.get(asked[0], ""),
                choices=choices,
                suggestion=suggestion,
                done=done,
                total=total,
                skippable=True,
            )
    # what is left has no question of its own: chat-fillable first
    for spec in sorted(missing.values(), key=lambda s: not s.ai_extractable):
        if spec.id in held:
            continue
        taps = _tap_choices(spec.id, listing.fields["purpose"])
        if taps:
            question, hint = _TAP_QUESTIONS[spec.id]
            if spec.id == "price_basis" and listing.fields["purpose"] == "rent":
                question, hint = (
                    "Please confirm that the price is the rent for each rental period.",
                    "",
                )
            return NextStep(
                "required", question, (spec.id,), hint=hint, choices=tuple(taps),
                done=done, total=total, skippable=True,
            )  # fmt: skip
        if spec.ai_extractable:
            return NextStep(
                "required",
                single_question(spec.id),
                (spec.id,),
                choices=_choices(spec, listing),
                done=done,
                total=total,
                skippable=True,
            )
        question = f"Please choose the {label(spec.id)} in the form."
        return NextStep("required", question, (spec.id,), in_form=True, done=done, total=total)
    waiting = tuple(sorted(held & missing.keys()))  # required, but left for the form
    shared = {"done": done, "total": total, "strength": enrich.strength(listing, (done, total))}
    if enrich.DONE not in held and (topic := enrich.next_topic(listing, held)):
        return NextStep(
            "enrich", topic.question, (topic.field,), hint=topic.hint, choices=topic.choices,
            multi=topic.multi, skippable=True, **shared,
        )  # fmt: skip
    if not listing.media and PHOTOS not in held:
        return NextStep("photos", PHOTOS_QUESTION, (PHOTOS,), skippable=True, **shared)
    if waiting:
        names = ", ".join(label(name) for name in waiting)
        question = f"Everything I can help with is done. Still to add in the form: {names}."
        return NextStep("required", question, waiting, in_form=True, **shared)
    optional = tuple(
        spec.id
        for spec in _missing(listing, "recommended")
        if spec.ai_extractable and spec.id != "description"
    )[:OPTIONAL_LIMIT]
    question = "All required details are filled in. You can review your listing now."
    unconfirmed = [
        label(name)
        for name in ("city", *SENSITIVE_FIELDS)  # the city too is a quota identity
        if listing.provenance.get(name, {}).get("confirmed") is False
    ]
    if unconfirmed:
        question += f" Please confirm there: {', '.join(unconfirmed)}."
    if not listing.media:
        question += " Add at least one photo before publishing."
    if optional:
        question += f" If you like, you can also tell me: {', '.join(map(label, optional))}."
    return NextStep("review", question, optional=optional, **shared)


def choice_updates(listing: ListingView, step: NextStep | None, text: str) -> dict | None:
    """The values to store when `text` is exactly one of the tap choices of `step` for a field the
    chat sets by tap; None for anything else (it goes to the model as usual)."""
    if step is None or step.kind not in ("required", "enrich") or len(step.fields_asked) != 1:
        return None
    field_id = step.fields_asked[0]
    if step.kind == "enrich":
        return enrich.updates(listing, field_id, text)
    if field_id == "locality":
        return _locality_updates(text)
    taps = _tap_choices(field_id, listing.fields["purpose"])
    wanted = " ".join(text.split()).casefold()
    value = next((v for label_, v in taps.items() if label_.casefold() == wanted), None)
    if value is None:
        return None
    updates = {field_id: value}
    if field_id == "rental_period" and not listing.fields.get("price_basis"):
        updates["price_basis"] = "rental_period"  # the one basis a rent can have
    return updates
