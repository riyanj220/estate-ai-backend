# ruff: noqa: E501
"""The 100 demo Listings as plain rows, in the shape `apps.listings.sample_data` builds Listings
from. Prices follow the invented locality rates of the price model, so estimates sit close."""

import random
from datetime import date, timedelta

from apps.governance.demo_data import accounts, words
from apps.valuation.data import localities as rates

COUNT = 100
SEED = 20261202
SQFT_PER = {"sqyd": 9, "marla": 272.25, "kanal": 5445, "sqft": 1}
# (purpose, subtype, how many)
MIX = (
    ("sale", "house", 24),
    ("rent", "house", 8),
    ("sale", "apartment", 20),
    ("rent", "apartment", 14),
    ("sale", "residential_plot", 12),
    ("sale", "commercial_plot", 4),
    ("sale", "plot_file", 4),
    ("sale", "shop", 3),
    ("rent", "shop", 4),
    ("sale", "office", 3),
    ("rent", "office", 4),
)
# Where each kind of Listing is found (names of the Karachi catalogue); unknown ones are skipped.
HOUSE_AREAS = (
    "DHA Phase 6, DHA Phase 5, DHA Phase 8, DHA Phase 7, DHA Phase 4, Clifton, Clifton Block 5, "
    "Bath Island, PECHS, Gulshan-e-Iqbal, North Nazimabad, Nazimabad, Gulistan-e-Jauhar, "
    "Bahadurabad, Askari 5, Askari 4, KDA Scheme 1, Naya Nazimabad, Bahria Town Karachi, "
    "Precinct 1 Bahria, Gulshan-e-Maymar, Malir Cantonment, Federal B Area, KAECHS, Memon Society"
).split(", ")
APARTMENT_AREAS = (
    "Clifton, Clifton Block 5, Bath Island, Zamzama, Emaar Crescent Bay, DHA Phase 2, "
    "DHA Phase 5, DHA Phase 6, DHA Phase 8, Gulshan-e-Iqbal, Bahadurabad, PECHS, "
    "Federal B Area, North Nazimabad, Gulistan-e-Jauhar, Scheme 33, Naya Nazimabad, "
    "Bahria Town Karachi, Tariq Road, Defence View, Block 13-D Gulshan, Saima Arabian Villas"
).split(", ")
PLOT_AREAS = (
    "Bahria Town Karachi, Precinct 1 Bahria, DHA City Karachi, Scheme 33, Naya Nazimabad, "
    "Gulshan-e-Maymar, Falcon Society, Saima Arabian Villas, KDA Scheme 33 Society, "
    "Gadap Town, Safoora Goth, DHA Phase 8, Malir Cantonment, Al-Hilal Society"
).split(", ")
COMMERCIAL_AREAS = (
    "Saddar, Tariq Road, Zamzama, Clifton, Bahadurabad, PECHS, Gulshan-e-Iqbal, SITE, "
    "DHA Phase 6, DHA Phase 5, Federal B Area, North Nazimabad, Gulistan-e-Jauhar, Sharfabad"
).split(", ")
# Amenities by kind (catalogue codes); a few are drawn, more in the premium tier.
ON_PROPERTY = (
    "electricity_backup", "broadband_internet", "waste_disposal", "double_glazed_windows",
    "central_air_conditioning", "central_heating", "elevator", "lobby", "intercom",
)  # fmt: skip
COMMUNITY = (
    "community_lawn", "swimming_pool", "community_gym", "daycare", "childrens_play_area",
    "bbq_area", "community_mosque", "medical_facility", "community_centre",
)  # fmt: skip
NEARBY = ("nearby_mosque", "nearby_park", "nearby_gym", "nearby_school", "nearby_hospital")
BUSINESS = (
    "conference_room", "business_centre", "atm_in_building", "elevator", "lobby",
    "broadband_internet", "electricity_backup",
)  # fmt: skip
HOUSE_SIZES = (("80", "sqyd"), ("120", "sqyd"), ("160", "sqyd"), ("200", "sqyd"), ("240", "sqyd"),
                ("300", "sqyd"), ("400", "sqyd"), ("500", "sqyd"), ("600", "sqyd"), ("1000", "sqyd"),
                ("5", "marla"), ("10", "marla"), ("1", "kanal"))  # fmt: skip
PLOT_SIZES = (("120", "sqyd"), ("200", "sqyd"), ("240", "sqyd"), ("400", "sqyd"), ("500", "sqyd"),
              ("5", "marla"), ("10", "marla"), ("1", "kanal"))  # fmt: skip
CONDITION_WORD = {
    "new": "brand new",
    "excellent": "well maintained",
    "good": "comfortable",
    "needs_renovation": "older, character",
}
AVAILABLE_ON = date(2026, 12, 15)
INDIVIDUAL_LOCALS = ("user1", "user2", "user3")


def _sqft(size: tuple) -> float:
    return float(size[0]) * SQFT_PER[size[1]]


def _round(value: float, rent: bool) -> str:
    step = (1000 if value < 100_000 else 5000) if rent else (250_000 if value < 5e7 else 1_000_000)
    return str(max(step, int(round(value / step)) * step))


def _size_label(size: tuple) -> str:
    value, unit = size
    if unit == "sqft":
        return f"{value} sq ft"
    name = {"sqyd": "sq yd", "marla": "marla", "kanal": "kanal"}[unit]
    return f"{value} {name}"


def _pick(rng, names, table, known):
    found = [n for n in names if n in known and n in table.base_rates]
    return rng.choice(found)


def _amenities(rng, tier: str, pools: tuple, high: int) -> tuple:
    take = rng.randint(2, high) + (1 if tier == "premium" else 0)
    chosen: list = []
    for pool in pools:
        chosen += rng.sample(pool, min(len(pool), max(1, take // len(pools))))
    return tuple(dict.fromkeys(chosen))


def _condition(year: int | None, rng) -> str:
    if year is None:
        return rng.choice(("new", "excellent", "good"))
    return "new" if year >= 2024 else "excellent" if year >= 2015 else "good" if year >= 2000 else (
        rng.choice(("good", "needs_renovation")))  # fmt: skip


def _owner(index: int, subtype: str) -> str:
    """Agencies hold the commercial and plot Listings and a share of the rest."""
    if subtype in ("shop", "office", "commercial_plot", "plot_file", "residential_plot"):
        return "user5" if index % 3 else "user4"
    return accounts.ACCOUNTS[index % 5][1]


def _terms(rng, extra: dict, rent: str | None, commercial: bool) -> dict:
    if rent is None:
        return extra
    month = int(rent)
    extra.update(
        security_deposit=str(month * 2),
        advance_rent=str(month),
        minimum_lease_months=rng.choice((11, 12, 12, 24)),
        notice_period_days=rng.choice((30, 60)),
        availability_date=str(AVAILABLE_ON + timedelta(days=rng.randint(0, 45))),
        utility_electricity_included=False,
        utility_gas_included=rng.random() < 0.3,
        utility_water_included=rng.random() < 0.6,
        utility_internet_included=rng.random() < 0.25,
    )
    if not commercial:
        extra.update(
            pets_allowed=rng.random() < 0.3,
            occupant_restrictions=rng.choice(("families_only", "no_restriction", "families_only")),
        )
    return extra


def _papers(rng, subtype: str) -> dict:
    document = {
        "house": ("sale_deed", "sale_deed", "transfer_letter"),
        "apartment": ("sale_deed", "transfer_letter", "sale_deed"),
        "residential_plot": ("allotment_letter", "sale_deed", "allotment_letter"),
        "commercial_plot": ("allotment_letter", "sale_deed"),
        "plot_file": ("allotment_letter", "transfer_letter"),
        "shop": ("sale_deed", "lease_deed"),
        "office": ("sale_deed", "lease_deed"),
    }[subtype]
    papers = {
        "title_document_type": rng.choice(document),
        "mortgage_declaration": rng.choice(("none", "none", "none", "mortgaged")),
        "possession_availability": rng.choice(
            ("available_now", "available_now", "within_one_month", "within_three_months")
        ),
    }
    if rng.random() < 0.6:
        papers["approval_information"] = rng.choice(
            ("Building plan approved by the authority", "Society approved layout",
             "Completion certificate available", "NOC from the society available")
        )  # fmt: skip
        papers["approval_reference_number"] = f"REF-{rng.randint(10000, 99999)}"
    return papers


def _words(rng, bank):
    return rng.choice(bank)


def _describe(rng, kind: str, ctx: dict) -> str:
    opener = {
        "house": words.HOUSE_OPENERS, "apartment": words.APARTMENT_OPENERS,
        "residential_plot": words.PLOT_OPENERS, "commercial_plot": words.PLOT_OPENERS,
        "plot_file": words.FILE_OPENERS, "shop": words.SHOP_OPENERS, "office": words.OFFICE_OPENERS,
    }[kind]  # fmt: skip
    parts = [_words(rng, opener)]
    if kind == "house":
        parts.append(_words(rng, words.HOUSE_INTERIOR))
    elif kind == "apartment":
        parts.append(_words(rng, words.APARTMENT_INTERIOR))
    elif kind in ("residential_plot", "commercial_plot", "plot_file"):
        parts.append(_words(rng, words.PLOT_FEATURES))
    else:
        parts.append(_words(rng, words.COMMERCIAL_FEATURES))
    parts.append(
        words.OVERRIDES.get(ctx["locality"]) or _words(rng, words.TIER_BLURBS[ctx["tier"]])
    )
    if ctx.get("extras_line"):
        parts.append(ctx["extras_line"])
    parts.append(_words(rng, words.RENT_TERMS if ctx["rent"] else words.SALE_TERMS))
    parts.append(_words(rng, words.CLOSERS))
    return " ".join(parts).format(**ctx)[:4900]


def _title(kind: str, ctx: dict) -> str:
    place, size = ctx["locality"], ctx["size"]
    verb = "for rent" if ctx["rent"] else "for sale"
    if kind in ("house", "apartment"):
        extra = f", {size}" if kind == "house" else ""
        text = f"{ctx['beds']} bedroom {kind} {verb} in {place}{extra}"
    elif kind == "shop":
        text = f"Shop {verb} in {place}, {size}"
    elif kind == "office":
        text = f"Office space {verb} in {place}, {size}"
    else:
        text = f"{size} {kind.replace('_', ' ')} {verb} in {place}"
    return text[:100]


def _base(rng, kind, rent, locality, size, index):
    table = rates.load()
    return {
        "locality": locality,
        "tier": table.tiers[locality],
        "size": _size_label(size),
        "rent": rent,
    }


def _value(rng, locality: str, sqft: float, factor: float) -> float:
    return rates.load().base_rates[locality] * sqft * factor * rng.uniform(0.9, 1.12)


def _house(rng, rent: bool, areas, known, index):
    locality = _pick(rng, areas, rates.load(), known)
    size = rng.choice(HOUSE_SIZES[: 8 if locality.startswith(("DHA", "Clifton")) else 11])
    sqft = _sqft(size)
    beds = (
        2 if sqft <= 1100 else 3 if sqft <= 2200 else 4 if sqft <= 4200 else rng.choice((5, 6, 7))
    )
    baths = beds + rng.choice((0, 0, 1))
    year = rng.randint(1992, 2025)
    condition = _condition(year, rng)
    floors = 1 if sqft <= 1100 else rng.choice((2, 2, 3))
    factor = {"new": 1.1, "excellent": 1.05, "good": 1.0, "needs_renovation": 0.8}[condition]
    value = _value(rng, locality, sqft, factor)
    price = _round(value * (0.0035 if rent else 1), rent)
    ctx = _base(rng, "house", rent, locality, size, index) | {
        "beds": beds, "baths": baths, "condition_word": CONDITION_WORD[condition],
        "storeys": {1: "single storey", 2: "double storey", 3: "triple storey"}[floors],
        "drawing": rng.choice(("large", "spacious", "separate")),
        "kitchens": rng.choice(("modern", "fitted", "spacious")),
    }  # fmt: skip
    extra = {
        "construction_year": year, "condition": condition, "total_floors": floors,
        "parking_spaces": rng.randint(1, 4 if sqft > 2000 else 2),
        "servant_quarters": rng.choice((0, 0, 1, 1, 2)) if sqft > 1800 else 0,
        "drawing_rooms": rng.choice((1, 1, 2)), "dining_rooms": 1, "tv_lounges": rng.choice((1, 1, 2)),
        "kitchens": rng.choice((1, 1, 2)), "store_rooms": rng.choice((0, 1)),
        "laundry_rooms": rng.choice((0, 1)), "powder_rooms": rng.choice((0, 1, 1)),
        "study_rooms": rng.choice((0, 0, 1)), "prayer_rooms": rng.choice((0, 0, 1)),
        "basement": sqft > 3000 and rng.random() < 0.3,
        "occupancy_status": "vacant" if rent else rng.choice(("vacant", "owner_occupied")),
        "furnishing": rng.choice(("unfurnished", "unfurnished", "semi_furnished", "furnished")),
        "construction_status": "completed", "price_negotiable": rng.random() < 0.6,
        "covered_area_sqft": str(int(sqft * rng.uniform(0.6, 0.9) * floors)),
    }  # fmt: skip
    if rent:
        extra.pop("occupancy_status")
        _terms(rng, extra, price, False)
    else:
        extra |= _papers(rng, "house")
    pools = (ON_PROPERTY[:7], COMMUNITY, NEARBY)
    return locality, size, price, beds, baths, extra, _amenities(rng, ctx["tier"], pools, 6), ctx


def _apartment(rng, rent: bool, known, index):
    locality = _pick(rng, APARTMENT_AREAS, rates.load(), known)
    sqft = rng.choice((550, 700, 850, 1000, 1200, 1450, 1700, 2100, 2600, 3200))
    size = (str(sqft), "sqft")
    beds = 1 if sqft <= 600 else 2 if sqft <= 1100 else 3 if sqft <= 2000 else 4
    baths = beds + rng.choice((0, 0, 1))
    building = rng.randint(4, 24)
    floor = rng.randint(1, building)
    year = rng.randint(2000, 2025)
    condition = _condition(year, rng)
    factor = {"new": 1.1, "excellent": 1.05, "good": 0.98, "needs_renovation": 0.8}[condition]
    value = _value(rng, locality, sqft, 0.95 * factor * (1 + floor / (building * 12)))
    price = _round(value * (0.0035 if rent else 1), rent)
    balcony = rng.random() < 0.8
    ctx = _base(rng, "apartment", rent, locality, size, index) | {
        "beds": beds, "baths": baths, "floor": floor, "building_floors": building,
        "condition_word": CONDITION_WORD[condition],
        "balcony": "a private balcony" if balcony else "a bright, windowed lounge",
        "kitchen_note": rng.choice(("fully fitted", "open plan", "modern and well lit")),
    }  # fmt: skip
    extra = {
        "construction_year": year, "condition": condition, "floor_number": floor,
        "building_floors": building, "lift": building > 4, "backup_electricity": rng.random() < 0.8,
        "building_security": True, "balcony_or_terrace": balcony,
        "building_lobby": building > 6, "intercom": rng.random() < 0.6,
        "parking_spaces": rng.choice((1, 1, 2)),
        "maintenance_charges": str(rng.choice((5000, 8000, 12000, 18000, 25000))),
        "furnishing": rng.choice(("unfurnished", "semi_furnished", "furnished")),
        "covered_area_sqft": str(int(sqft * 0.92)), "price_negotiable": rng.random() < 0.6,
    }  # fmt: skip
    if rent:
        _terms(rng, extra, price, False)
    else:
        extra |= _papers(rng, "apartment")
    pools = (ON_PROPERTY, COMMUNITY[:7], NEARBY)
    return locality, size, price, beds, baths, extra, _amenities(rng, ctx["tier"], pools, 7), ctx


def _plot(rng, subtype: str, known, index):
    locality = _pick(rng, PLOT_AREAS, rates.load(), known)
    size = rng.choice(PLOT_SIZES)
    sqft = _sqft(size)
    factor = {"residential_plot": 0.8, "commercial_plot": 1.4, "plot_file": 0.7}[subtype]
    price = _round(_value(rng, locality, sqft, factor), False)
    width = rng.choice((25, 30, 40, 50, 60))
    ready = subtype != "plot_file" and rng.random() < 0.6
    orientation = rng.choice(("north", "south", "east", "west", "north_east"))
    corner = rng.random() < 0.25
    boulevard = rng.random() < 0.2
    file_status = rng.choice(("open_file", "allocation_letter", "possession_letter"))
    ctx = _base(rng, subtype, False, locality, size, index) | {
        "plot_kind": "commercial plot" if subtype == "commercial_plot" else "residential plot",
        "plot_condition": "ready for possession" if ready else "with possession pending",
        "file_status": {"open_file": "open file", "allocation_letter": "allocation letter",
                        "possession_letter": "possession letter"}[file_status],
        "orientation": orientation.replace("_", "-"), "corner": " on a corner" if corner else "",
        "boundary": rng.choice(("fully walled", "marked with pillars", "walled on three sides")),
        "road_width": rng.choice((30, 40, 60, 80)), "width": width, "depth": int(sqft / width),
    }  # fmt: skip
    extra = {
        "electricity": True, "water": rng.random() < 0.8, "gas": rng.random() < 0.5,
        "sewerage": rng.random() < 0.8, "plot_width": str(width), "plot_depth": str(int(sqft / width)),
        "possession_status": "file_only" if subtype == "plot_file" else (
            "possession_ready" if ready else "possession_pending"),
        "corner_plot": corner, "road_width_ft": str(ctx["road_width"]),
        "balloting_status": "not_applicable",
        "development_status": rng.choice(("developed", "developed", "partially_developed")),
        "approval_authority": rng.choice(("kda", "private_society", "private_society", "none")),
        "park_facing": rng.random() < 0.25, "main_boulevard": boulevard,
        "boundary_wall": ready and rng.random() < 0.7, "orientation": orientation,
        "price_negotiable": rng.random() < 0.7,
    }  # fmt: skip
    if subtype == "plot_file":
        extra["plot_file_status"] = file_status
    if rng.random() < 0.4:
        down = int(int(price) * 0.3)
        monthly = _round((int(price) - down) * 1.1 / 36, True)
        extra |= {"payment_type": "cash_or_installments", "down_payment": str(down),
                  "total_installment_price": str(int(int(price) * 1.1)),
                  "monthly_installment": monthly, "remaining_installments": 36}  # fmt: skip
    extra |= _papers(rng, subtype)
    pools = (COMMUNITY, NEARBY)
    return locality, size, price, None, None, extra, _amenities(rng, ctx["tier"], pools, 5), ctx


def _commercial(rng, subtype: str, rent: bool, known, index):
    locality = _pick(rng, COMMERCIAL_AREAS, rates.load(), known)
    sqft = (
        rng.choice((300, 450, 600, 800))
        if subtype == "shop"
        else rng.choice((600, 900, 1500, 2400, 4000))
    )
    size = (str(sqft), "sqft")
    floor = 0 if subtype == "shop" else rng.randint(1, 12)
    building = max(floor, rng.randint(4, 14))
    factor = 1.6 if subtype == "shop" else 1.1
    value = _value(rng, locality, sqft, factor)
    price = _round(value * (0.006 if rent else 1), rent)
    use = rng.choice(("retail", "showroom", "restaurant", "clinic", "mixed")) if subtype == "shop" else (
        rng.choice(("office_work", "office_work", "clinic", "mixed")))  # fmt: skip
    road = rng.choice(("main_road", "main_road", "secondary_road"))
    frontage = rng.choice((12, 15, 18, 20, 25))
    condition = rng.choice(("new", "excellent", "good"))
    phase3 = rng.random() < 0.6
    ctx = _base(rng, subtype, rent, locality, size, index) | {
        "frontage": frontage, "road": road.replace("_", " "), "floor": floor,
        "building_floors": building, "condition_word": CONDITION_WORD[condition],
        "ceiling": rng.choice((10, 12, 14)), "load": rng.choice((5, 10, 15, 25)),
        "phase": " (three phase)" if phase3 else "",
        "use": {"retail": "a retail business", "showroom": "a showroom", "restaurant": "a restaurant or cafe",
                "clinic": "a clinic", "mixed": "mixed use", "office_work": "office work"}[use],
    }  # fmt: skip
    extra = {
        "condition": condition, "business_use": use, "road_access": road,
        "floor_number": floor, "building_floors": building, "building_security": True,
        "building_lobby": subtype == "office", "ceiling_height_ft": str(ctx["ceiling"]),
        "power_load_kw": str(ctx["load"]), "three_phase_electricity": phase3,
        "parking_spaces": rng.choice((0, 1, 2, 4)), "electricity": True, "water": True,
        "furnishing": rng.choice(("unfurnished", "semi_furnished")),
        "maintenance_charges": str(rng.choice((3000, 6000, 10000, 20000))),
        "price_negotiable": rng.random() < 0.6,
    }  # fmt: skip
    if subtype == "shop":
        extra["frontage_ft"] = str(frontage)
    else:
        extra |= {"lift": building > 4, "conference_rooms": rng.choice((0, 1, 2)),
                  "business_centre_facilities": rng.random() < 0.3}  # fmt: skip
    if rent:
        _terms(rng, extra, price, True)
    else:
        extra |= _papers(rng, subtype)
    return (
        locality,
        size,
        price,
        None,
        None,
        extra,
        _amenities(rng, ctx["tier"], (BUSINESS, NEARBY), 4),
        ctx,
    )


POSSESSION_WORDS = {
    "available_now": "available now",
    "within_one_month": "within a month",
    "within_three_months": "within three months",
    "after_three_months": "after three months",
}


def _terms_context(extra: dict) -> dict:
    """What the sale and rent sentences of a description say, from the Listing's own fields."""
    when = extra.get("availability_date")
    negotiable = bool(extra.get("price_negotiable"))
    return {
        "lease": extra.get("minimum_lease_months", 12),
        "notice": f" and {extra['notice_period_days']} days notice"
        if "notice_period_days" in extra
        else "",
        "availability": f"from {date.fromisoformat(when):%d %B %Y}" if when else "now",
        "document": str(extra.get("title_document_type", "sale_deed")).replace("_", " "),
        "negotiable": " and the price is negotiable" if negotiable else "",
        "negotiable_word": "open to reasonable offers" if negotiable else "firm",
        "possession": POSSESSION_WORDS.get(extra.get("possession_availability"), "available now"),
    }


def _features(extra: dict, amenities: tuple) -> str:
    names = [code.replace("_", " ") for code in amenities]
    if extra.get("parking_spaces"):
        names.append(
            f"parking for {extra['parking_spaces']} car{'s' if extra['parking_spaces'] > 1 else ''}"
        )
    if extra.get("servant_quarters"):
        names.append("servant quarters")
    if extra.get("backup_electricity"):
        names.append("backup electricity")
    if not names:
        return ""
    return (
        "Features include "
        + ", ".join(names[:-1])
        + (" and " if len(names) > 1 else "")
        + names[-1]
        + "."
    )


def build_rows(known: set[str], count: int = COUNT) -> list[dict]:
    """The demo rows (the first `count`); `known` names the localities the catalogue has."""
    rng = random.Random(SEED)  # noqa: S311 - sample data, not a secret
    plan = [(purpose, subtype) for purpose, subtype, number in MIX for _ in range(number)]
    rng.shuffle(plan)
    rows, titles = [], set()
    for index, (purpose, subtype) in enumerate(plan[:count]):
        rent = purpose == "rent"
        if subtype == "house":
            made = _house(rng, rent, HOUSE_AREAS, known, index)
        elif subtype == "apartment":
            made = _apartment(rng, rent, known, index)
        elif subtype in ("residential_plot", "commercial_plot", "plot_file"):
            made = _plot(rng, subtype, known, index)
        else:
            made = _commercial(rng, subtype, rent, known, index)
        locality, size, price, beds, baths, extra, amenities, ctx = made
        if beds is not None:
            ctx = ctx | {"beds": beds, "baths": baths}
        ctx = ctx | _terms_context(extra) | {"extras_line": _features(extra, amenities)}
        title = _title(subtype, ctx)
        if title in titles:
            title = f"{title[:90]} (ref {index + 1})"
        titles.add(title)
        category = {"residential_plot": "plot", "commercial_plot": "plot", "plot_file": "plot",
                    "shop": "commercial", "office": "commercial"}.get(subtype, subtype)  # fmt: skip
        row = {
            "owner": _owner(index, subtype), "kind": (purpose, category, subtype), "title": title,
            "text": _describe(rng, subtype, ctx), "locality": locality,
            "price": (price, "rental_period" if rent else "total"),
            "area": size if len(size) == 2 and size[1] != "marla" else (*size, "272.25"),
            "extra": extra, "amenities": amenities,
        }  # fmt: skip
        if rent:
            row["period"] = "month"
        if beds is not None:
            row["rooms"] = (beds, baths)
        if rng.random() < 0.15 and subtype in ("house", "apartment"):
            row["tour"] = f"tour-{index + 1}"
        if locality.startswith(("DHA", "Bahria", "Askari")):
            row["society"] = locality if not locality.startswith("DHA Phase") else "DHA"
        rows.append(row)
    return rows
