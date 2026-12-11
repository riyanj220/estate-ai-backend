"""The "make your listing stand out" questions, asked once the Draft has all it needs to be
published: the optional details buyers filter on, a topic at a time, most of them answered by a
tap that code saves without any model call. The Seller may skip a topic or finish at any time."""

from dataclasses import dataclass

from apps.catalog import registry
from apps.catalog import selectors as catalog
from apps.listings.selectors import ListingView

AMENITIES = "amenities"
AMENITIES_PREFIX = "amenities:"  # what the picker sends: "Amenities: Park, Mosque"
DONE = "__done__"  # kept with the skipped fields when the Seller has had enough questions

# (field, question, hint), in the order asked; a field that does not apply to the property or
# already holds a value is left out.
TOPICS = (
    (AMENITIES, "What does it have, and what is nearby? Tap all that apply.", ""),
    ("condition", "What condition is it in?", ""),
    ("furnishing", "Does it come furnished?", ""),
    ("parking_spaces", "How many cars can park there?", ""),
    ("lift", "Is there a lift in the building?", ""),
    ("balcony_or_terrace", "Does it have a balcony or terrace?", ""),
    ("backup_electricity", "Is there backup electricity?", ""),
    ("servant_quarters", "Is there a servant quarter?", ""),
    ("construction_year", "Which year was it built?", "For example: 2018."),
    ("corner_plot", "Is it a corner plot?", ""),
    ("park_facing", "Does it face a park?", ""),
    ("boundary_wall", "Does it have a boundary wall?", ""),
    ("possession_status", "What is the possession status?", ""),
    ("road_access", "What kind of road is it on?", ""),
    ("price_negotiable", "Is the price negotiable?", ""),
    ("possession_availability", "When can the buyer move in?", ""),
    (
        "title_document_type",
        "Which ownership document do you have?",
        "Not sure what these mean? Just ask me.",
    ),
    ("security_deposit", "How much is the security deposit?", "For example: 2 lakh."),
    ("occupant_restrictions", "Who may rent it?", ""),
    ("pets_allowed", "Are pets allowed?", ""),
)
_COUNTS = {
    "parking_spaces": {"No parking": 0, "1 car": 1, "2 cars": 2, "3 cars": 3, "4 or more": 4},
    "servant_quarters": {"None": 0, "One": 1, "Two": 2},
}
_HOME_AMENITIES = (
    "electricity_backup", "broadband_internet", "central_air_conditioning", "elevator", "intercom",
    "community_lawn", "swimming_pool", "community_gym", "childrens_play_area", "community_mosque",
)  # fmt: skip
_LAND_AMENITIES = ("community_mosque", "community_lawn", "childrens_play_area", "medical_facility")
_WORK_AMENITIES = (
    "electricity_backup", "broadband_internet", "elevator", "lobby", "conference_room",
    "atm_in_building",
)  # fmt: skip
_NEARBY = ("nearby_mosque", "nearby_park", "nearby_school", "nearby_hospital", "nearby_gym")


@dataclass(frozen=True)
class Topic:
    field: str
    question: str
    hint: str
    choices: tuple[str, ...]
    multi: bool = False


def amenity_choices(listing: ListingView) -> dict[str, str]:
    """{label: code} of the amenities worth offering for this kind of property."""
    category = listing.fields["category"]
    wanted = {"plot": _LAND_AMENITIES, "commercial": _WORK_AMENITIES}.get(category, _HOME_AMENITIES)
    labels = {a.code: a.label for a in catalog.list_amenities()}
    return {labels[code]: code for code in (*wanted, *_NEARBY) if code in labels}


def _taps(spec: registry.FieldDef, listing: ListingView) -> dict[str, object]:
    """{label: stored value} for a topic answered by one tap; empty when it is typed."""
    if spec.id in _COUNTS:
        return _COUNTS[spec.id]
    if spec.type == "boolean":
        return {"Yes": True, "No": False}
    if spec.type == "enum":
        values = spec.values_for(listing.fields["purpose"], listing.fields["subtype"]) or ()
        return {str(v).replace("_", " ").capitalize(): v for v in values}
    return {}


def _applicable(listing: ListingView) -> list[tuple[registry.FieldDef, str, str]]:
    kind = tuple(listing.fields[n] for n in ("purpose", "category", "subtype"))
    specs = {spec.id: spec for spec in registry.fields()}
    return [
        (specs[name], question, hint)
        for name, question, hint in TOPICS
        if name in specs and specs[name].applies_to(*kind)
    ]


def answered(listing: ListingView, field_id: str) -> bool:
    value = listing.fields.get(field_id)
    if field_id == AMENITIES:  # a nearby facility mentioned in passing does not answer it
        return any(not code.startswith("nearby_") for code in value or {})
    return value not in (None, "")


def next_topic(listing: ListingView, held: set[str]) -> Topic | None:
    for spec, question, hint in _applicable(listing):
        if spec.id in held or answered(listing, spec.id):
            continue
        if spec.id == AMENITIES:
            return Topic(spec.id, question, hint, tuple(amenity_choices(listing)), multi=True)
        return Topic(spec.id, question, hint, tuple(_taps(spec, listing)))
    return None


def strength(listing: ListingView, required: tuple[int, int]) -> int:
    """How complete the listing is, in percent: required details, these topics and a photo."""
    topics = _applicable(listing)
    filled = required[0] + sum(answered(listing, spec.id) for spec, _, _ in topics)
    total = required[1] + len(topics) + 1
    return round(100 * (filled + bool(listing.media)) / total)


def updates(listing: ListingView, field_id: str, text: str) -> dict | None:
    """The value to store when `text` is a tap on this topic's choices; None for anything else."""
    wanted = " ".join(text.split()).casefold()
    if field_id == AMENITIES:
        if not wanted.startswith(AMENITIES_PREFIX):
            return None
        offered = {label.casefold(): code for label, code in amenity_choices(listing).items()}
        picked = [part.strip() for part in wanted[len(AMENITIES_PREFIX) :].split(",")]
        codes = [offered[name] for name in picked if name in offered]
        if not codes:
            return None
        held = dict(listing.fields.get(AMENITIES) or {})
        return {AMENITIES: {**held, **dict.fromkeys(codes, "present")}}
    spec = next((s for s, _, _ in _applicable(listing) if s.id == field_id), None)
    if spec is None:
        return None
    for label, value in _taps(spec, listing).items():
        if label.casefold() == wanted:
            return {field_id: value}
    return None
