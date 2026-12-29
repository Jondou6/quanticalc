"""The Calculators card home (Dec 18, chief for Jon: "The app looks so
user friendly"): one card per kind of work - an icon, a bold title and a
plain-English line - that opens the calculator. A search box filters the
cards. Plain Python: the desktop dialog draws these as buttons and the
web build (iPhone, iPad, Android) as cards, from this one list.

Each card opens the first of its `tabs` (the Calculators dialog's tab
titles); a card with more than one tab shows the others as quick
switches. "More" opens the calculators that are their own windows.
"""

import json

# (key, icon, title, subtitle, tab titles, extra search words)
CARDS = [
    # Dec 19 (Jon): a regular and a scientific calculator, first
    ("calc", "\U0001F9EE", "Calculator", "Basic, construction, feet-inch",
     ["Calculator"], "calculator basic scientific keypad math sin cos tan "
     "log square root percent exponent feet inches fractions tape measure "
     "construction rise run diagonal pitch hip valley jack board feet "
     "studs"),
    ("concrete", "\U0001F3D7\ufe0f", "Concrete", "Yards, trucks, bags, mix",
     ["Concrete"], "slab footing wall column pier steps ready-mix cement"),
    ("masonry", "\U0001F9F1", "Brick & Block", "Bricks, CMU, mortar, grout",
     ["Brick & Block"], "masonry cmu mortar grout brick block"),
    ("steel", "\U0001F529", "Steel & Rebar", "Rebar, plate and member weight",
     ["Steel & Rebar Weight", "Rebar", "Structural Steel"],
     "plate rebar bar beam weight tons lb"),
    ("plaster", "\U0001FAA3", "Plaster & Stucco", "Cement, sand, bags",
     ["Plaster & Stucco"], "stucco plaster render mortar cement sand"),
    ("tiles", "\U0001F532", "Tiles & Flooring",
     "Tiles, boxes, adhesive, waste", ["Tiles & Flooring"],
     "tile floor lvp laminate plank grout thinset boxes"),
    ("paint", "\U0001F3A8", "Paint", "Gallons, pails, primer", ["Paint"],
     "paint primer coats gallons"),
    ("drywall", "\u2B1C", "Drywall", "Boards, tape, mud, screws",
     ["Drywall"], "gypsum sheetrock board tape compound"),
    ("roofing", "\U0001F3E0", "Roofing", "Squares, bundles, underlayment",
     ["Roofing"], "roof shingles squares pitch"),
    ("earth", "\U0001F69A", "Earthwork & Haul",
     "Cut, fill, trench, trucks", ["Earthwork", "Haul"],
     "excavation dirt trench swell haul truck loads"),
    ("aggregate", "\U0001F6E3\ufe0f", "Aggregate / Asphalt",
     "Stone, base and asphalt tons", ["Aggregate / Asphalt"],
     "gravel stone base asphalt paving tons"),
    ("framing", "\U0001FAB5", "Framing & Lumber",
     "Studs, plates, joists, board feet", ["Framing & Lumber"],
     "wood lumber studs joists board feet plywood osb sheets"),
    ("structural", "\U0001F3DB\ufe0f", "Structural",
     "Beam, column, footing, metal studs",
     ["Beam / Header", "Column / Post", "Footing Size", "Metal Studs"],
     "beam header column post footing metal stud cfs"),
    ("mep", "\u26A1", "MEP", "Electrical, ductwork",
     ["Electrical", "Ductwork"], "wire voltage drop conduit duct hvac"),
    # Dec 23 (Jon): layout geometry
    ("stairs", "\U0001FA9C", "Stairs", "Risers, treads, stringers",
     ["Stairs"], "stair steps riser tread stringer rise run code"),
    ("triangle", "\U0001F4D0", "Triangles & Rafters",
     "Pitch, diagonal, rafter length", ["Right Triangle", "Rafter"],
     "right triangle pitch slope rafter diagonal hypotenuse square 3-4-5 "
     "ramp angle"),
    ("circle", "\u2B55", "Circles & Arcs", "Area, circumference, curves",
     ["Circles & Arcs"], "circle arc radius diameter circumference chord "
     "curve round"),
    ("outdoor", "\U0001F3E1", "Fence & Deck",
     "Posts, boards, joists, footings", ["Fence", "Deck"],
     "fence posts pickets privacy rails gate deck joists decking boards "
     "screws hangers footings ledger"),
    ("paving", "\U0001F17F\ufe0f", "Pavers & Parking",
     "Pavers, sealcoat, striping, crack fill", ["Pavers", "Parking Lot"],
     "pavers patio walkway base sand parking lot sealcoat seal coat "
     "striping stripes paint crack fill asphalt maintenance ada stalls"),
    ("siding", "\U0001F3E0", "Siding & Trim",
     "Squares, panels, J-channel, corners", ["Siding"],
     "siding vinyl fiber cement hardie lap squares j-channel starter strip "
     "corner posts gable exterior"),
    ("spacing", "\U0001F4CF", "Spacing & Balusters",
     "Even gaps, marks from zero", ["Spacing"],
     "baluster spindle picket slat spacing even gaps deck boards studs "
     "on center 4 inch sphere railing guard"),
    ("lumber", "\U0001FAB5", "Lumber & Cut List",
     "Board feet, cuts, boards to buy", ["Lumber & Cut List"],
     "lumber board feet cut list cutting plan stock lengths offcuts waste "
     "boards to buy kerf"),
    ("retaining", "\U0001F9F1", "Retaining Walls", "Block, CMU or concrete",
     ["Retaining Wall"], "retaining wall segmental block srw geogrid cmu "
     "concrete cantilever footing drainage stone landscape wall"),
    ("ramp", "\u267F", "Ramps (ADA)", "Runs, landings, handrails",
     ["Ramp (ADA)"], "ada ramp accessible wheelchair slope 1:12 landing "
     "handrail ibc 1012 accessibility"),
    ("egress", "\U0001F6AA", "Egress", "Occupant load, exits, widths",
     ["Egress"], "egress occupant load exits exit width travel distance "
     "means of egress ibc chapter 10 life safety fire"),
    ("convert", "\U0001F4CF", "Unit Converter",
     "Feet-inches, metric, volume, weight", ["Unit Converter"],
     "convert metric feet inches meters yards gallons kg"),
    ("more", "\U0001F9EE", "More",
     "Date & time, sheathing, traced grades", [],
     "date time days sheathing grades"),
]

# Line icons for the cards (Dec 18, Jon: "more modern and luxury, too
# cartoonish"): 24 x 24, one stroke weight, drawn in the card's accent
# colour - the same paths on the desktop (QtSvg) and the web (inline SVG).
ICONS = {
    'calc':
        '<rect x="5" y="2.5" width="14" height="19" rx="2.2"/><rect x="8" y="5.5" width="8" height="3" rx=".6"/><path d="M8.6 12h.01M12 12h.01M15.4 12h.01M8.6 15.2h.01M12 15.2h.01M8.6 18.4h.01M12 18.4h.01"/><path d="M15.4 15.2v3.2"/>',
    'concrete':
        '<path d="M3 15l9-5 9 5-9 5z"/><path d="M3 15v3l9 5 9-5v-3"/><path d="M12 20v3"/><path d="M8 7.5 12 5l4 2.5"/>',
    'masonry':
        '<rect x="3" y="5" width="18" height="14" rx="1"/><path d="M3 9.7h18M3 14.3h18M9 5v4.7M15 5v4.7M6 9.7v4.6M12 9.7v4.6M18 9.7v4.6M9 14.3V19M15 14.3V19"/>',
    'steel':
        '<path d="M5 4h14M5 20h14M12 4v16"/><path d="M8 4v1.5M16 4v1.5M8 20v-1.5M16 20v-1.5"/>',
    'plaster':
        '<path d="M4 15h11l3-3H7z"/><path d="M12 12V8a2 2 0 0 1 2-2h4"/><path d="M18 4v4"/><path d="M4 19h16"/>',
    'tiles':
        '<rect x="3" y="3" width="18" height="18" rx="1.5"/><path d="M3 9h18M3 15h18M9 3v18M15 3v18"/>',
    'paint':
        '<rect x="4" y="3" width="14" height="6" rx="1.5"/><path d="M18 6h2v5h-8v3"/><rect x="10.5" y="14" width="3" height="7" rx="1"/>',
    'drywall':
        '<path d="M5 3h9l5 3v15H10L5 18z"/><path d="M14 3v15H5M14 18l5 3"/>',
    'roofing':
        '<path d="M2 12 12 4l10 8"/><path d="M5 10v10h14V10"/><path d="M8 14h8M8 17h8"/>',
    'earth':
        '<path d="M2 17h12V9h4l3 4v4h-2"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/><path d="M2 9h9v4"/>',
    'aggregate':
        '<path d="M3 20 9 4h6l6 16"/><path d="M12 6v2M12 11v3M12 17v3"/>',
    'framing':
        '<path d="M3 4h18M3 20h18M6 4v16M10.5 4v16M15 4v16M19 4v16"/>',
    'structural':
        '<path d="M4 21h16M6 21V8M18 21V8M12 21V8"/><path d="M3 8l9-5 9 5z"/>',
    'mep':
        '<path d="M13 2 5 14h6l-1 8 8-12h-6z"/>',
    'stairs':
        '<path d="M3 20h4v-4h4v-4h4V8h4V4h2"/><path d="M3 20h18"/>',
    'triangle':
        '<path d="M4 20h16L4 6z"/><path d="M4 16h4v4"/>',
    'circle':
        '<circle cx="12" cy="12" r="8"/><path d="M12 12h8"/><circle cx="12" cy="12" r=".6"/>',
    'outdoor':
        '<path d="M4 20V8l2-3 2 3v12M10 20V8l2-3 2 3v12M16 20V8l2-3 2 3v12"/><path d="M3 11h18M3 16h18"/>',
    'paving':
        '<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M9 17V7h4a3 3 0 0 1 0 6H9"/>',
    'siding':
        '<path d="M3 11 12 4l9 7"/><path d="M5 10v10h14V10"/><path d="M5 13h14M5 16h14M5 19h14"/>',
    'spacing':
        '<path d="M3 5v14M21 5v14M7 7v10M11 7v10M15 7v10M19 7v10"/><path d="M3 12h2"/>',
    'lumber':
        '<rect x="3" y="7" width="18" height="10" rx="1"/><path d="M8 7v10M14 7v10"/><circle cx="18" cy="12" r="1.5"/>',
    'retaining':
        '<path d="M5 21V5h5v16M10 21h10M10 9l9 12"/><path d="M5 9h5M5 13h5M5 17h5"/>',
    'ramp':
        '<path d="M3 19h18L3 9z"/><circle cx="16" cy="7" r="2"/>',
    'egress':
        '<path d="M14 3h6v18h-6"/><path d="M4 12h10M10 8l4 4-4 4"/>',
    'convert':
        '<path d="M4 8h14l-3-3M20 16H6l3 3"/>',
    'more':
        '<circle cx="6" cy="6" r="1.6"/><circle cx="12" cy="6" r="1.6"/><circle cx="18" cy="6" r="1.6"/><circle cx="6" cy="12" r="1.6"/><circle cx="12" cy="12" r="1.6"/><circle cx="18" cy="12" r="1.6"/><path d="M5 18h14"/>',
}


def svg(key, color="currentColor", stroke=1.5):
    """A card's icon as a complete SVG document (currentColor: the web
    build colours it from the theme; the desktop passes the colour)."""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
            f'fill="none" stroke="{color}" stroke-width="{stroke}" '
            'stroke-linecap="round" stroke-linejoin="round">' +
            ICONS.get(key, ICONS["more"]) + '</svg>')


def cards(tab_titles):
    """The cards as dicts, each with the tab index it opens (`tab`, None
    for More) and the tab indexes it switches between (`tabs`)."""
    idx = {t.replace("&&", "&"): i for i, t in enumerate(tab_titles)}
    out = []
    for key, icon, title, sub, tabs, words in CARDS:
        ids = [idx[t] for t in tabs if t in idx]
        if tabs and not ids:
            continue
        out.append({"key": key, "icon": icon, "svg": svg(key),
                    "title": title,
                    "subtitle": sub, "tab": ids[0] if ids else None,
                    "tabs": ids, "words": words})
    return out


def matches(card, text):
    """Does the search text match this card? Every word must appear in
    its title, subtitle, calculators or search words."""
    hay = " ".join([card["title"], card["subtitle"], card["words"]]).lower()
    return all(w in hay for w in str(text or "").lower().split())


def card_for_tab(cards_, tab):
    """The card a tab belongs to (for its quick switches)."""
    return next((c for c in cards_ if tab in c["tabs"]), None)


# Recently used (Dec 23): the desktop puts the last cards opened first, kept
# through the host's settings store; the phones keep their own in the browser
RECENT_KEY = "calculators/recent"


def recent():
    from . import calcunits
    try:
        raw = calcunits._store[0](RECENT_KEY) if calcunits._store else None
        keys = json.loads(raw) if raw else []
        return [str(k) for k in keys][:8] if isinstance(keys, list) else []
    except Exception:                                     # noqa: BLE001
        return []


def remember_opened(key):
    from . import calcunits
    keys = [key] + [k for k in recent() if k != key]
    try:
        if calcunits._store:
            calcunits._store[1](RECENT_KEY, json.dumps(keys[:8]))
    except Exception:                                     # noqa: BLE001
        pass
    return keys[:8]


def recent_first(keys, last=None, n=4):
    """The card keys with up to n recently used ones moved to the front."""
    last = [k for k in (recent() if last is None else last) if k in keys][:n]
    return last + [k for k in keys if k not in last]
