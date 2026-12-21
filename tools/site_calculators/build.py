"""Build the free calculator pages for quantisheet.com/tools/.

    python3 -I tools/site_calculators/build.py SITE_DIR OUT_DIR

SITE_DIR holds the current quantisheet.com marketing pages (the Dec 21
marketing-seo build: its guide pages give the header and footer, and its
sitemap.xml is extended). OUT_DIR gets:

  tools/index.html                  the list of calculators
  tools/<slug>/index.html           one page per calculator
  tools/calc.js, ui.js, tools.css   the math, the forms, the styles
  sitemap.xml                       SITE_DIR's, plus the six /tools/ pages
  *.html                            SITE_DIR's pages with a calculators row
                                    added to the footer

The math in calc.js is QuantiCalc's (quanticalc.engine) ported to
JavaScript; the tables are written in here from the engine itself, and the
worked examples on each page are computed by the engine, so a change to the
engine reaches the pages on the next build. tests/test_site_calculators.py
checks calc.js against the engine.

The site's security policy allows only scripts and styles served from
quantisheet.com, with nothing inline, so every page links its CSS and JS.
"""
import html
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from quanticalc.engine import calculators as calc  # noqa: E402
from quanticalc.engine import mepcalc, sitecalc, tradecalc  # noqa: E402

TODAY = "2026-12-21"
BASE = "https://quantisheet.com"
V = "20261221a"                     # cache-buster on the tools' CSS and JS
APP = "https://quantisheet.com/app/"
CTA_LINE = "Need to measure this right off your PDF? Open it free in QuantiSheet"

# paper inches per real foot
SCALES = [
    ("Architectural", [
        ('1/16" = 1\'-0"', 1 / 16), ('3/32" = 1\'-0"', 3 / 32), ('1/8" = 1\'-0"', 1 / 8),
        ('3/16" = 1\'-0"', 3 / 16), ('1/4" = 1\'-0"', 1 / 4), ('3/8" = 1\'-0"', 3 / 8),
        ('1/2" = 1\'-0"', 1 / 2), ('3/4" = 1\'-0"', 3 / 4), ('1" = 1\'-0"', 1.0),
        ('1-1/2" = 1\'-0"', 1.5), ('3" = 1\'-0"', 3.0)]),
    ("Engineering", [
        ('1" = 10\'', 1 / 10), ('1" = 20\'', 1 / 20), ('1" = 30\'', 1 / 30),
        ('1" = 40\'', 1 / 40), ('1" = 50\'', 1 / 50), ('1" = 60\'', 1 / 60),
        ('1" = 100\'', 1 / 100)]),
    ("Metric", [
        ("1:20", 12 / 20), ("1:50", 12 / 50), ("1:100", 12 / 100),
        ("1:200", 12 / 200), ("1:500", 12 / 500)]),
]
PAPER = [
    ("ARCH D (24 × 36)", "24x36"), ("ARCH E (36 × 48)", "36x48"),
    ("ARCH E1 (30 × 42)", "30x42"), ("ARCH C (18 × 24)", "18x24"),
    ("ARCH B (12 × 18)", "12x18"), ("ANSI D (22 × 34)", "22x34"),
    ("ANSI E (34 × 44)", "34x44"), ("ANSI C (17 × 22)", "17x22"),
    ("Tabloid / ANSI B (11 × 17)", "11x17"), ("Letter (8.5 × 11)", "8.5x11"),
    ("Legal (8.5 × 14)", "8.5x14"), ("ISO A0 (33.1 × 46.8)", "33.11x46.81"),
    ("ISO A1 (23.4 × 33.1)", "23.39x33.11"), ("ISO A3 (11.7 × 16.5)", "11.69x16.54"),
]

TABLES = {
    "CY": calc.CY, "TRUCK_CY": calc.TRUCK_CY,
    "BAGS": {str(k): v for k, v in tradecalc.BAGS.items()},
    "BOARD_SF": sitecalc.BOARD_SF,
    "TAPE_LF_PER_1000": sitecalc.TAPE_LF_PER_1000,
    "COMPOUND_LB_PER_1000": sitecalc.COMPOUND_LB_PER_1000,
    "SCREWS_PER_1000": sitecalc.SCREWS_PER_1000,
    "THHN_AREA": mepcalc.THHN_AREA,
    "TRADE_SIZES": list(mepcalc.TRADE_SIZES),
    "CONDUIT_AREA": mepcalc.CONDUIT_AREA,
    "SCALES": [[label, v] for _, group in SCALES for label, v in group],
}


def calc_js():
    with open(os.path.join(HERE, "calc.js"), encoding="utf-8") as f:
        src = f.read()
    tables = json.dumps(TABLES, separators=(",", ":"), ensure_ascii=False)
    out, n = re.subn(r"/\*TABLES\*/.*?/\*END\*/", lambda m: tables, src, flags=re.S)
    assert n == 1, "calc.js lost its /*TABLES*/ marker"
    return out


def e(s):
    return html.escape(s, quote=True)


def n2(x, d=2):
    return f"{x:,.{d}f}".rstrip("0").rstrip(".") if d else f"{x:,.0f}"


# ------------------------------------------------------------ the pages

TOOLS = [
    ("concrete-yardage", "Concrete calculator",
     "Cubic yards for slabs, footings, walls, columns and steps, with waste, the order to the quarter yard, trucks and bags."),
    ("drywall-sheets", "Drywall calculator",
     "Sheets of drywall for a room or a whole job, with tape, joint compound and screws."),
    ("conduit-fill", "Conduit fill calculator",
     "How full EMT, PVC or rigid conduit is, or the smallest size that holds your wires, from NEC Chapter 9."),
    ("markup-margin", "Markup and margin calculator",
     "Selling price from cost and markup or margin, and the difference between the two."),
    ("pdf-scale-checker", "PDF scale checker",
     "Check whether a plan sheet is at scale, half size or shrunk to fit, from a known dimension or the PDF's page size."),
]


def field(name, label, value="", unit="", mode="decimal", when=None, hint=None):
    w = f' data-when="{when}"' if when else ""
    lab = f"{label} ({unit})" if unit else label
    h = f' placeholder="{e(hint)}"' if hint else ""
    return (f'<div class="field"{w}><label for="f-{name}">{e(lab)}</label>'
            f'<input type="text" inputmode="{mode}" id="f-{name}" name="{name}" value="{e(str(value))}"{h} autocomplete="off"></div>')


def seg(name, legend, options, checked):
    items = "".join(
        f'<label><input type="radio" name="{name}" value="{v}"{" checked" if v == checked else ""}><span>{e(t)}</span></label>'
        for v, t in options)
    return f'<fieldset><legend>{e(legend)}</legend><div class="seg">{items}</div></fieldset>'


def select(name, label, options, selected=None, when=None):
    w = f' data-when="{when}"' if when else ""
    opts = "".join(f'<option value="{e(str(v))}"{" selected" if v == selected else ""}>{e(t)}</option>'
                   for v, t in options)
    return (f'<div class="field"{w}><label for="f-{name}">{e(label)}</label>'
            f'<select id="f-{name}" name="{name}">{opts}</select></div>')


def results(inner):
    return (f'<div class="calc-results" aria-live="polite"><p class="calc-error" hidden></p>{inner}'
            '</div>')


# ---- concrete
def concrete_page():
    ex = calc.concrete("slab", length=20, width=20, thick_in=4, waste_pct=5)
    bags = tradecalc.concrete_bags(ex["cf"] * 1.05, 80)
    ft = ex["cf"]
    form = (
        seg("shape", "What are you pouring?", [("slab", "Slab"), ("footing", "Footing"), ("wall", "Wall"),
                                              ("column", "Round column"), ("pier", "Square pier"), ("steps", "Steps")], "slab")
        + '<fieldset><legend>Size</legend><div class="fields">'
        + field("length", "Length", 20, "ft", when="shape:slab footing wall")
        + field("width", "Width", 20, "ft", when="shape:slab steps")
        + field("height", "Height", 8, "ft", when="shape:wall column pier")
        + field("thick_in", "Thickness", 4, "in", when="shape:slab wall")
        + field("width_in", "Width", 24, "in", when="shape:footing")
        + field("depth_in", "Depth", 12, "in", when="shape:footing")
        + field("dia_in", "Diameter", 12, "in", when="shape:column")
        + field("side_in", "Side", 16, "in", when="shape:pier")
        + field("rise_in", "Rise per step", 7, "in", when="shape:steps")
        + field("run_in", "Run (tread)", 11, "in", when="shape:steps")
        + field("count", "Number of steps", 3, mode="numeric", when="shape:steps")
        + '</div></fieldset><fieldset><legend>Order</legend><div class="fields">'
        + field("qty", "How many alike", 1, mode="numeric")
        + field("waste_pct", "Waste", 5, "%")
        + select("bag", "Bag size, small jobs", [("80", "80 lb bags"), ("60", "60 lb bags"), ("40", "40 lb bags")], "80")
        + "</div></fieldset>")
    res = results(
        '<p class="big-label">Order from the ready-mix plant</p>'
        '<p class="big"><span data-out="order">0</span> <small>cubic yards</small></p>'
        "<dl><dt>Exact volume</dt><dd><span data-out=\"cy\"></span> yd³</dd>"
        "<dt>With waste</dt><dd><span data-out=\"cyw\"></span> yd³</dd>"
        "<dt>Cubic feet (no waste)</dt><dd><span data-out=\"cf\"></span> ft³</dd>"
        "<dt>Metric, with waste</dt><dd><span data-out=\"m3\"></span> m³</dd>"
        "<dt>Trucks at 10 yd³</dt><dd data-out=\"trucks\"></dd>"
        "<dt>Or premix bags</dt><dd><span data-out=\"bags\"></span> × <span data-out=\"bag\"></span> lb</dd></dl>"
        '<p class="calc-note">The order rounds up to the next quarter yard. Bags use 0.60 ft³ per 80 lb, 0.45 per 60 lb and 0.30 per 40 lb.</p>')
    body = f"""
      <h2>How the concrete calculator works</h2>
      <p>Volume is length times width times thickness, with the thickness turned from inches to feet. Divide cubic feet by 27 to get cubic yards, add waste, then round up to the quarter yard, because that is how ready-mix plants take orders.</p>
      <p class="formula">Cubic yards = length (ft) × width (ft) × thickness (in) ÷ 12 ÷ 27</p>
      <p>A footing uses its width and depth in inches. A round column is π × radius² × height. Steps are figured as a solid flight: the first step is one riser tall, the second is two, and so on.</p>
      <h2>Example: a 20 × 20 ft slab, 4 inches thick</h2>
      <p>20 × 20 × 4 ÷ 12 = {n2(ft)} cubic feet, or {n2(ex['cy'])} cubic yards. With 5% waste that is {n2(ex['cy_with_waste'])} yards, so you order <strong>{n2(ex['order_cy'])} cubic yards</strong>, one truck. In 80 lb bags it would be {bags['bags']} bags, which is why slabs this size get a truck.</p>
      <h2>How much waste to add</h2>
      <p>5% covers a flat, formed slab on a good subgrade. Go to 8 or 10% when the base is uneven, the forms bow, or the pour is a long way from the truck. Running short costs more than a little extra.</p>"""
    faq = [
        ("How many yards of concrete do I need for a 10 × 10 slab?",
         f"At 4 inches thick, a 10 × 10 slab is {n2(calc.concrete('slab', length=10, width=10, thick_in=4, waste_pct=0)['cy'])} cubic yards before waste. With 5% waste, order {n2(calc.concrete('slab', length=10, width=10, thick_in=4)['order_cy'])} yards."),
        ("How many 80 lb bags of concrete make a yard?",
         f"About {tradecalc.concrete_bags(27, 80)['bags']}. An 80 lb bag makes about 0.60 cubic feet, and a cubic yard is 27 cubic feet."),
        ("Does the calculator add waste?",
         "Yes. It starts at 5% and you can change it. The order line rounds up to the next quarter yard."),
        ("Can I take these quantities off a PDF plan?",
         "Yes. Open the plan free in QuantiSheet at quantisheet.com/app/, set the scale, and trace the slab or footing. QuantiSheet works out the area and volume for you."),
    ]
    return dict(
        slug="concrete-yardage", calc="concrete",
        title="Concrete Calculator: Cubic Yards for Slabs, Footings & Walls (Free)",
        desc="Free concrete calculator. Cubic yards for slabs, footings, walls, columns and steps, with waste, the order to the quarter yard, trucks and 80 lb bags. No sign-up.",
        kicker="Free concrete calculator", h1="Concrete Calculator: How Many Yards Do I Need?",
        lede="Type the size of the slab, footing, wall, column or steps. You get cubic yards with waste, what to order, trucks and bags.",
        form=form, results=res, body=body, faq=faq)


# ---- drywall
def drywall_page():
    walls = 2 * (12 + 14) * 8
    ex = sitecalc.drywall(wall_sf=walls, ceiling_sf=12 * 14, openings_sf=21 + 2 * 15)
    form = (
        seg("mode", "How do you want to measure?", [("room", "By room size"), ("area", "By square feet")], "room")
        + '<fieldset data-when="mode:room"><legend>Room</legend><div class="fields">'
        + field("room_l", "Length", 14, "ft") + field("room_w", "Width", 12, "ft")
        + field("room_h", "Wall height", 8, "ft")
        + field("doors", "Doors", 1, mode="numeric") + field("windows", "Windows", 2, mode="numeric")
        + '</div><label class="check"><input type="checkbox" name="ceiling" checked> Include the ceiling</label>'
        '<p class="calc-note">Openings count 21 ft² per door (3 × 7) and 15 ft² per window (3 × 5).</p></fieldset>'
        + '<fieldset data-when="mode:area"><legend>Areas</legend><div class="fields">'
        + field("wall_sf", "Wall area", 1200, "ft²") + field("ceiling_sf", "Ceiling area", 400, "ft²")
        + field("openings_sf", "Openings to take out", 100, "ft²")
        + "</div></fieldset>"
        + '<fieldset><legend>Board</legend><div class="fields">'
        + select("board", "Sheet size", [(k, k.replace(" x ", " × ") + " ft") for k in sitecalc.BOARD_SF], "4 x 8")
        + select("layers", "Layers", [("1", "1 layer"), ("2", "2 layers")], "1")
        + field("waste_pct", "Waste", 10, "%")
        + "</div></fieldset>")
    res = results(
        '<p class="big-label">Drywall to buy</p>'
        '<p class="big"><span data-out="boards">0</span> <small>sheets of <span data-out="board"></span></small></p>'
        "<dl><dt>Area to hang</dt><dd><span data-out=\"face\"></span> ft²</dd>"
        "<dt>Board area, all layers</dt><dd><span data-out=\"net\"></span> ft²</dd>"
        "<dt>Joint tape</dt><dd><span data-out=\"tape\"></span> ft</dd>"
        "<dt>Joint compound</dt><dd><span data-out=\"mud\"></span> lb</dd>"
        "<dt>Screws</dt><dd data-out=\"screws\"></dd></dl>"
        f'<p class="calc-note">Tape, compound and screws use {n2(sitecalc.TAPE_LF_PER_1000, 0)} ft, {n2(sitecalc.COMPOUND_LB_PER_1000, 0)} lb and {n2(sitecalc.SCREWS_PER_1000, 0)} screws per 1,000 ft². Only the face layer is taped. Check your supplier\'s numbers.</p>')
    body = f"""
      <h2>How the drywall calculator works</h2>
      <p>Add up the wall area and the ceiling, take out the doors and windows, and divide by the area of one sheet. A 4 × 8 sheet covers 32 ft², a 4 × 10 covers 40 and a 4 × 12 covers 48. Then add waste and round up to whole sheets.</p>
      <p class="formula">Sheets = (walls + ceiling − openings) × layers × (1 + waste) ÷ sheet area</p>
      <h2>Example: a 12 × 14 ft room with 8 ft walls</h2>
      <p>The walls are 2 × (12 + 14) × 8 = {walls} ft² and the ceiling is 168 ft². Take out one door and two windows (51 ft²) and you hang {n2(ex['face_sf'], 0)} ft². With 10% waste that is <strong>{ex['boards']} sheets of 4 × 8</strong>, about {n2(ex['tape_lf'], 0)} ft of tape, {n2(ex['compound_lb'], 0)} lb of compound and {ex['screws']} screws.</p>
      <h2>Which sheet size to buy</h2>
      <p>Longer sheets mean fewer butt joints to tape, so 4 × 12 is faster to finish on long walls and ceilings if you have the help to lift it. Use 4 × 8 where the stairs or halls are tight. Waste runs 10% for plain rooms and 15% for lots of corners, soffits and small pieces.</p>"""
    faq = [
        ("How many sheets of drywall do I need for a 12 × 12 room?",
         f"With 8 ft walls and the ceiling, about {sitecalc.drywall(wall_sf=2 * 24 * 8, ceiling_sf=144)['boards']} sheets of 4 × 8 with 10% waste, before taking out doors and windows."),
        ("How much area does a sheet of drywall cover?",
         "A 4 × 8 sheet covers 32 square feet, a 4 × 10 covers 40 and a 4 × 12 covers 48."),
        ("Does it figure tape and mud?",
         "Yes. It lists joint tape in feet, joint compound in pounds and screws, from rates per 1,000 square feet you can check against your supplier."),
        ("Can I measure the walls off a PDF plan?",
         "Yes. Open the plan free in QuantiSheet at quantisheet.com/app/, set the scale, and trace the walls. QuantiSheet gives you the lengths and areas to type in here."),
    ]
    return dict(
        slug="drywall-sheets", calc="drywall",
        title="Drywall Calculator: How Many Sheets Do I Need? (Free)",
        desc="Free drywall calculator. Sheets of 4×8, 4×10 or 4×12 drywall for a room or a whole job, less doors and windows, with tape, joint compound and screws. No sign-up.",
        kicker="Free drywall calculator", h1="Drywall Calculator: How Many Sheets Do I Need?",
        lede="Type the room size or the square feet. You get sheets of drywall with waste, plus tape, joint compound and screws.",
        form=form, results=res, body=body, faq=faq)


# ---- conduit fill
def conduit_page():
    ex = mepcalc.conduit_fill("EMT", [("10", 9)])
    ex2 = mepcalc.conduit_fill("EMT", [("10", 9)], "1/2")
    sizes = [(s, f"{s} kcmil" if s.isdigit() and int(s) >= 250 else f"{s} AWG" if "/" in s else f"#{s} AWG")
             for s in mepcalc.SIZES]
    opts = "".join(f'<option value="{v}"{" selected" if v == "12" else ""}>{t}</option>' for v, t in sizes)
    row = ('<div class="wire-row">'
           f'<label class="field"><span>Wire size</span><select>{opts}</select></label>'
           '<label class="field"><span>How many</span><input type="text" inputmode="numeric" value="4" autocomplete="off"></label>'
           '<button type="button" class="btn-ghost btn-x" data-remove-wire aria-label="Remove this wire size">×</button></div>')
    form = (
        '<fieldset><legend>Conduit</legend><div class="fields">'
        + select("kind", "Type", [(k, k) for k in mepcalc.CONDUIT_AREA], "EMT")
        + select("trade", "Trade size", [("", "Find the smallest that fits")] + [(t, t + "\u2033") for t in mepcalc.TRADE_SIZES], "")
        + "</div></fieldset>"
        '<fieldset><legend>Wires (THHN / THWN-2)</legend><div class="wire-rows">' + row + "</div>"
        '<button type="button" class="btn-ghost add-row" data-add-wire>+ Add another wire size</button></fieldset>')
    res = results(
        '<p class="big-label" data-out="head">Smallest conduit that fits</p>'
        '<p class="big" data-out="big"></p>'
        '<p class="verdict" data-out="verdict"></p>'
        "<dl><dt>Trade size</dt><dd data-out=\"size\"></dd>"
        "<dt>Fill</dt><dd data-out=\"pct\"></dd>"
        "<dt>NEC limit for <span data-out=\"count\"></span> wires</dt><dd data-out=\"limit\"></dd>"
        "<dt>Wire area</dt><dd><span data-out=\"wire_area\"></span> in²</dd>"
        "<dt>Conduit area</dt><dd><span data-out=\"conduit_area\"></span> in²</dd></dl>"
        '<p class="calc-note">Areas from NEC 2023 Chapter 9, Tables 4 and 5. Fill limits from Table 1: 53% for one wire, 31% for two, 40% for three or more. For estimating; the engineer of record and the local inspector decide.</p>')
    body = f"""
      <h2>How conduit fill is figured</h2>
      <p>Add up the cross-section area of every wire from NEC Chapter 9 Table 5, then divide by the conduit's inside area from Table 4. Chapter 9 Table 1 sets the limit: 53% for one wire, 31% for two and 40% for three or more.</p>
      <p class="formula">Fill % = total wire area ÷ conduit area × 100</p>
      <h2>Example: nine #10 THHN in EMT</h2>
      <p>Nine #10 THHN wires take 9 × 0.0211 = {n2(ex['wire_area'], 4)} in². In 1/2″ EMT that is {n2(ex2['pct'], 1)}% full, over the 40% limit. In {ex['trade_size']}″ EMT it is {n2(ex['pct'], 1)}%, so <strong>{ex['trade_size']}″ EMT</strong> is the smallest that works.</p>
      <h2>What this does not cover</h2>
      <p>The calculator uses THHN / THWN-2 wire areas, which is what most branch circuits and feeders are pulled in. Other insulation types, bare grounds, nipples under 24 inches (60% fill) and derating for more than three current-carrying conductors are separate rules. Count the equipment ground as a wire.</p>"""
    faq = [
        ("How many #12 wires fit in 1/2 inch EMT?",
         f"{max(n for n in range(1, 40) if mepcalc.conduit_fill('EMT', [('12', n)], '1/2')['ok'])} #12 THHN wires fit in 1/2 inch EMT at the 40% fill limit."),
        ("What is the 40% conduit fill rule?",
         "NEC Chapter 9 Table 1 limits conduit with three or more wires to 40% of its inside area. One wire may fill 53% and two wires 31%."),
        ("Does it work for PVC and rigid conduit?",
         "Yes. Pick EMT, PVC Schedule 40 or rigid (RMC). Each uses its own inside areas from NEC Chapter 9 Table 4."),
        ("Can I measure conduit runs off a PDF plan?",
         "Yes. Open the electrical plan free in QuantiSheet at quantisheet.com/app/, set the scale, and trace the runs to get the lengths."),
    ]
    return dict(
        slug="conduit-fill", calc="conduit",
        title="Conduit Fill Calculator for EMT, PVC & Rigid (NEC Chapter 9) — Free",
        desc="Free conduit fill calculator. How full EMT, PVC Schedule 40 or rigid conduit is, or the smallest trade size for your THHN wires, using NEC 2023 Chapter 9 Tables 1, 4 and 5.",
        kicker="Free conduit fill calculator", h1="Conduit Fill Calculator (NEC Chapter 9)",
        lede="Add your wires and pick the conduit. You get the smallest trade size that holds them, or how full a given size is against the NEC limit.",
        form=form, results=res, body=body, faq=faq)


# ---- markup / margin
def margin_page():
    rows = "".join(f"<tr><td>{m}%</td><td>{m / (100 + m) * 100:.1f}%</td><td>{1 + m / 100:.2f}</td></tr>"
                   for m in (10, 15, 20, 25, 30, 35, 40, 50, 75, 100))
    form = (
        '<fieldset><legend>Cost</legend><div class="fields">'
        + field("cost", "Your cost", 10000, "$") + "</div></fieldset>"
        + seg("mode", "What do you know?", [("markup", "Markup %"), ("margin", "Margin %"), ("price", "Selling price")], "markup")
        + '<div class="fields">'
        + field("value", "Markup, margin or price", 25, hint="25")
        + "</div>")
    res = results(
        '<p class="big-label">Selling price</p>'
        '<p class="big" data-out="price">$0</p>'
        "<dl><dt>Gross profit</dt><dd data-out=\"profit\"></dd>"
        "<dt>Markup (on cost)</dt><dd data-out=\"markup\"></dd>"
        "<dt>Margin (on price)</dt><dd data-out=\"margin\"></dd></dl>"
        '<p class="calc-note">Markup is profit divided by cost. Margin is profit divided by the selling price. The same dollars are always a smaller margin than markup.</p>')
    body = f"""
      <h2>Markup vs margin</h2>
      <p>Both start from the same profit, the selling price minus your cost. Markup divides it by the cost; margin divides it by the price. A contractor who wants a 25% margin and adds 25% to cost comes up short: a 25% markup is only a 20% margin.</p>
      <p class="formula">Markup = profit ÷ cost &nbsp;·&nbsp; Margin = profit ÷ price<br>Price from margin = cost ÷ (1 − margin)</p>
      <h2>Example: $10,000 of cost</h2>
      <p>With a 25% markup the price is $12,500, the profit is $2,500 and the margin is 20%. To earn a 25% margin on the same job, the price is $10,000 ÷ 0.75 = <strong>$13,333.33</strong>, a 33.3% markup.</p>
      <h2>Markup to margin chart</h2>
      <div class="table-wrap"><table class="conv"><thead><tr><th>Markup</th><th>Margin</th><th>Multiply cost by</th></tr></thead><tbody>{rows}</tbody></table></div>
      <p>Overhead comes out of the margin before any of it is profit, so set the margin you need to cover overhead first, then convert it to a markup for your estimate.</p>"""
    faq = [
        ("What margin is a 20% markup?",
         "A 20% markup is a 16.7% margin. Margin = markup ÷ (1 + markup)."),
        ("What markup do I need for a 20% margin?",
         "A 25% markup. Markup = margin ÷ (1 − margin)."),
        ("Why is margin always lower than markup?",
         "Margin divides the profit by the selling price, which is bigger than the cost that markup divides by."),
        ("Can QuantiSheet add markup to an estimate?",
         "Yes. QuantiSheet's estimate adds overhead and profit to the takeoff, and it is free at quantisheet.com/app/."),
    ]
    return dict(
        slug="markup-margin", calc="margin",
        title="Markup vs Margin Calculator for Contractors (Free)",
        desc="Free markup and margin calculator. Selling price and profit from your cost and a markup or margin, the margin for any price, and a markup to margin chart. No sign-up.",
        kicker="Free markup and margin calculator", h1="Markup and Margin Calculator",
        lede="Type your cost and a markup, a margin or a selling price. You get the other three, so the bid covers what you meant it to.",
        form=form, results=res, body=body, faq=faq)


# ---- PDF scale checker
def scale_page():
    groups = "".join(
        f'<optgroup label="{e(g)}">' + "".join(
            f'<option value="{v!r}"{" selected" if label.startswith("1/4") else ""}>{e(label)}</option>'
            for label, v in items) + "</optgroup>" for g, items in SCALES)
    stated = ('<div class="field"><label for="f-stated">Scale printed on the sheet</label>'
              f'<select id="f-stated" name="stated">{groups}</select></div>')
    paper = [(v, t) for t, v in PAPER]
    form = (
        '<fieldset><legend>The sheet</legend><div class="fields">' + stated + "</div></fieldset>"
        '<fieldset><legend>Check with a known dimension</legend>'
        '<p class="calc-note">Pick a dimension written on the sheet, like a 10′-0″ grid line, and measure it on the print or on screen at 100%.</p>'
        '<div class="fields">'
        + field("known_ft", "Dimension says", 10, "ft") + field("known_in", "and", 0, "in")
        + field("measured", "It measures", "1-1/4", "in", mode="text", hint="1-1/4")
        + "</div></fieldset>"
        '<fieldset><legend>Check the page size</legend><div class="fields">'
        + select("drawn", "Drawn for", paper, "24x36")
        + select("page", "Printed or saved on", paper + [("custom", "Other size…")], "11x17")
        + field("page_w", "Page width", 11, "in", when="page:custom")
        + field("page_h", "Page height", 17, "in", when="page:custom")
        + '</div><div class="field add-row"><label for="f-pdf">Or pick the PDF to read its page size</label>'
        '<input type="file" id="f-pdf" accept="application/pdf,.pdf"></div>'
        '<p class="calc-note" data-out="pdf_note">The PDF is read on your device. Nothing is uploaded.</p></fieldset>')
    res = (
        '<div class="calc-results" aria-live="polite"><p class="calc-error" hidden></p>'
        '<div class="scale-part scale-a"><p class="big-label">From the known dimension</p>'
        '<p class="verdict" data-out="verdict"></p>'
        "<dl><dt>Should measure</dt><dd data-out=\"expected\"></dd>"
        "<dt>Printed at</dt><dd data-out=\"ratio\"></dd>"
        "<dt>Real scale of this sheet</dt><dd data-out=\"actual\"></dd>"
        "<dt>Multiply scaled lengths by</dt><dd data-out=\"correction\"></dd></dl></div>"
        '<div class="scale-part scale-b"><p class="big-label">From the page size</p>'
        '<p class="verdict" data-out="fit_verdict"></p>'
        "<dl><dt>Shrunk or grown to</dt><dd data-out=\"fit\"></dd></dl></div>"
        '<p class="calc-note">Within 2% counts as at scale. Paper stretches, and printers shrink pages to fit their margins.</p></div>')
    ex = 10 * 0.25
    body = f"""
      <h2>Why plan sheets come out of scale</h2>
      <p>A sheet drawn at 1/4″ = 1′-0″ on 24 × 36 paper is only at that scale when it is printed or viewed at full size. Print it on 11 × 17 and it is about 47%. Half-size sets on 12 × 18 or 11 × 17 change 1/4″ to 1/8″. "Fit to page" in a print dialog and PDFs saved from a scan can shrink a sheet by a few percent, which is enough to throw off a takeoff.</p>
      <h2>Example: a 10′-0″ dimension that measures 1-1/4″</h2>
      <p>At 1/4″ = 1′-0″, 10 feet should measure {n2(ex)}″. It measures 1-1/4″, so the sheet is at 50%: a half-size set, and the real scale is 1/8″ = 1′-0″. Multiply anything you scale at 1/4″ by 2, or better, measure with the right scale.</p>
      <p class="formula">Printed at = measured ÷ (dimension in feet × scale in inches per foot)</p>
      <h2>Skip the scale ruler</h2>
      <p>In QuantiSheet you set the scale by clicking the two ends of a known dimension, so a half-size or shrunk PDF measures right anyway. It is free on Windows, iPhone, iPad, Android, Linux and in the browser.</p>"""
    faq = [
        ("How do I know if my PDF drawing is to scale?",
         "Measure a dimension that is written on the sheet. If it measures what the printed scale says it should, the sheet is at scale. If not, this checker tells you what scale it really is."),
        ("What scale is a half-size set?",
         "Half the printed scale. A 1/4 inch = 1 foot sheet printed half size is 1/8 inch = 1 foot."),
        ("What happens when a 24 × 36 sheet is printed on 11 × 17?",
         "It shrinks to about 47%, so 1/4 inch = 1 foot measures a little under 1/8 inch per foot. Calibrate on a known dimension instead of trusting the printed scale."),
        ("Is my PDF uploaded?",
         "No. The checker reads the page size on your device. QuantiSheet's web app at quantisheet.com/app/ also opens your PDF on your device."),
    ]
    return dict(
        slug="pdf-scale-checker", calc="scale",
        title="PDF Scale Checker: Is My Drawing to Scale? (Free)",
        desc="Free PDF scale checker for construction plans. Find out if a sheet is at scale, half size or shrunk to fit, from a known dimension or the PDF's page size. Nothing is uploaded.",
        kicker="Free PDF scale checker", h1="PDF Scale Checker: Is My Drawing to Scale?",
        lede="Measure one known dimension, or pick the PDF. You'll know if the sheet is at scale, half size or shrunk to fit, and what scale it really is.",
        form=form, results=res, body=body, faq=faq)


# ------------------------------------------------------------- template

def absolutize(chunk):
    """The guide pages link relative to the site root; ours sit two folders down."""
    def fix(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"(?:[a-z]+:|/|#)", url):
            return m.group(0)
        url = "/" + url
        url = re.sub(r"^/index\.html", "/", url)
        return f'{attr}="{url}"'
    return re.sub(r'\b(href|src)="([^"]*)"', fix, chunk)


def calc_footer_row(prefix="/tools/"):
    links = "".join(f'      <a href="{prefix}{slug}/">{e(name)}</a>\n' for slug, name, _ in TOOLS)
    return ('    <nav class="foot-links" aria-label="Free calculators">\n'
            f'      <a href="{prefix}">Free calculators</a>\n' + links + "    </nav>\n")


def add_calc_footer(page):
    if 'aria-label="Free calculators"' in page:
        return page
    m = re.search(r'(    <nav class="foot-links" aria-label="Guides">.*?</nav>\n)', page, re.S)
    if not m:
        m = re.search(r'(    <nav class="foot-links" aria-label="Footer">.*?</nav>\n)', page, re.S)
    assert m, "no footer links to add the calculators row after"
    return page[:m.end()] + calc_footer_row() + page[m.end():]


class Template:
    def __init__(self, site):
        with open(os.path.join(site, "free-pdf-redaction-and-ocr.html"), encoding="utf-8") as f:
            src = f.read()
        head_links = re.search(r'(<meta name="theme-color".*?<link rel="stylesheet"[^>]*>)', src, re.S).group(1)
        self.head_links = absolutize(head_links)
        self.top = absolutize(src[src.index("<body>"):src.index('<main id="content"')])
        foot = src[src.index("</main>") + len("</main>"):]
        foot = add_calc_footer(absolutize(foot))
        scripts = (f'<script src="/tools/calc.js?v={V}"></script>\n'
                   f'<script src="/tools/ui.js?v={V}"></script>\n')
        self.foot = foot.replace("</body>", scripts + "</body>", 1)

    def page(self, url, title, desc, ld, main, scripts=True):
        foot = self.foot if scripts else re.sub(r'<script src="/tools/[^"]+"></script>\n', "", self.foot)
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="QuantiSheet">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="https://quantisheet.com/og-preview.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="https://quantisheet.com/og-preview.png">
{self.head_links}
<link rel="stylesheet" href="/tools/tools.css?v={V}">
<script type="application/ld+json">
{json.dumps(ld, indent=2, ensure_ascii=False)}
</script>
</head>
{self.top}<main id="content" class="page">
{main}
</main>
{foot}"""


def faq_html(faq):
    return "".join(
        f'      <details class="faq">\n        <summary>{e(q)}</summary>\n'
        f'        <div class="a"><p>{e(a)}</p></div>\n      </details>\n' for q, a in faq)


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def build_tool(t, p):
    url = f"{BASE}/tools/{p['slug']}/"
    name = next(n for s, n, _ in TOOLS if s == p["slug"])
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebApplication", "name": f"{name} (free)", "url": url,
         "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any (web browser)",
         "description": p["desc"], "isAccessibleForFree": True,
         "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
         "publisher": {"@type": "Organization", "name": "Allstate Services LLC", "url": BASE + "/"}},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in p["faq"]]},
        crumbs_ld([("QuantiSheet", BASE + "/"), ("Free calculators", BASE + "/tools/"), (name, url)]),
    ]}
    others = "".join(
        f'<li><a href="/tools/{s}/"><h3>{e(n)}</h3></a><p>{e(d)}</p></li>'
        for s, n, d in TOOLS if s != p["slug"])
    main = f"""  <section class="band calc-hero" id="overview">
    <div class="wrap">
      <p class="kicker"><a href="/tools/">Free calculators</a> · {e(p['kicker'].replace('Free ', ''))}</p>
      <h1>{e(p['h1'])}</h1>
      <p class="lede">{e(p['lede'])}</p>
      <form class="calc" data-calc="{p['calc']}" novalidate>
        <div class="calc-form">{p['form']}</div>
        {p['results']}
      </form>
      <div class="pdf-cta">
        <p>{e(CTA_LINE)}.</p>
        <a class="cta big" href="{APP}">Open QuantiSheet free</a>
      </div>
      <p class="fine row-note">Free, no sign-up, and nothing you type leaves this page. The same math runs in <a href="https://calc.quantisheet.com/">QuantiCalc</a>, with 15 calculator groups for Windows, Mac, Linux, iPhone, iPad and Android.</p>
    </div>
  </section>
  <section class="band band-ash">
    <div class="wrap prose">{p['body']}
    </div>
  </section>
  <section class="band" id="faq">
    <div class="wrap">
      <h2>Questions</h2>
{faq_html(p['faq'])}    </div>
  </section>
  <section class="band band-ash">
    <div class="wrap">
      <h2>More free calculators</h2>
      <ul class="tool-list">{others}</ul>
      <p><a class="textlink" href="/">Back to the QuantiSheet home page</a></p>
    </div>
  </section>"""
    return t.page(url, p["title"], p["desc"], ld, main)


def build_hub(t):
    url = f"{BASE}/tools/"
    title = "Free Construction Calculators: Concrete, Drywall, Conduit Fill & More"
    desc = ("Free construction calculators from QuantiSheet: concrete yardage, drywall sheets, conduit fill, "
            "markup and margin, and a PDF scale checker. No sign-up, nothing uploaded.")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": "Free construction calculators", "url": url, "description": desc,
         "hasPart": [{"@type": "WebApplication", "name": n, "url": f"{BASE}/tools/{s}/"} for s, n, _ in TOOLS]},
        crumbs_ld([("QuantiSheet", BASE + "/"), ("Free calculators", url)]),
    ]}
    items = "".join(f'<li><a href="/tools/{s}/"><h2>{e(n)}</h2></a><p>{e(d)}</p></li>' for s, n, d in TOOLS)
    main = f"""  <section class="band calc-hero" id="overview">
    <div class="wrap">
      <p class="kicker">Free calculators</p>
      <h1>Free Construction Calculators</h1>
      <p class="lede">Quick answers for estimators, contractors and electricians. No sign-up, and nothing you type leaves the page.</p>
      <ul class="tool-list">{items}</ul>
      <div class="pdf-cta">
        <p>{e(CTA_LINE)}.</p>
        <a class="cta big" href="{APP}">Open QuantiSheet free</a>
      </div>
      <p class="fine row-note">Want more? <a href="https://calc.quantisheet.com/">QuantiCalc</a> has brick and block, rebar, roofing, earthwork, framing, structural steel, voltage drop and more, free on every device.</p>
    </div>
  </section>"""
    return t.page(url, title, desc, ld, main, scripts=False)


def add_to_sitemap(xml):
    urls = [f"{BASE}/tools/"] + [f"{BASE}/tools/{s}/" for s, _, _ in TOOLS]
    add = "".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{TODAY}</lastmod>\n  </url>\n"
                  for u in urls if f"<loc>{u}</loc>" not in xml)
    return xml.replace("</urlset>", add + "</urlset>", 1)


def main(site, out):
    t = Template(site)
    os.makedirs(os.path.join(out, "tools"), exist_ok=True)

    def write(rel, text):
        path = os.path.join(out, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    for p in (concrete_page(), drywall_page(), conduit_page(), margin_page(), scale_page()):
        write(f"tools/{p['slug']}/index.html", build_tool(t, p))
    write("tools/index.html", build_hub(t))
    write("tools/calc.js", calc_js())
    for name in ("ui.js", "tools.css"):
        shutil.copyfile(os.path.join(HERE, name), os.path.join(out, "tools", name))
    with open(os.path.join(site, "sitemap.xml"), encoding="utf-8") as f:
        write("sitemap.xml", add_to_sitemap(f.read()))
    for name in sorted(os.listdir(site)):
        if name.endswith(".html"):
            with open(os.path.join(site, name), encoding="utf-8") as f:
                write(name, add_calc_footer(f.read()))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
