"""From the model's structured answer to the Draft (Story 5.9).

The answer is untrusted: only the fields of the code-generated schema are read, text values must
survive redaction unchanged, and every write goes through `listings.services.apply_updates` with
origin `ai` (so it is judged by the registry rules and stored unconfirmed). A value that fails is
not saved; a value the Seller changed while the model was working is never overwritten. City and
locality are not asked of the model: they are set when `places` finds one catalogue locality, and
never over a value the Seller set.
"""

import json
from dataclasses import dataclass, field

from apps.assistant import places
from apps.assistant.facts import SYNONYMS, amenities_text, mentions
from apps.assistant.planner import label
from apps.catalog import extraction as schemas
from apps.catalog import selectors as catalog
from apps.kernel.actor import Actor
from apps.kernel.ai.redaction import KnownValues, redact
from apps.listings import services as listings
from apps.listings.lifecycle import Origin
from apps.listings.selectors import ListingView, field_text

MAX_ANSWER = 20_000  # characters
CONTACT_NOTICE = (
    "I removed a phone number, email address or street address from your message. "
    "Please enter those in the form instead; I do not save them."
)
# Fields that only mean something together: if one cannot be saved, none of them is.
_PLACE = ("city", "locality")
_TOGETHER = (frozenset({"area_value", "area_unit", "marla_basis"}), frozenset(_PLACE))
AMENITIES = "amenities"  # nearby facilities are written into the amenities map (Story 5.11)
MAX_UNMATCHED = 5


def nearby_facilities() -> dict[str, str]:
    """The catalogue's nearby facilities as code to label."""
    return {a.code: a.label for a in catalog.list_amenities() if a.kind == "nearby"}


def _nearby_schema() -> dict:
    facility = {"type": "string", "enum": list(nearby_facilities())}
    properties = {"facility": facility, "state": {"type": "string", "enum": ["present", "none"]}}
    item = {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }
    return {"type": "array", "items": item}


def turn_schema(purpose: str, subtype: str) -> dict:
    """Strict mode: one object for the reply and the facts, so a turn is one model call."""
    properties = {
        "reply": {"type": "string"},
        "language": {"type": "string", "enum": ["en", "roman_urdu", "urdu"]},
        "clarify": {"type": ["string", "null"]},
        "fields": schemas.extraction_schema(purpose, subtype),
        "nearby": _nearby_schema(),
        "unmatched_nearby": {"type": "array", "items": {"type": "string"}},
    }
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


@dataclass(frozen=True)
class Parsed:
    reply: str = field(repr=False)
    language: str = "en"  # of the Seller's newest message
    clarify: str = field(default="", repr=False)
    fields: dict = field(default_factory=dict, repr=False)
    nearby: list = field(default_factory=list, repr=False)
    unmatched: list = field(default_factory=list, repr=False)


def parse(text: str) -> Parsed | None:
    """None for a broken or oversized structured answer. Plain prose is a reply with no facts."""
    if len(text) > MAX_ANSWER:
        return None
    if not text.lstrip().startswith("{"):
        return Parsed(text)
    try:
        data = json.loads(text)
        reply, clarify, fields = data["reply"], data.get("clarify"), data.get("fields")
        nearby, unmatched = data.get("nearby"), data.get("unmatched_nearby")
    except (ValueError, KeyError, TypeError, RecursionError):
        return None
    if not isinstance(reply, str):
        return None
    spoken = data.get("language")
    return Parsed(
        reply,
        spoken if spoken in ("en", "roman_urdu", "urdu") else "en",
        clarify if isinstance(clarify, str) else "",
        fields if isinstance(fields, dict) else {},
        nearby if isinstance(nearby, list) else [],
        unmatched if isinstance(unmatched, list) else [],
    )


@dataclass
class Written:
    applied: dict = field(default_factory=dict)  # field id -> wire value
    rejected: dict = field(default_factory=dict)  # field id -> code
    conflicts: list = field(default_factory=list)
    view: ListingView | None = None  # the Draft after the write, when something was written

    def as_json(self, notices: list[str]) -> dict:
        if self.rejected:
            names = ", ".join(map(label, self.rejected))
            notices = [*notices, f"I could not save: {names}. Please check and tell me again."]
        if self.conflicts:
            names = ", ".join(map(label, self.conflicts))
            notices = [*notices, f"You changed these meanwhile, so I left them: {names}."]
        return {
            "applied": [{"field": k, "value": v} for k, v in self.applied.items()],
            "rejected": [{"field": k, "code": v} for k, v in self.rejected.items()],
            "conflicts": list(self.conflicts),
            "notices": notices,
        }


def _with_partners(names: set[str], pending: dict) -> set[str]:
    for group in _TOGETHER:
        if names & group:
            names = names | (group & pending.keys())
    return names


def _proposed(listing: ListingView, fields: dict, values: KnownValues, out: Written) -> dict:
    schema = schemas.extraction_schema(listing.fields["purpose"], listing.fields["subtype"])
    updates = {}
    for name in schema["properties"]:  # never keyed by what the model sent
        value = fields.get(name)
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        if not isinstance(value, str | int):  # a boolean is an int
            out.rejected[name] = "invalid"
        elif isinstance(value, str) and redact(value, values).value != value:
            out.rejected[name] = "contains_contact_details"
        else:
            updates[name] = value
    for name in _with_partners(set(out.rejected), updates) & updates.keys():
        out.rejected[name] = "invalid"
        del updates[name]
    return updates


def stated_nearby(items: list, message: str) -> dict[str, str]:
    """{code: state} for catalogue facilities that the message really names: a facility the
    Seller did not mention is dropped, whatever the model says."""
    facilities = nearby_facilities()
    found = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        code, state = item.get("facility"), item.get("state")
        if not isinstance(code, str) or code not in facilities or state not in ("present", "none"):
            continue
        if mentions(SYNONYMS.get(code, (facilities[code],)), message):
            found[code] = state
    return found


def unmatched_notice(items: list, message: str) -> str:
    """What to tell the Seller about a facility that matches no catalogue entry. Only words taken
    from the (redacted) message are repeated. An on-property amenity does have a list entry, but
    chat records nearby facilities only, so the Seller is sent to the form for it."""
    facilities = nearby_facilities()
    known = [SYNONYMS.get(code, (label_,)) for code, label_ in facilities.items()]
    in_form = tuple(a.label for a in catalog.list_amenities() if a.kind != "nearby")
    names, for_form = [], []
    for item in items:
        name = " ".join(item.split()) if isinstance(item, str) else ""
        if not name or len(name) > 40 or name.lower() not in message.lower():
            continue
        if any(mentions(words, name) for words in known):
            continue
        (for_form if mentions(in_form, name) else names).append(name)

    def listed(found: list) -> str:
        return ", ".join(dict.fromkeys(found[:MAX_UNMATCHED]))

    parts = []
    if for_form:
        parts.append(
            f"Please tick these in the form's Amenities section: {listed(for_form)}. "
            "I do not record them from chat."
        )
    if names:
        parts.append(
            f"I have no list entry for: {listed(names)}. "
            f"Nothing was saved for it. I can record: {', '.join(facilities.values()).lower()}."
        )
    return " ".join(parts)


def _merged(view: ListingView, nearby: dict[str, str]) -> dict[str, str]:
    """The amenities map replaces the stored one, so what is there is kept."""
    return {**(view.fields.get(AMENITIES) or {}), **nearby}


def _by_seller(listing: ListingView, name: str) -> bool:
    """A value the Seller typed or confirmed (anything that is not an unconfirmed AI value)."""
    return (
        listing.fields.get(name) is not None
        and listing.provenance.get(name, {}).get("origin") != Origin.AI.value
    )


def _place(listing: ListingView, message: str, pending: dict) -> None:
    """Add the city and locality of the one locality named, and drop a `society` that only
    repeats its name."""
    texts = [pending[n] for n in places.LOCATION_TEXTS if isinstance(pending.get(n), str)]
    city = catalog.parse_uuid(listing.fields.get("city")) if _by_seller(listing, "city") else None
    found = places.find_locality(message, texts, city)
    if found is None:
        return
    if listing.fields.get("locality") != str(found.id):
        if _by_seller(listing, "locality"):
            return
        if listing.fields.get("city") != str(found.city_id):
            pending["city"] = str(found.city_id)
        pending["locality"] = str(found.id)
    if places.same_name(str(pending.get("society", "")), found.name):
        del pending["society"]


def _wire(name: str, value) -> str | int | bool | None:
    """The value as the turn reports it: a place by its name, not its id."""
    if name in _PLACE:
        key = catalog.parse_uuid(value)
        names = catalog.city_names if name == "city" else catalog.locality_names
        return names([key]).get(key, "")
    return field_text(name, value)


def apply(
    actor: Actor,
    listing: ListingView,
    fields: dict,
    values: KnownValues,
    nearby: dict[str, str] | None = None,
    message: str = "",
) -> Written:
    """Write what can be written against the revision of `listing` (read before the model call).

    A stale revision is reconciled once: fields the Seller has since changed are left alone and
    reported; the rest are applied to the current revision."""
    out = Written()
    pending = _proposed(listing, fields, values, out)
    _place(listing, message, pending)
    stored = listing.fields.get(AMENITIES) or {}
    nearby = {c: s for c, s in (nearby or {}).items() if stored.get(c) != s}
    if nearby:
        pending[AMENITIES] = _merged(listing, nearby)
    revision, reconciled = listing.revision, False
    while pending:
        try:
            view = listings.apply_updates(actor, listing.id, revision, pending, Origin.AI)
        except listings.StaleRevision as stale:
            if reconciled:
                out.conflicts.extend(pending)
                break
            reconciled, revision = True, stale.current.revision
            if AMENITIES in pending:  # only the facilities touched meanwhile are left alone
                now = stale.current.fields.get(AMENITIES) or {}
                mine = [code for code in nearby if now.get(code) != stored.get(code)]
                if mine:
                    out.conflicts.append(AMENITIES)
                    nearby = {c: s for c, s in nearby.items() if c not in mine}
                if nearby:
                    pending[AMENITIES] = _merged(stale.current, nearby)
                else:
                    del pending[AMENITIES]
            changed = {
                name
                for name in pending
                if name != AMENITIES and stale.current.fields.get(name) != listing.fields.get(name)
            }
            # city and locality are one choice: a change or a confirmation of either keeps both
            if any(
                stale.current.fields.get(n) != listing.fields.get(n)
                or stale.current.provenance.get(n) != listing.provenance.get(n)
                for n in _PLACE
            ):
                changed |= pending.keys() & set(_PLACE)
            for name in sorted(_with_partners(changed, pending)):
                out.conflicts.append(name)
                del pending[name]
        except listings.FieldsInvalid as invalid:
            # errors that name no proposed field refuse the whole write
            bad = (set(invalid.fields) & pending.keys()) or set(pending)
            for name in sorted(_with_partners(bad, pending)):
                out.rejected[name] = invalid.fields.get(name, "invalid")
                del pending[name]
        else:
            out.view = view
            for name in pending:
                if name == AMENITIES:
                    out.applied[name] = amenities_text(nearby)
                elif view.fields.get(name) != listing.fields.get(name):
                    out.applied[name] = _wire(name, view.fields.get(name))
            break
    return out
