"""Build the calculator example pages for quantisheet.com/tools/.

    python3 -I tools/site_calculators/build.py SITE_DIR OUT_DIR

The pages show worked examples, not working calculators: a visitor clicks
an example to see what was typed and what the calculator gives, then gets
QuantiSheet to run their own numbers (Jon, Dec 21: "the calculators work
but i want them off the site. you can click on them and have examples show.
they need to signup for the software for the calculators"). There is no
JavaScript on these pages; the examples open with <details>.

Every number on the pages is computed here by QuantiCalc's own engine
(quanticalc.engine), so the examples always match the app.

SITE_DIR holds the current quantisheet.com marketing pages (the Dec 21
marketing-seo build: its guide pages give the header and footer, and its
sitemap.xml is extended). OUT_DIR gets:

  tools/index.html              the list of examples
  tools/<slug>/index.html       one page per calculator
  tools/tools.css               the styles
  sitemap.xml                   SITE_DIR's, plus the six /tools/ pages
  *.html                        SITE_DIR's pages with a calculator examples
                                row added to the footer

Each page's call to action is one block, <div class="get-qs" id="get-quantisheet">,
written by get_block(): swap that function's HTML to put a sign-up form there.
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
V = "20261221b"                     # cache-buster on tools.css
GET_URL = "/#platforms"             # where "Get QuantiSheet" goes
GET_LABEL = "Get QuantiSheet"
FOOTER_LABEL = "Calculator examples"

TOOLS = [
    ("concrete-yardage", "Concrete calculator",
     "Cubic yards for a slab, footing, wall, column and steps, with waste, the order and bags."),
    ("drywall-sheets", "Drywall calculator",
     "Sheets of drywall for a room or a whole job, with tape, joint compound and screws."),
    ("conduit-fill", "Conduit fill calculator",
     "The smallest EMT, PVC or rigid conduit for a set of wires, and how full it is, from NEC Chapter 9."),
    ("markup-margin", "Markup and margin calculator",
     "Selling price from cost with a markup or a margin, and why they are not the same."),
    ("pdf-scale-checker", "PDF scale checker",
     "How to tell if a plan sheet is at scale, half size or shrunk to fit."),
]


def e(s):
    return html.escape(str(s), quote=True)


def n(x, d=2):
    """1,234.5 with up to d decimals, no trailing zeros."""
    s = f"{x:,.{d}f}"
    return s.rstrip("0").rstrip(".") if d else s


def ex(title, typed, got):
    return {"title": title, "typed": typed, "got": got}


# ------------------------------------------------------------ concrete

def concrete_examples():
    out = []

    def one(title, shape, typed, qty=1, waste=5.0, **d):
        r = calc.concrete(shape, qty=qty, waste_pct=waste, **d)
        bags = tradecalc.concrete_bags(r["cf"] * (1 + waste / 100), 80)["bags"]
        got = [("Order", f"{n(r['order_cy'])} cubic yards"),
               ("Exact volume", f"{n(r['cy'])} yd³ ({n(r['cf'], 1)} ft³)"),
               ("With waste", f"{n(r['cy_with_waste'])} yd³"),
               ("Trucks at 10 yd³", str(r["trucks"])),
               ("Or 80 lb bags", n(bags, 0))]
        typed = typed + ([("How many", str(qty))] if qty > 1 else []) + [("Waste", f"{n(waste)}%")]
        out.append(ex(title, typed, got))

    one("20 × 20 ft slab, 4 in thick", "slab",
        [("Length", "20 ft"), ("Width", "20 ft"), ("Thickness", "4 in")], length=20, width=20, thick_in=4)
    one("10 × 10 ft patio, 4 in thick", "slab",
        [("Length", "10 ft"), ("Width", "10 ft"), ("Thickness", "4 in")], length=10, width=10, thick_in=4)
    one("100 ft of footing, 24 × 12 in", "footing",
        [("Length", "100 ft"), ("Width", "24 in"), ("Depth", "12 in")], length=100, width_in=24, depth_in=12)
    one("40 ft wall, 8 ft high, 8 in thick", "wall",
        [("Length", "40 ft"), ("Height", "8 ft"), ("Thickness", "8 in")], length=40, height=8, thick_in=8)
    one("Six round columns, 12 in × 10 ft", "column",
        [("Diameter", "12 in"), ("Height", "10 ft")], qty=6, dia_in=12, height=10)
    one("Three steps, 4 ft wide", "steps",
        [("Width", "4 ft"), ("Rise", "7 in"), ("Run", "11 in"), ("Steps", "3")],
        width=4, rise_in=7, run_in=11, count=3)
    return out


def concrete_page():
    slab = calc.concrete("slab", length=20, width=20, thick_in=4)
    p10 = calc.concrete("slab", length=10, width=10, thick_in=4)
    body = """
      <h2>How concrete yardage is figured</h2>
      <p>Volume is length times width times thickness, with the thickness turned from inches to feet. Divide cubic feet by 27 to get cubic yards, add waste, then round up to the quarter yard, because that is how ready-mix plants take orders.</p>
      <p class="formula">Cubic yards = length (ft) × width (ft) × thickness (in) ÷ 12 ÷ 27</p>
      <p>A footing uses its width and depth in inches. A round column is π × radius² × height. Steps are figured as a solid flight: the first step is one riser tall, the second is two, and so on.</p>
      <h2>How much waste to add</h2>
      <p>5% covers a flat, formed slab on a good subgrade. Go to 8 or 10% when the base is uneven, the forms bow, or the pour is a long way from the truck. Running short costs more than a little extra.</p>"""
    faq = [
        ("How many yards of concrete do I need for a 10 × 10 slab?",
         f"At 4 inches thick, a 10 × 10 slab is {n(p10['cy'])} cubic yards before waste. With 5% waste, order {n(p10['order_cy'])} yards."),
        ("How many 80 lb bags of concrete make a yard?",
         f"About {tradecalc.concrete_bags(27, 80)['bags']}. An 80 lb bag makes about 0.60 cubic feet, and a cubic yard is 27 cubic feet."),
        ("How do I run my own numbers?",
         "Get QuantiSheet. Its Calculators do concrete for slabs, footings, walls, columns, piers and steps, and it can take the sizes straight off your PDF plans."),
    ]
    return dict(
        slug="concrete-yardage",
        title="Concrete Calculator: Cubic Yards for Slabs, Footings & Walls | QuantiSheet",
        desc=f"Worked concrete examples: a 20 × 20 ft slab at 4 inches is {n(slab['order_cy'])} cubic yards to order. See footings, walls, columns and steps, then run your own numbers in QuantiSheet.",
        kicker="Concrete calculator", h1="Concrete Calculator: How Many Yards Do I Need?",
        lede="Click an example to see the cubic yards, what to order, trucks and bags. To run your own numbers, get QuantiSheet.",
        examples=concrete_examples(), body=body, faq=faq,
        cta="Run your own concrete numbers, or take the sizes right off your PDF plans, in QuantiSheet.")


# ------------------------------------------------------------- drywall

def drywall_examples():
    out = []

    def one(title, typed, board="4 x 8", layers=1, waste=10.0, **areas):
        r = sitecalc.drywall(board=board, layers=layers, waste_pct=waste, **areas)
        got = [("Sheets", f"{r['boards']} of {board.replace(' x ', ' × ')}"),
               ("Area to hang", f"{n(r['face_sf'], 0)} ft²"),
               ("Joint tape", f"{n(r['tape_lf'], 0)} ft"),
               ("Joint compound", f"{n(r['compound_lb'], 0)} lb"),
               ("Screws", n(r["screws"], 0))]
        typed = typed + [("Sheet size", board.replace(" x ", " × ") + " ft")] + \
            ([("Layers", str(layers))] if layers > 1 else []) + [("Waste", f"{n(waste)}%")]
        out.append(ex(title, typed, got))

    one("12 × 14 ft room, 8 ft walls, with ceiling",
        [("Room", "12 × 14 ft"), ("Wall height", "8 ft"), ("Ceiling", "Yes"), ("Openings", "1 door, 2 windows")],
        wall_sf=2 * (12 + 14) * 8, ceiling_sf=12 * 14, openings_sf=21 + 2 * 15)
    one("12 × 12 ft bedroom, 9 ft walls, with ceiling",
        [("Room", "12 × 12 ft"), ("Wall height", "9 ft"), ("Ceiling", "Yes"), ("Openings", "1 door, 1 window")],
        wall_sf=2 * 24 * 9, ceiling_sf=144, openings_sf=21 + 15)
    one("Whole house by square feet, 4 × 12 sheets",
        [("Walls", "4,800 ft²"), ("Ceilings", "1,600 ft²"), ("Openings", "300 ft²")],
        board="4 x 12", wall_sf=4800, ceiling_sf=1600, openings_sf=300)
    one("Fire-rated wall, two layers",
        [("Walls", "1,000 ft²"), ("Openings", "none")],
        board="4 x 10", layers=2, waste=15.0, wall_sf=1000)
    return out


def drywall_page():
    r = sitecalc.drywall(wall_sf=2 * (12 + 14) * 8, ceiling_sf=168, openings_sf=51)
    body = f"""
      <h2>How drywall sheets are figured</h2>
      <p>Add up the wall area and the ceiling, take out the doors and windows, and divide by the area of one sheet. A 4 × 8 sheet covers 32 ft², a 4 × 10 covers 40 and a 4 × 12 covers 48. Then add waste and round up to whole sheets.</p>
      <p class="formula">Sheets = (walls + ceiling − openings) × layers × (1 + waste) ÷ sheet area</p>
      <p>Openings in the examples count 21 ft² per door (3 × 7) and 15 ft² per window (3 × 5). Tape, compound and screws use {n(sitecalc.TAPE_LF_PER_1000, 0)} ft, {n(sitecalc.COMPOUND_LB_PER_1000, 0)} lb and {n(sitecalc.SCREWS_PER_1000, 0)} screws per 1,000 ft², and only the face layer is taped.</p>
      <h2>Which sheet size to buy</h2>
      <p>Longer sheets mean fewer butt joints to tape, so 4 × 12 is faster to finish on long walls and ceilings if you have the help to lift it. Use 4 × 8 where the stairs or halls are tight. Waste runs 10% for plain rooms and 15% for lots of corners, soffits and small pieces.</p>"""
    faq = [
        ("How many sheets of drywall do I need for a 12 × 12 room?",
         f"With 8 ft walls and the ceiling, about {sitecalc.drywall(wall_sf=2 * 24 * 8, ceiling_sf=144)['boards']} sheets of 4 × 8 with 10% waste, before taking out doors and windows."),
        ("How much area does a sheet of drywall cover?",
         "A 4 × 8 sheet covers 32 square feet, a 4 × 10 covers 40 and a 4 × 12 covers 48."),
        ("How do I run my own numbers?",
         "Get QuantiSheet. Its drywall calculator works from room sizes or square feet, and it can measure the walls right off your PDF plans."),
    ]
    return dict(
        slug="drywall-sheets",
        title="Drywall Calculator: How Many Sheets Do I Need? | QuantiSheet",
        desc=f"Worked drywall examples: a 12 × 14 room with 8 ft walls and a ceiling takes {r['boards']} sheets of 4 × 8. See tape, mud and screws, then run your own numbers in QuantiSheet.",
        kicker="Drywall calculator", h1="Drywall Calculator: How Many Sheets Do I Need?",
        lede="Click an example to see the sheets, tape, joint compound and screws. To run your own numbers, get QuantiSheet.",
        examples=drywall_examples(), body=body, faq=faq,
        cta="Run your own drywall numbers, or measure the walls right off your PDF plans, in QuantiSheet.")


# -------------------------------------------------------- conduit fill

def wire_name(s):
    return f"{s} kcmil" if s.isdigit() and int(s) >= 250 else f"{s} AWG" if "/" in s else f"#{s}"


def conduit_examples():
    out = []

    def one(title, kind, wires, trade=None):
        r = mepcalc.conduit_fill(kind, wires, trade)
        typed = [("Conduit", kind), ("Trade size", f"{trade}″" if trade else "Smallest that fits"),
                 ("Wires", ", ".join(f"{c} × {wire_name(s)} THHN" for s, c in wires))]
        got = [("Conduit", f"{r['trade_size']}″ {kind}"),
               ("Fill", f"{n(r['pct'], 1)}%"),
               (f"NEC limit for {r['count']} wires", f"{n(r['limit_pct'], 0)}%"),
               ("Result", "Within the limit" if r["ok"] else "Over the limit: go up a size")]
        out.append(ex(title, typed, got))

    one("Four #12 in EMT", "EMT", [("12", 4)])
    one("Nine #10 in EMT", "EMT", [("10", 9)])
    one("Nine #10 in 1/2″ EMT (too full)", "EMT", [("10", 9)], "1/2")
    one("Feeder: four 1/0 and a #6 ground in PVC", "PVC Schedule 40", [("1/0", 4), ("6", 1)])
    one("Service: three 4/0 and a #4 in rigid", "Rigid (RMC)", [("4/0", 3), ("4", 1)])
    return out


def max_in_half_emt():
    return max(k for k in range(1, 40) if mepcalc.conduit_fill("EMT", [("12", k)], "1/2")["ok"])


def conduit_page():
    max12 = max_in_half_emt()
    body = """
      <h2>How conduit fill is figured</h2>
      <p>Add up the cross-section area of every wire from NEC Chapter 9 Table 5, then divide by the conduit's inside area from Table 4. Chapter 9 Table 1 sets the limit: 53% for one wire, 31% for two and 40% for three or more.</p>
      <p class="formula">Fill % = total wire area ÷ conduit area × 100</p>
      <h2>What the examples do not cover</h2>
      <p>The examples use THHN / THWN-2 wire areas from the 2023 NEC, which is what most branch circuits and feeders are pulled in. Other insulation types, nipples under 24 inches (60% fill) and derating for more than three current-carrying conductors are separate rules. Count the equipment ground as a wire. They are for estimating; the engineer of record and the inspector decide.</p>"""
    faq = [
        ("How many #12 wires fit in 1/2 inch EMT?",
         f"{max12} #12 THHN wires fit in 1/2 inch EMT at the 40% fill limit."),
        ("What is the 40% conduit fill rule?",
         "NEC Chapter 9 Table 1 limits conduit with three or more wires to 40% of its inside area. One wire may fill 53% and two wires 31%."),
        ("How do I run my own numbers?",
         "Get QuantiSheet. Its Electrical calculator does conduit fill for EMT, PVC and rigid, plus voltage drop and wire size, and it measures conduit runs right off your PDF plans."),
    ]
    return dict(
        slug="conduit-fill",
        title="Conduit Fill Calculator for EMT, PVC & Rigid (NEC Chapter 9) | QuantiSheet",
        desc=f"Worked conduit fill examples from NEC 2023 Chapter 9: {max12} #12 THHN fit in 1/2 inch EMT. See EMT, PVC and rigid, then run your own numbers in QuantiSheet.",
        kicker="Conduit fill calculator", h1="Conduit Fill Calculator (NEC Chapter 9)",
        lede="Click an example to see the conduit size and how full it is against the NEC limit. To run your own numbers, get QuantiSheet.",
        examples=conduit_examples(), body=body, faq=faq,
        cta="Run your own conduit fill, voltage drop and wire size, and measure the runs off your PDF plans, in QuantiSheet.")


# ------------------------------------------------------- markup / margin

def markup_margin(cost, mode, value):
    """Price from cost and a markup on cost, a margin on price, or a given
    price; {price, profit, markup, margin} with the percentages 0-100."""
    if mode == "markup":
        price = cost * (1 + value / 100)
    elif mode == "margin":
        price = cost / (1 - value / 100)
    else:
        price = value
    profit = price - cost
    return {"price": price, "profit": profit, "markup": profit / cost * 100, "margin": profit / price * 100}


def margin_examples():
    out = []

    def one(title, cost, mode, value):
        r = markup_margin(cost, mode, value)
        given = {"markup": ("Markup", f"{n(value)}%"), "margin": ("Margin", f"{n(value)}%"),
                 "price": ("Selling price", f"${n(value, 2)}")}[mode]
        got = [("Selling price", f"${r['price']:,.2f}"), ("Gross profit", f"${r['profit']:,.2f}"),
               ("Markup on cost", f"{r['markup']:.2f}%"), ("Margin on price", f"{r['margin']:.2f}%")]
        out.append(ex(title, [("Cost", f"${cost:,.2f}"), given], got))

    one("$10,000 of cost with a 25% markup", 10000, "markup", 25)
    one("$10,000 of cost at a 25% margin", 10000, "margin", 25)
    one("What margin is a $48,500 bid on $40,000?", 40000, "price", 48500)
    one("A $120,000 sub bid with a 15% markup", 120000, "markup", 15)
    return out


def margin_page():
    rows = "".join(f"<tr><td>{m}%</td><td>{m / (100 + m) * 100:.1f}%</td><td>{1 + m / 100:.2f}</td></tr>"
                   for m in (10, 15, 20, 25, 30, 35, 40, 50, 75, 100))
    body = f"""
      <h2>Markup vs margin</h2>
      <p>Both start from the same profit, the selling price minus your cost. Markup divides it by the cost; margin divides it by the price. A contractor who wants a 25% margin and adds 25% to cost comes up short: a 25% markup is only a 20% margin.</p>
      <p class="formula">Markup = profit ÷ cost &nbsp;·&nbsp; Margin = profit ÷ price<br>Price from margin = cost ÷ (1 − margin)</p>
      <h2>Markup to margin chart</h2>
      <div class="table-wrap"><table class="conv"><thead><tr><th>Markup</th><th>Margin</th><th>Multiply cost by</th></tr></thead><tbody>{rows}</tbody></table></div>
      <p>Overhead comes out of the margin before any of it is profit, so set the margin you need to cover overhead first, then convert it to a markup for your estimate.</p>"""
    faq = [
        ("What margin is a 20% markup?", "A 20% markup is a 16.7% margin. Margin = markup ÷ (1 + markup)."),
        ("What markup do I need for a 20% margin?", "A 25% markup. Markup = margin ÷ (1 − margin)."),
        ("Why is margin always lower than markup?",
         "Margin divides the profit by the selling price, which is bigger than the cost that markup divides by."),
        ("How do I run my own numbers?",
         "Get QuantiSheet. Its estimate adds overhead and profit to your takeoff and shows the markup and margin on the bid."),
    ]
    return dict(
        slug="markup-margin",
        title="Markup vs Margin Calculator for Contractors | QuantiSheet",
        desc="Worked markup and margin examples for contractors: a 25% markup is only a 20% margin. See the price for any margin and a markup to margin chart, then price your own bids in QuantiSheet.",
        kicker="Markup and margin calculator", h1="Markup and Margin Calculator",
        lede="Click an example to see the selling price, profit, markup and margin. To price your own bids, get QuantiSheet.",
        examples=margin_examples(), body=body, faq=faq,
        cta="Price your own bids, with overhead and profit on top of your takeoff, in QuantiSheet.")


# ------------------------------------------------------------ PDF scale

def scale_check(in_per_ft, feet, measured_in):
    """How a known dimension measures against the printed scale."""
    ratio = measured_in / (feet * in_per_ft)
    return {"expected": feet * in_per_ft, "ratio": ratio, "real": measured_in / feet,
            "at_scale": abs(ratio - 1) <= 0.02}


def scale_examples():
    out = []

    def known(title, scale_label, in_per_ft, feet, measured, measured_label, real_label):
        r = scale_check(in_per_ft, feet, measured)
        got = [("Should measure", f"{n(r['expected'], 3)}″"), ("Printed at", f"{r['ratio'] * 100:.1f}%"),
               ("Real scale", real_label(r["real"])), ("Multiply scaled lengths by", f"× {n(1 / r['ratio'], 3)}")]
        out.append(ex(title, [("Scale on the sheet", scale_label), ("Dimension says", f"{n(feet)}′-0″"),
                              ("It measures", measured_label)], got))

    known("A 10′ dimension measures 1-1/4″ on a 1/4″ sheet", '1/4" = 1\'-0"', 0.25, 10, 1.25, "1-1/4″",
          lambda r: '1/8" = 1\'-0" (half size)')
    known("A 20′ dimension measures 5″ on a 1/4″ sheet", '1/4" = 1\'-0"', 0.25, 20, 5.0, "5″",
          lambda r: '1/4" = 1\'-0" (at scale)')
    known("A 30′ dimension measures 7-1/8″ (fit to page)", '1/4" = 1\'-0"', 0.25, 30, 7.125, "7-1/8″",
          lambda r: f"{r:.3f}″ per foot, not a standard scale")
    known("A 100′ dimension measures 2-1/2″ on a 1″ = 20′ site plan", "1\" = 20'", 1 / 20, 100, 2.5, "2-1/2″",
          lambda r: "1\" = 40' (half size)")
    f = min(11 / 24, 17 / 36)
    out.append(ex("A 24 × 36 sheet printed on 11 × 17",
                  [("Drawn for", "ARCH D, 24 × 36 in"), ("Printed on", "Tabloid, 11 × 17 in"),
                   ("Scale on the sheet", '1/4" = 1\'-0"')],
                  [("Shrunk to", f"{f * 100:.1f}%"), ("1/4″ now measures", f"{0.25 * f:.3f}″ per foot"),
                   ("Result", "Not a standard scale: set it from a known dimension")]))
    return out


def scale_page():
    body = """
      <h2>Why plan sheets come out of scale</h2>
      <p>A sheet drawn at 1/4″ = 1′-0″ on 24 × 36 paper is only at that scale when it is printed or viewed at full size. Print it on 11 × 17 and it is about 46%. Half-size sets change 1/4″ to 1/8″. "Fit to page" in a print dialog and PDFs saved from a scan can shrink a sheet by a few percent, which is enough to throw off a takeoff.</p>
      <p class="formula">Printed at = measured ÷ (dimension in feet × scale in inches per foot)</p>
      <h2>How to check a sheet</h2>
      <p>Pick a dimension written on the sheet, like a 10′-0″ grid line, and measure it. If it measures what the printed scale says, the sheet is at scale. Within 2% counts, because paper stretches. If not, divide to find what the sheet was printed at.</p>
      <h2>Skip the scale ruler</h2>
      <p>In QuantiSheet you set the scale by clicking the two ends of a known dimension, so a half-size or shrunk PDF measures right anyway.</p>"""
    faq = [
        ("How do I know if my PDF drawing is to scale?",
         "Measure a dimension that is written on the sheet. If it measures what the printed scale says it should, the sheet is at scale. If not, the sheet was printed bigger or smaller."),
        ("What scale is a half-size set?",
         "Half the printed scale. A 1/4 inch = 1 foot sheet printed half size is 1/8 inch = 1 foot."),
        ("What happens when a 24 × 36 sheet is printed on 11 × 17?",
         "It shrinks to about 46%, so 1/4 inch = 1 foot is not at any standard scale. Set the scale from a known dimension instead of trusting the printed one."),
        ("How do I check my own PDF?",
         "Get QuantiSheet. Open the PDF, click the two ends of a known dimension to set the scale, and every measurement after that is right."),
    ]
    return dict(
        slug="pdf-scale-checker",
        title="PDF Scale Checker: Is My Drawing to Scale? | QuantiSheet",
        desc="Worked examples of checking a plan's scale: half-size sets, 24 × 36 sheets on 11 × 17, and fit-to-page shrink. Then set the scale on your own PDF in QuantiSheet.",
        kicker="PDF scale checker", h1="PDF Scale Checker: Is My Drawing to Scale?",
        lede="Click an example to see how a sheet that's half size, shrunk to fit or on the wrong paper gets caught. To check your own PDF, get QuantiSheet.",
        examples=scale_examples(), body=body, faq=faq,
        cta="Open your own PDF and set the scale from any known dimension in QuantiSheet.")


# ------------------------------------------------------------- template

def absolutize(chunk):
    """The guide pages link relative to the site root; ours sit two folders down."""
    def fix(m):
        attr, url = m.group(1), m.group(2)
        if re.match(r"(?:[a-z]+:|/|#)", url):
            return m.group(0)
        url = re.sub(r"^/index\.html", "/", "/" + url)
        return f'{attr}="{url}"'
    return re.sub(r'\b(href|src)="([^"]*)"', fix, chunk)


def calc_footer_row():
    links = "".join(f'      <a href="/tools/{slug}/">{e(name)}</a>\n' for slug, name, _ in TOOLS)
    return ('    <nav class="foot-links" aria-label="Calculator examples">\n'
            f'      <a href="/tools/">{FOOTER_LABEL}</a>\n' + links + "    </nav>\n")


def add_calc_footer(page):
    # an earlier build's "Free calculators" row is replaced, not doubled
    page = re.sub(r'    <nav class="foot-links" aria-label="(?:Free calculators|Calculator examples)">.*?</nav>\n',
                  "", page, flags=re.S)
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
        self.foot = add_calc_footer(absolutize(src[src.index("</main>") + len("</main>"):]))

    def page(self, url, title, desc, ld, main):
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
{self.foot}"""


def get_block(text):
    """The call to action. Replace this block's HTML with a sign-up form
    when there is one; nothing else on the pages points at it."""
    return f"""      <div class="get-qs" id="get-quantisheet">
        <p>{e(text)}</p>
        <a class="cta big" href="{GET_URL}">{GET_LABEL}</a>
      </div>"""


def examples_html(examples):
    def dl(pairs):
        return "<dl>" + "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in pairs) + "</dl>"
    return "".join(
        f'      <details class="example"{" open" if i == 0 else ""}>\n'
        f"        <summary>{e(x['title'])}</summary>\n"
        '        <div class="ex-body">'
        f'<div class="ex-col ex-in"><p class="ex-head">What was typed</p>{dl(x["typed"])}</div>'
        f'<div class="ex-col ex-out"><p class="ex-head">What the calculator gives</p>{dl(x["got"])}</div>'
        "</div>\n      </details>\n" for i, x in enumerate(examples))


def faq_html(faq):
    return "".join(
        f'      <details class="faq">\n        <summary>{e(q)}</summary>\n'
        f'        <div class="a"><p>{e(a)}</p></div>\n      </details>\n' for q, a in faq)


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": nm, "item": u} for i, (nm, u) in enumerate(items)]}


def build_tool(t, p):
    url = f"{BASE}/tools/{p['slug']}/"
    name = next(nm for s, nm, _ in TOOLS if s == p["slug"])
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in p["faq"]]},
        crumbs_ld([("QuantiSheet", BASE + "/"), (FOOTER_LABEL, BASE + "/tools/"), (name, url)]),
    ]}
    others = "".join(f'<li><a href="/tools/{s}/"><h3>{e(nm)}</h3></a><p>{e(d)}</p></li>'
                     for s, nm, d in TOOLS if s != p["slug"])
    main = f"""  <section class="band calc-hero" id="overview">
    <div class="wrap">
      <p class="kicker"><a href="/tools/">{FOOTER_LABEL}</a> · {e(p['kicker'])}</p>
      <h1>{e(p['h1'])}</h1>
      <p class="lede">{e(p['lede'])}</p>
      <h2 class="ex-title">Examples</h2>
      <div class="examples">
{examples_html(p['examples'])}      </div>
{get_block(p['cta'])}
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
      <h2>More calculator examples</h2>
      <ul class="tool-list">{others}</ul>
      <p><a class="textlink" href="/">Back to the QuantiSheet home page</a></p>
    </div>
  </section>"""
    return t.page(url, p["title"], p["desc"], ld, main)


def build_hub(t):
    url = f"{BASE}/tools/"
    title = "Construction Calculator Examples: Concrete, Drywall, Conduit Fill & More | QuantiSheet"
    desc = ("Worked examples from QuantiSheet's construction calculators: concrete yardage, drywall sheets, "
            "conduit fill, markup and margin, and checking a PDF's scale.")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": "Construction calculator examples", "url": url, "description": desc,
         "hasPart": [{"@type": "WebPage", "name": nm, "url": f"{BASE}/tools/{s}/"} for s, nm, _ in TOOLS]},
        crumbs_ld([("QuantiSheet", BASE + "/"), (FOOTER_LABEL, url)]),
    ]}
    items = "".join(f'<li><a href="/tools/{s}/"><h2>{e(nm)}</h2></a><p>{e(d)}</p></li>' for s, nm, d in TOOLS)
    main = f"""  <section class="band calc-hero" id="overview">
    <div class="wrap">
      <p class="kicker">{FOOTER_LABEL}</p>
      <h1>Construction Calculator Examples</h1>
      <p class="lede">See how QuantiSheet's calculators work it out, with worked examples for estimators, contractors and electricians. To run your own numbers, get QuantiSheet.</p>
      <ul class="tool-list">{items}</ul>
{get_block("Concrete, drywall, conduit fill and dozens more calculators, plus takeoff right off your PDF plans, are in QuantiSheet.")}
    </div>
  </section>"""
    return t.page(url, title, desc, ld, main)


def add_to_sitemap(xml):
    urls = [f"{BASE}/tools/"] + [f"{BASE}/tools/{s}/" for s, _, _ in TOOLS]
    add = "".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{TODAY}</lastmod>\n  </url>\n"
                  for u in urls if f"<loc>{u}</loc>" not in xml)
    return xml.replace("</urlset>", add + "</urlset>", 1)


PAGES = (concrete_page, drywall_page, conduit_page, margin_page, scale_page)


def main(site, out):
    t = Template(site)

    def write(rel, text):
        path = os.path.join(out, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    for page in PAGES:
        p = page()
        write(f"tools/{p['slug']}/index.html", build_tool(t, p))
    write("tools/index.html", build_hub(t))
    shutil.copyfile(os.path.join(HERE, "tools.css"), os.path.join(out, "tools", "tools.css"))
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
