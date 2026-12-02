"""Plain-English building blocks for the demo Listing descriptions: every Listing gets a
paragraph of five or six sentences assembled from these, so no two read the same."""

# What each kind of neighbourhood is like, by valuation tier; some names say more (OVERRIDES).
TIER_BLURBS = {
    "premium": (
        "The neighbourhood is one of the most sought after in the city, with wide roads, "
        "well kept parks and round the clock security.",
        "It sits in a prime, well planned part of Karachi where restaurants, clinics and "
        "supermarkets are a few minutes away.",
    ),
    "upper_mid": (
        "It is an established residential area with markets, schools, hospitals and public "
        "transport close by, and neighbours who have lived here for years.",
        "The area is well connected by main roads and has a good mix of shops, mosques, "
        "parks and schools within walking distance.",
    ),
    "mid": (
        "The locality is a busy, well settled part of the city with everyday shopping, "
        "schools and clinics nearby and easy access to the main roads.",
        "It is a lively neighbourhood with plenty of local markets and good transport links "
        "to the rest of Karachi.",
    ),
    "affordable": (
        "It is an affordable, developing area with local markets, schools and mosques "
        "nearby, popular with families who want more space for their budget.",
        "The area is growing steadily, with new shops and schools opening and regular "
        "public transport to the city centre.",
    ),
}
OVERRIDES = {
    "Clifton": "The beach promenade, cafes and shopping are close, and the sea breeze keeps "
    "the area pleasant through the year.",
    "Bath Island": "It is a quiet pocket next to Clifton with cafes, galleries and good schools "
    "within a short drive.",
    "Emaar Crescent Bay": "It is a seafront development with its own promenade, restaurants "
    "and security, and the buildings are managed to a high standard.",
    "Zamzama": "Boutiques, restaurants and offices are on the doorstep, and the street is busy "
    "and safe well into the evening.",
    "Bahria Town Karachi": "It is a gated community with its own mosque, parks, schools, "
    "medical centre and 24 hour security, and utilities are managed by the society.",
    "Precinct 1 Bahria": "It is inside the gated Bahria Town community, close to the main "
    "gate, with the society's parks, mosque and security all nearby.",
    "DHA City Karachi": "It is a planned gated city off the motorway with wide boulevards, "
    "underground utilities and a growing commercial centre.",
    "Naya Nazimabad": "It is a planned gated community with parks, a mosque, schools and "
    "managed security, built for families.",
    "Scheme 33": "It is a fast developing area close to the motorway and the new university "
    "campuses, with new schools and shops opening every year.",
    "Saddar": "It is the heart of the old city, with banks, offices, wholesale markets and "
    "public transport on every side.",
    "Tariq Road": "It is one of the busiest shopping streets in the city, with steady foot "
    "traffic from morning to night.",
    "SITE": "It is a long established industrial and trading area with good truck access and "
    "reliable power supply.",
    "Gulshan-e-Iqbal": "It is a central, well known neighbourhood with universities, markets, "
    "hospitals and parks within a few minutes.",
    "North Nazimabad": "It is a green, established residential block popular with families, "
    "with schools, clinics and the main market close by.",
    "Federal B Area": "It is a central, well connected area with a mix of apartment buildings, "
    "markets and schools.",
    "Bahadurabad": "Offices, clinics and restaurants line the nearby roads, and the main "
    "avenues make it easy to reach other parts of the city.",
    "PECHS": "It is an old, well planned society with tree lined streets, good schools and "
    "shops on every block.",
    "Gulistan-e-Jauhar": "It is a large, busy area with high rise apartments, shopping "
    "centres and universities close by.",
}

HOUSE_OPENERS = (
    "A {condition_word} {beds} bedroom house on a {size} plot in {locality}.",
    "This {beds} bedroom {storeys} house stands on {size} in {locality}.",
    "Offered here is a {condition_word} {size} house with {beds} bedrooms in {locality}.",
)
APARTMENT_OPENERS = (
    "A {condition_word} {beds} bedroom apartment of {size} on floor {floor} in {locality}.",
    "This {size} apartment in {locality} has {beds} bedrooms and sits on floor {floor} of a "
    "{building_floors} storey building.",
    "A {size}, {beds} bedroom flat in {locality}, on floor {floor} of {building_floors}.",
)
PLOT_OPENERS = (
    "A {size} {plot_kind} in {locality}, {plot_condition}.",
    "This {size} {plot_kind} in {locality} is {plot_condition}.",
)
FILE_OPENERS = (
    "An {file_status} for a {size} plot in {locality}, offered directly by the holder.",
    "A genuine {size} plot file in {locality} with {file_status} papers, ready to transfer.",
)
SHOP_OPENERS = (
    "A {size} shop in {locality} with {frontage} feet of frontage on a {road}.",
    "This {size} shop in {locality} sits on a {road} with a frontage of {frontage} feet.",
)
OFFICE_OPENERS = (
    "A {condition_word} {size} office on floor {floor} in {locality}.",
    "This {size} office space in {locality} is on floor {floor} of a {building_floors} storey "
    "building.",
)

HOUSE_INTERIOR = (
    "The ground floor has a {drawing} drawing room, a dining area and a {kitchens} kitchen, "
    "and the bedrooms are large with attached bathrooms.",
    "Inside there is a {drawing} drawing room, a TV lounge, {baths} bathrooms and a "
    "{kitchens} kitchen with cabinets and space for appliances.",
    "The layout is practical: a {drawing} drawing room and dining area on the ground floor, "
    "bedrooms with fitted wardrobes, and {baths} bathrooms in total.",
)
APARTMENT_INTERIOR = (
    "The living room opens onto {balcony}, the kitchen is {kitchen_note}, and the {baths} "
    "bathrooms are tiled to the ceiling.",
    "It has a bright lounge, {balcony}, {baths} bathrooms and a {kitchen_note} kitchen.",
    "Inside you get a spacious lounge, bedrooms with built in wardrobes, {baths} bathrooms "
    "and {balcony}.",
)
PLOT_FEATURES = (
    "The plot is {orientation}-facing{corner}, on a {road_width} foot road, and the "
    "boundary is {boundary}.",
    "It measures roughly {width} by {depth} feet{corner} and faces {orientation}, with a "
    "{road_width} foot road in front.",
)
COMMERCIAL_FEATURES = (
    "The ceiling is {ceiling} feet high, the electrical load is {load} kW{phase}, and the "
    "space suits {use}.",
    "It is set up for {use}, with a {ceiling} foot ceiling and a {load} kW power connection"
    "{phase}.",
)
SALE_TERMS = (
    "The title is a {document}{negotiable}, and possession is {possession}.",
    "Papers: {document}. The owner is {negotiable_word} on price and possession is {possession}.",
)
RENT_TERMS = (
    "The rent is for a minimum of {lease} months with a security deposit of two months{notice}"
    "; it is available {availability}.",
    "Available {availability} on a lease of at least {lease} months, with a two month "
    "security deposit{notice}.",
)
CLOSERS = (
    "Viewings can be arranged on weekdays and weekends; message the owner to book a time.",
    "Serious enquiries are welcome, and the owner will answer questions about the papers.",
    "Message to arrange a visit; photographs and details are as shown.",
)
