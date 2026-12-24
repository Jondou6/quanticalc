"""Build the calculator example pages for quantisheet.com/tools/.

    python3 -I tools/site_calculators/build.py SITE_DIR OUT_DIR

The calculators themselves run in QuantiSheet, not on the website (Jon,
Dec 21). Each page shows worked examples to click through, inputs and
answers both, and a button to get QuantiSheet. Nothing on them calculates:
the pages ship no script of their own.

SITE_DIR holds the current quantisheet.com marketing pages (a guide page
gives the header and footer, and sitemap.xml is extended). OUT_DIR gets:

  tools/index.html                  the list of calculators
  tools/<slug>/index.html           one page of examples per calculator
  tools/tools.css                   the styles
  js/all-cta.js                     SITE_DIR's, fixed for pages in folders
  sitemap.xml                       SITE_DIR's, plus the six /tools/ pages
  *.html                            SITE_DIR's pages with a calculators row
                                    in the footer

The answers are computed here by the engine (quanticalc.engine), so a
change to the engine reaches the examples on the next build.

The site's security policy allows only scripts and styles served from
quantisheet.com, with nothing inline. The example picker is radio buttons
and CSS, so it needs neither.
"""
import html
import json
import math
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from quanticalc.engine import calculators as calc  # noqa: E402
from quanticalc.engine import access, disclaimer, ftin, geocalc, mepcalc, outdoor, retaining, sitecalc, tradecalc  # noqa: E402

TODAY = "2026-12-23"
BASE = "https://quantisheet.com"
V = "20261221b"                     # cache-buster on tools.css
GET = "/#platforms"                 # the home page's downloads
CTA = "Get QuantiSheet"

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
def e(s):
    return html.escape(s, quote=True)


def n2(x, d=2):
    return f"{x:,.{d}f}".rstrip("0").rstrip(".") if d else f"{x:,.0f}"


# ------------------------------------------------------------ the pages

TOOLS = [
    ("concrete-yardage", "Concrete calculator",
     "Worked examples for slabs, footings, walls, columns and steps, with waste, the order to the quarter yard, trucks and bags."),
    ("drywall-sheets", "Drywall calculator",
     "Worked examples for a room, a whole floor and a two-layer ceiling, with tape, joint compound and screws."),
    ("conduit-fill", "Conduit fill calculator",
     "The smallest conduit that holds the wires, and what an overfilled one looks like, from NEC Chapter 9."),
    ("markup-margin", "Markup and margin calculator",
     "The same cost priced by markup and by margin, and the difference between the two."),
    ("pdf-scale-checker", "PDF scale checker",
     "How one known dimension shows that a plan sheet is at scale, half size or shrunk to fit."),
    ("feet-inches", "Feet and inches calculator",
     "Feet, inches and fractions added, subtracted, multiplied and divided, with square feet and cubic yards."),
    ("stairs", "Stair calculator",
     "Risers, treads, total run and stringer length from the floor-to-floor height, checked against IRC and IBC limits."),
    ("fence", "Fence calculator",
     "Posts, rails, boards and post-hole concrete for privacy and picket fences, with gates."),
    ("deck", "Deck calculator",
     "Joists, deck boards, screws, hangers, beams and footings for attached and freestanding decks."),
    ("retaining-wall", "Retaining wall calculator",
     "Block, caps, base, drainage stone and geogrid for block walls, and concrete and rebar for CMU and poured walls."),
    ("ada-ramp", "ADA ramp calculator",
     "Ramp runs, landings, length and handrails from the rise, checked against the 2010 ADA Standards and IBC 1012."),
]


def example(tab, inputs, label, big, small="", rows=(), verdict="", over=False, note=""):
    """One worked example: what was typed in, and what came out."""
    return dict(tab=tab, inputs=inputs, label=label, big=big, small=small,
                rows=rows, verdict=verdict, over=over, note=note)


def dl(rows):
    return "<dl>" + "".join(f"<div><dt>{e(k)}</dt><dd>{e(str(v))}</dd></div>" for k, v in rows) + "</dl>"


def examples_html(exs):
    """The picker: radio buttons, their labels, and a panel for each (tools.css
    shows the panel of the checked one)."""
    assert len(exs) <= 5, "tools.css has rules for five examples"
    radios = "".join(
        f'<input class="ex-pick ex-pick-{i}" type="radio" name="example" id="ex-{i}"{" checked" if i == 1 else ""}>'
        for i in range(1, len(exs) + 1))
    tabs = "".join(f'<label for="ex-{i}">{e(x["tab"])}</label>' for i, x in enumerate(exs, 1))
    panels = ""
    for i, x in enumerate(exs, 1):
        small = f' <small>{e(x["small"])}</small>' if x["small"] else ""
        verdict = f'<p class="verdict">{e(x["verdict"])}</p>' if x["verdict"] else ""
        note = f'<p class="calc-note">{e(x["note"])}</p>' if x["note"] else ""
        panels += (
            f'\n        <div class="ex-panel ex-panel-{i}">'
            f'<div class="ex-in"><h2>Example: {e(x["tab"])}</h2>{dl(x["inputs"])}</div>'
            f'<div class="ex-out{" is-over" if x["over"] else ""}"><p class="big-label">{e(x["label"])}</p>'
            f'<p class="big">{e(x["big"])}{small}</p>{verdict}{dl(x["rows"])}{note}</div></div>')
    return (f'<div class="examples" role="group" aria-label="Worked examples">{radios}\n'
            f'        <div class="ex-tabs">{tabs}</div>{panels}\n      </div>')


# ---- concrete
def concrete_page():
    ex = calc.concrete("slab", length=20, width=20, thick_in=4, waste_pct=5)
    bags = tradecalc.concrete_bags(ex["cf"] * 1.05, 80)
    ft = ex["cf"]
    waste = 5

    def pour(tab, shape, size, qty=1, **d):
        r = calc.concrete(shape, qty=qty, waste_pct=waste, **d)
        b = tradecalc.concrete_bags(r["cf"] * (1 + waste / 100), 80)["bags"]
        return example(
            tab, size + [("How many alike", qty), ("Waste", f"{waste}%")],
            "Order from the ready-mix plant", n2(r["order_cy"]), "cubic yards",
            [("Exact volume", f"{n2(r['cy'])} yd³"), ("With waste", f"{n2(r['cy_with_waste'])} yd³"),
             ("Cubic feet, no waste", f"{n2(r['cf'], 1)} ft³"),
             ("Trucks at 10 yd³", f"{r['trucks']} truck" + ("" if r["trucks"] == 1 else "s")),
             ("Or 80 lb bags", n2(b, 0))],
            note="The order rounds up to the next quarter yard. An 80 lb bag makes 0.60 ft³.")

    examples = [
        pour("Slab", "slab", [("Length", "20 ft"), ("Width", "20 ft"), ("Thickness", "4 in")],
             length=20, width=20, thick_in=4),
        pour("Footing", "footing", [("Length", "60 ft"), ("Width", "24 in"), ("Depth", "12 in")],
             length=60, width_in=24, depth_in=12),
        pour("Wall", "wall", [("Length", "30 ft"), ("Height", "8 ft"), ("Thickness", "8 in")],
             length=30, height=8, thick_in=8),
        pour("Columns", "column", [("Diameter", "12 in"), ("Height", "10 ft")],
             qty=6, dia_in=12, height=10),
        pour("Steps", "steps", [("Width", "4 ft"), ("Rise per step", "7 in"), ("Tread", "11 in"), ("Steps", 3)],
             width=4, rise_in=7, run_in=11, count=3),
    ]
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
         "Yes. In QuantiSheet it starts at 5% and you can change it. The order line rounds up to the next quarter yard."),
        ("Can I take these quantities off a PDF plan?",
         "Yes. Open the plan in QuantiSheet, set the scale, and trace the slab or footing. QuantiSheet works out the area and volume for you."),
    ]
    return dict(
        slug="concrete-yardage",
        title="Concrete Calculator: Cubic Yards for Slabs, Footings & Walls",
        desc="See how many cubic yards a slab, footing, wall, column or set of steps takes: worked examples with waste, the order, trucks and bags. Run your own in QuantiSheet.",
        h1="Concrete Calculator: How Many Yards Do I Need?",
        lede="Pick an example to see the numbers that go in and the order that comes out. To run your own pour, use the concrete calculator in QuantiSheet.",
        cta="Run your own pours in QuantiSheet, or trace the slab right on the plan.",
        examples=examples, body=body, faq=faq)


# ---- drywall
def drywall_page():
    walls = 2 * (12 + 14) * 8
    ex = sitecalc.drywall(wall_sf=walls, ceiling_sf=12 * 14, openings_sf=21 + 2 * 15)

    def hang(tab, size, board="4 x 8", layers=1, waste=10, **areas):
        r = sitecalc.drywall(board=board, layers=layers, waste_pct=waste, **areas)
        name = board.replace(" x ", " × ")
        return example(
            tab, size + [("Sheet size", f"{name} ft"), ("Layers", layers), ("Waste", f"{waste}%")],
            "Drywall to buy", n2(r["boards"], 0), f"sheets of {name}",
            [("Area to hang", f"{n2(r['face_sf'], 0)} ft²"),
             ("Board area, all layers", f"{n2(r['net_sf'], 0)} ft²"),
             ("Joint tape", f"{n2(r['tape_lf'], 0)} ft"), ("Joint compound", f"{n2(r['compound_lb'], 0)} lb"),
             ("Screws", n2(r["screws"], 0))],
            note=f"Tape, compound and screws use {n2(sitecalc.TAPE_LF_PER_1000, 0)} ft, {n2(sitecalc.COMPOUND_LB_PER_1000, 0)} lb and "
                 f"{n2(sitecalc.SCREWS_PER_1000, 0)} screws per 1,000 ft². Only the face layer is taped.")

    examples = [
        hang("One room", [("Room", "14 × 12 ft, 8 ft walls"), ("Ceiling", "Included"), ("Doors and windows", "1 and 2")],
             wall_sf=walls, ceiling_sf=12 * 14, openings_sf=21 + 2 * 15),
        hang("Whole floor", [("Wall area", "1,200 ft²"), ("Ceiling area", "400 ft²"), ("Openings", "100 ft²")],
             board="4 x 12", wall_sf=1200, ceiling_sf=400, openings_sf=100),
        hang("Two layers", [("Garage ceiling", "24 × 24 ft"), ("Openings", "None")],
             layers=2, ceiling_sf=24 * 24),
    ]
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
         "Yes. Open the plan in QuantiSheet, set the scale, and trace the walls. QuantiSheet gives you the lengths and areas to use in its drywall calculator."),
    ]
    return dict(
        slug="drywall-sheets",
        title="Drywall Calculator: How Many Sheets Do I Need?",
        desc="See how many sheets of drywall a room, a floor or a two-layer ceiling takes: worked examples with tape, joint compound and screws. Run your own in QuantiSheet.",
        h1="Drywall Calculator: How Many Sheets Do I Need?",
        lede="Pick an example to see the areas that go in and the sheets, tape, compound and screws that come out. To run your own job, use the drywall calculator in QuantiSheet.",
        cta="Run your own rooms in QuantiSheet, or trace the walls right on the plan.",
        examples=examples, body=body, faq=faq)


# ---- conduit fill
def conduit_page():
    ex = mepcalc.conduit_fill("EMT", [("10", 9)])
    ex2 = mepcalc.conduit_fill("EMT", [("10", 9)], "1/2")

    def pull(tab, kind, wires, trade=None):
        r = mepcalc.conduit_fill(kind, wires, trade)
        size = f"{r['trade_size']}″ {kind}"
        return example(
            tab, [("Conduit", kind), ("Trade size", f"{trade}″" if trade else "Find the smallest that fits")]
            + [("Wires, THHN", f"{c} × {'#' + w if '/' not in w else w} AWG") for w, c in wires],
            "This conduit is" if trade else "Smallest conduit that fits",
            f"{r['pct']:.1f}% full" if trade else size,
            verdict="Within the NEC limit" if r["ok"] else "Over the NEC limit: go up a size or split the run",
            over=not r["ok"],
            rows=[("Trade size", size), ("Fill", f"{r['pct']:.1f}%"),
                  (f"NEC limit for {r['count']} wires", f"{n2(r['limit_pct'], 0)}%"),
                  ("Wire area", f"{r['wire_area']:.4f} in²"), ("Conduit area", f"{r['conduit_area']:.3f} in²")],
            note="Areas from NEC 2023 Chapter 9, Tables 4 and 5. For estimating; the engineer of record and the local inspector decide.")

    pvc = next(k for k in mepcalc.CONDUIT_AREA if "PVC" in k)
    examples = [
        pull("Four #12", "EMT", [("12", 4)]),
        pull("Nine #10", "EMT", [("10", 9)]),
        pull("Feeder in PVC", pvc, [("3/0", 4), ("6", 1)]),
        pull("Too full", "EMT", [("12", 12)], "1/2"),
    ]
    body = f"""
      <h2>How conduit fill is figured</h2>
      <p>Add up the cross-section area of every wire from NEC Chapter 9 Table 5, then divide by the conduit's inside area from Table 4. Chapter 9 Table 1 sets the limit: 53% for one wire, 31% for two and 40% for three or more.</p>
      <p class="formula">Fill % = total wire area ÷ conduit area × 100</p>
      <h2>Example: nine #10 THHN in EMT</h2>
      <p>Nine #10 THHN wires take 9 × 0.0211 = {n2(ex['wire_area'], 4)} in². In 1/2″ EMT that is {n2(ex2['pct'], 1)}% full, over the 40% limit. In {ex['trade_size']}″ EMT it is {n2(ex['pct'], 1)}%, so <strong>{ex['trade_size']}″ EMT</strong> is the smallest that works.</p>
      <h2>What this does not cover</h2>
      <p>These examples use THHN / THWN-2 wire areas, which is what most branch circuits and feeders are pulled in. Other insulation types, bare grounds, nipples under 24 inches (60% fill) and derating for more than three current-carrying conductors are separate rules. Count the equipment ground as a wire.</p>"""
    faq = [
        ("How many #12 wires fit in 1/2 inch EMT?",
         f"{max(n for n in range(1, 40) if mepcalc.conduit_fill('EMT', [('12', n)], '1/2')['ok'])} #12 THHN wires fit in 1/2 inch EMT at the 40% fill limit."),
        ("What is the 40% conduit fill rule?",
         "NEC Chapter 9 Table 1 limits conduit with three or more wires to 40% of its inside area. One wire may fill 53% and two wires 31%."),
        ("Does it work for PVC and rigid conduit?",
         "Yes. In QuantiSheet, pick EMT, PVC Schedule 40 or rigid (RMC). Each uses its own inside areas from NEC Chapter 9 Table 4."),
        ("Can I measure conduit runs off a PDF plan?",
         "Yes. Open the electrical plan in QuantiSheet, set the scale, and trace the runs to get the lengths."),
    ]
    return dict(
        slug="conduit-fill",
        title="Conduit Fill Calculator for EMT, PVC & Rigid (NEC Chapter 9)",
        desc="Conduit fill worked out for EMT and PVC with THHN wire, using NEC 2023 Chapter 9 Tables 1, 4 and 5. See the examples, then run your own in QuantiSheet.",
        h1="Conduit Fill Calculator (NEC Chapter 9)",
        lede="Pick an example to see the wires that go in and the conduit size and fill that come out. To run your own pull, use the conduit fill calculator in QuantiSheet.",
        cta="Size your own conduit runs in QuantiSheet, along with voltage drop and wire size.",
        examples=examples, body=body, faq=faq)


# ---- markup / margin
def margin_page():
    rows = "".join(f"<tr><td>{m}%</td><td>{m / (100 + m) * 100:.1f}%</td><td>{1 + m / 100:.2f}</td></tr>"
                   for m in (10, 15, 20, 25, 30, 35, 40, 50, 75, 100))

    def bid(tab, cost, mode, value):
        price = {"markup": lambda: cost * (1 + value / 100), "margin": lambda: cost / (1 - value / 100),
                 "price": lambda: value}[mode]()
        known = {"markup": ("Markup", f"{value}%"), "margin": ("Margin", f"{value}%"),
                 "price": ("Selling price", f"${value:,.2f}")}[mode]
        profit = price - cost
        return example(
            tab, [("Your cost", f"${cost:,.2f}"), known], "Selling price", f"${price:,.2f}",
            rows=[("Gross profit", f"${profit:,.2f}"), ("Markup, on cost", f"{profit / cost * 100:.2f}%"),
                  ("Margin, on price", f"{profit / price * 100:.2f}%")],
            note="Markup is profit divided by cost. Margin is profit divided by the selling price.")

    examples = [
        bid("25% markup", 10000, "markup", 25),
        bid("25% margin", 10000, "margin", 25),
        bid("Known price", 48000, "price", 60000),
    ]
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
         "Yes. QuantiSheet's estimate adds overhead and profit to the takeoff."),
    ]
    return dict(
        slug="markup-margin",
        title="Markup vs Margin Calculator for Contractors",
        desc="Markup vs margin for contractors: worked examples of selling price and profit from cost, plus a markup to margin chart. Price your own bids in QuantiSheet.",
        h1="Markup and Margin Calculator",
        lede="Pick an example to see what a markup or a margin does to the price. To price your own bid, build the estimate in QuantiSheet.",
        cta="Price your own bids in QuantiSheet. The estimate adds overhead and profit and shows the margin by trade.",
        examples=examples, body=body, faq=faq)


# ---- feet and inches (Dec 23: QuantiCalc 0.4.0's Feet-Inch keypad)
def feet_inches_page():
    def run(tab, typed, note=""):
        r = ftin.evaluate(typed)
        assert r["error"] is None, (typed, r["error"])
        kind = {0: "A count", 1: "Length", 2: "Area", 3: "Volume"}[r["dim"]]
        return example(tab, [("Typed", typed.replace("'", "′").replace('"', "″")), ("Round to", "1/16″")],
                       kind, r["value"], rows=[(f"Also", x) for x in r["lines"][:4]], note=note)

    examples = [
        run("Add", "12' 6-3/8\" + 4' 9-1/2\"", "A fraction carries into inches, and 12 inches carry into a foot."),
        run("Subtract", "16' − 7' 10-3/4\""),
        run("Area", "12' 6\" × 10' 3\"", "Length × length is square feet."),
        run("Volume", "20' × 20' × 4\"", "Length × length × length is cubic feet and cubic yards: this is a 4-inch slab."),
        run("Count", "20' ÷ 16\"", "A length divided by a length is a count: 15 spaces at 16 inches, so 16 studs."),
    ]
    add = ftin.evaluate("12' 6-3/8\" + 4' 9-1/2\"")
    body = f"""
      <h2>How to add feet and inches</h2>
      <p>Add the fractions first, then the inches, then the feet. Whenever the inches reach 12, carry a foot. 6-3/8″ + 9-1/2″ is 15-7/8″, which is 1′ 3-7/8″, so 12′ 6-3/8″ + 4′ 9-1/2″ = <strong>{add['value'].replace("'", "′").replace('"', "″")}</strong>.</p>
      <p class="formula">Decimal feet = feet + (inches + fraction) ÷ 12</p>
      <h2>Area and volume from feet and inches</h2>
      <p>Turn each length into decimal feet and multiply. 12′ 6″ × 10′ 3″ is 12.5 × 10.25 = 128.13 square feet. Divide cubic feet by 27 for cubic yards.</p>
      <h2>Rounding to a tape measure</h2>
      <p>Answers are worked out exactly and only rounded when shown, to the nearest 1/16″ unless you pick 1/2″ to 1/64″. So a long chain of additions doesn't pick up rounding errors along the way.</p>"""
    faq = [
        ("How do I add feet and inches with fractions?",
         "Add the fractions, then the inches, then the feet, and carry a foot each time the inches reach 12. QuantiSheet's Feet-Inch keypad does it as you type."),
        ("How do I turn inches into decimal feet?",
         "Divide by 12. 6-3/8 inches is 6.375 ÷ 12 = 0.53125 feet."),
        ("How many square feet is 12 ft 6 in by 10 ft 3 in?",
         "128.13 square feet: 12.5 × 10.25."),
        ("Can it read metric too?",
         "Yes. Type 3m, 30cm or 250mm and it shows the answer in feet and inches, and in metres and millimetres."),
    ]
    return dict(
        slug="feet-inches",
        title="Feet and Inches Calculator with Fractions",
        desc="Add, subtract, multiply and divide feet, inches and fractions: worked examples with square feet, cubic yards and decimal feet. Run your own on QuantiSheet's Feet-Inch keypad.",
        h1="Feet and Inches Calculator",
        lede="Pick an example to see lengths typed the way a tape measure reads and the answer that comes out. To run your own, use the Feet-Inch keypad on QuantiSheet's Calculator card.",
        cta="Run your own on the Feet-Inch keypad in QuantiSheet, or measure straight off the plan.",
        examples=examples, body=body, faq=faq)


# ---- stairs
def stairs_page():
    def stair(tab, rise_text, rise_in, code="irc", riser=7.75, tread=10.0):
        r = geocalc.stairs(rise_in, riser, tread, code)
        f = ftin.feet_inches
        return example(
            tab, [("Code", geocalc.CODES[code][0]), ("Floor to floor", rise_text),
                  ("Largest riser", f(riser).replace('"', "″")), ("Tread depth", f(tread).replace('"', "″"))],
            "Risers", str(r["risers"]), f"of {f(r['riser'])}",
            [("Treads", f"{r['treads']} at {f(r['tread'])}"), ("Total run", f(r["run"])),
             ("Stringer length", f(r["stringer"])), ("Stair angle", f"{r['angle']:.1f}°")],
            verdict=" ".join(r["notes"]) or f"Meets the {r['code']} riser and tread limits.",
            over=not r["ok"])

    examples = [
        stair("House, 9 ft ceilings", "8′ 10-1/2″", 106.5),
        stair("House, 8 ft ceilings", "9′ 1″", 109),
        stair("Basement", "7′ 10″", 94),
        stair("Commercial", "12′ 0″", 144, code="ibc", riser=7, tread=11),
        stair("Too steep", "8′ 10-1/2″", 106.5, riser=8.25, tread=9),
    ]
    st = geocalc.stairs(106.5)
    f = ftin.feet_inches
    body = f"""
      <h2>How the stair calculator works</h2>
      <p>Divide the floor-to-floor height by the largest riser the code allows and round up: that is the number of risers. Divide the height by that number for the riser height. There is one tread fewer than risers.</p>
      <p class="formula">Risers = total rise ÷ largest riser, rounded up · Riser = total rise ÷ risers · Run = (risers − 1) × tread</p>
      <h2>Example: 8′ 10-1/2″ floor to floor</h2>
      <p>106.5 ÷ 7.75 = 13.7, so <strong>{st['risers']} risers</strong> of 106.5 ÷ {st['risers']} = {f(st['riser']).replace('"', '″')}. With {st['treads']} treads at 10″ the total run is {f(st['run']).replace('"', '″')}, and the stringer from the floor to the landing is about {f(st['stringer']).replace('"', '″')} before cuts.</p>
      <h2>Code limits</h2>
      <p>For houses, the IRC allows risers up to 7-3/4″ and treads of at least 10″. Commercial stairs under the IBC need risers from 4″ to 7″ and treads of at least 11″. A stair also feels right when 2 risers + 1 tread comes to about 24″ to 25″. Check headroom (6′ 8″ under the IRC) and handrails on site, and the local code always decides.</p>"""
    faq = [
        ("How many steps do I need for 9 feet?",
         f"For a 9 ft (108 in) floor-to-floor height under the IRC, {geocalc.stairs(108)['risers']} risers of {f(geocalc.stairs(108)['riser']).replace(chr(34), '″')}."),
        ("What is the maximum riser height?",
         "7-3/4 inches for houses under the IRC, and 7 inches for commercial stairs under the IBC."),
        ("How long is a stair stringer?",
         "The diagonal from the floor to the landing: the square root of rise² + run², where the run includes the top tread."),
        ("Can QuantiSheet take the floor heights off the plans?",
         "Yes. Open the sections in QuantiSheet, set the scale, and measure floor to floor. The stair calculator is on its Calculators card home."),
    ]
    return dict(
        slug="stairs",
        title="Stair Calculator: Risers, Treads and Stringer Length",
        desc="How many stairs for your floor-to-floor height: worked examples with riser height, treads, total run, stringer length and the IRC and IBC limits. Run your own in QuantiSheet.",
        h1="Stair Calculator: Risers, Treads and Stringers",
        lede="Pick an example to see a floor-to-floor height go in and the risers, treads and stringer come out. To run your own stair, use the stair calculator in QuantiSheet.",
        cta="Run your own stairs in QuantiSheet, or measure the floor heights right on the sections.",
        examples=examples, body=body, faq=faq)


# ---- fence (Dec 23: QuantiCalc 0.4.1's Fence & Deck card)
def fence_page():
    def run(tab, size, length, height, spacing=8, gates=0, board=5.5, gap=0.0, bag=80):
        r = outdoor.fence(length, height, spacing, gates, 4, board, gap, bag_lb=bag)
        return example(
            tab, size + [("Post spacing", f"{n2(spacing)} ft"), ("Gates", gates),
                         ("Boards", f"{n2(board)} in wide" + (f", {n2(gap)} in gap" if gap else ", no gap"))],
            "Posts", str(r["posts"]), f"posts, {r['post_length']} ft long",
            [("Rails", f"{r['rails']} ({r['rails_per_section']} per section)"),
             ("Boards", f"{r['boards']:,} with 5% waste"),
             ("Concrete", f"{r['bags']} bags of {r['bag_lb']} lb"),
             ("Post holes", f"{ftin.feet_inches(r['hole_depth_in'])} deep"),
             ("Nails or screws", f"{r['nails']:,}")],
            note="Holes go a third of the post's height into the ground, plus 6 inches. Call 811 before you dig.")

    examples = [
        run("Privacy, 6 ft", [("Length", "150 ft"), ("Height", "6 ft")], 150, 6, gates=1),
        run("Picket, 4 ft", [("Length", "100 ft"), ("Height", "4 ft")], 100, 4, gates=1, board=3.5, gap=2.5),
        run("Long run", [("Length", "400 ft"), ("Height", "6 ft")], 400, 6, gates=2),
        run("Short run, 6 ft posts", [("Length", "48 ft"), ("Height", "6 ft")], 48, 6, spacing=6),
    ]
    r = outdoor.fence(150, 6, 8, 1, 4)
    body = f"""
      <h2>How the fence calculator works</h2>
      <p>Take the gates out of the length, divide the rest by the post spacing and round up: those are the sections. Each straight run needs one more post than sections, and a gate splits a run in two. Boards are the fence length in inches divided by the board width plus any gap.</p>
      <p class="formula">Sections = (length − gates) ÷ post spacing, rounded up · Posts = sections + runs · Boards = length × 12 ÷ (board + gap)</p>
      <h2>Example: 150 ft of 6 ft privacy fence with a gate</h2>
      <p>146 ft of fence at 8 ft spacing is {r['sections']} sections in two runs, so <strong>{r['posts']} posts</strong>, {r['rails']} rails (three per section on a 6 ft fence) and {r['boards']:,} boards with 5% waste. Each post sits in a {ftin.feet_inches(r['hole_depth_in'])} hole, which takes {r['bags']} bags of 80 lb concrete in all.</p>
      <h2>Post spacing and depth</h2>
      <p>8 ft is the usual spacing because rails come in 8 ft lengths; windy sites and vinyl panels may call for 6 ft. Go below the frost line where it's deeper than a third of the post, and follow the local code and any HOA rules.</p>"""
    faq = [
        ("How many posts do I need for 100 feet of fence?",
         f"At 8 ft spacing in one straight run, {outdoor.fence(100, 6)['posts']} posts: 13 sections and one more post than sections."),
        ("How many bags of concrete per fence post?",
         f"For a 4x4 in a 10 in hole 2 ft 6 in deep, about {outdoor.fence(8, 6)['bags'] / 2:g} bags of 80 lb each."),
        ("How many pickets for a 4 foot fence?",
         "With 3-1/2 in pickets and 2-1/2 in gaps, two pickets per foot, plus 5% waste."),
        ("Can I measure the fence line off a site plan?",
         "Yes. Open the site plan in QuantiSheet, set the scale and trace the fence line; QuantiSheet gives you the length to use in its fence calculator."),
    ]
    return dict(
        slug="fence",
        title="Fence Calculator: Posts, Rails, Pickets and Concrete",
        desc="How many fence posts, rails, boards and bags of concrete: worked examples for privacy and picket fences with gates. Run your own in QuantiSheet.",
        h1="Fence Calculator: Posts, Rails, Boards and Concrete",
        lede="Pick an example to see a fence line go in and the posts, rails, boards and concrete come out. To run your own fence, use the Fence & Deck card in QuantiSheet.",
        cta="Run your own fence in QuantiSheet, or trace the fence line right on the site plan.",
        examples=examples, body=body, faq=faq)


# ---- deck
def deck_page():
    def run(tab, size, length, width, spacing=16, attached=True, diagonal=False, board_len=16):
        r = outdoor.deck(length, width, spacing, board_length=board_len, attached=attached, diagonal=diagonal)
        return example(
            tab, size + [("Joists", f"{spacing} in on center"), ("Boards", f"5-1/2 in, {board_len} ft long"),
                         ("Deck", "Attached (ledger)" if attached else "Freestanding"),
                         ("Pattern", "Diagonal" if diagonal else "Straight")],
            "Deck boards", f"{r['boards']:,}", f"boards, with {r['waste_pct']:g}% waste",
            [("Joists", f"{r['joists']} at {ftin.feet_inches(r['joist_length'] * 12)}"),
             ("Screws", f"{r['screws']:,}"), ("Joist hangers", str(r["hangers"])),
             ("Posts and footings", str(r["posts"])),
             ("Ledger", ftin.feet_inches(r["ledger_lf"] * 12) if r["ledger_lf"] else "None")],
            note="Quantities only: joist, beam and footing sizes come from the span tables and the local code (IRC R507).")

    examples = [
        run("12 × 16 attached", [("Length", "16 ft"), ("Width", "12 ft")], 16, 12),
        run("Freestanding", [("Length", "20 ft"), ("Width", "10 ft")], 20, 10, spacing=12, attached=False, board_len=12),
        run("Diagonal boards", [("Length", "16 ft"), ("Width", "12 ft")], 16, 12, diagonal=True),
        run("Big deck", [("Length", "24 ft"), ("Width", "16 ft")], 24, 16, board_len=12),
    ]
    r = outdoor.deck(16, 12)
    body = f"""
      <h2>How the deck calculator works</h2>
      <p>Joists run out from the house: the length along the house in inches, divided by the spacing, plus one. Rows of deck boards run the other way: the width in inches divided by the board width plus the gap. Each row is as many boards as it takes to span the length.</p>
      <p class="formula">Joists = length × 12 ÷ spacing + 1 · Rows = width × 12 ÷ (board + gap) · Screws = rows × joists × 2</p>
      <h2>Example: a 12 × 16 ft deck on the house</h2>
      <p>192 in ÷ 16 in + 1 = <strong>{r['joists']} joists</strong>, each 12 ft. 144 in ÷ 5-5/8 in is {r['rows']} rows of 16 ft boards, so {r['boards']} boards with 10% waste and {r['screws']:,} screws. A ledger bolted to the house carries one end; one beam on {r['posts']} posts and footings carries the other.</p>
      <h2>Waste and spacing</h2>
      <p>10% covers straight boards; diagonal boards take about 15%. Composite decking often needs 12 in joist spacing, or less on diagonals: check the board maker's guide.</p>"""
    faq = [
        ("How many deck boards do I need for a 12 × 12 deck?",
         f"With 5-1/2 in boards and 1/8 in gaps, {outdoor.deck(12, 12)['rows']} rows of 12 ft boards: {outdoor.deck(12, 12, board_length=12)['boards']} boards with 10% waste."),
        ("How many joists for a 16 foot deck?",
         "At 16 in on center, 13 joists: 192 ÷ 16 + 1."),
        ("How many deck screws per board?",
         "Two at every joist the board crosses."),
        ("Can QuantiSheet take the deck size off the plans?",
         "Yes. Open the plan, set the scale and trace the deck; QuantiSheet gives you the length and width for its deck calculator."),
    ]
    return dict(
        slug="deck",
        title="Deck Calculator: Joists, Boards, Screws and Footings",
        desc="How many joists, deck boards, screws, hangers and footings: worked examples for attached, freestanding and diagonal decks. Run your own in QuantiSheet.",
        h1="Deck Calculator: Joists, Boards, Screws and Footings",
        lede="Pick an example to see a deck size go in and the joists, boards, screws and footings come out. To run your own deck, use the Fence & Deck card in QuantiSheet.",
        cta="Run your own deck in QuantiSheet, or trace it right on the plan.",
        examples=examples, body=body, faq=faq)


# ---- retaining walls (Dec 24: QuantiCalc 0.6.0's Retaining Walls card)
def retaining_page():
    fi = ftin.feet_inches

    def cy(c):
        return f"{c['cy_with_waste']:.2f} CY"

    def block(tab, length, height, kind="standard"):
        r = retaining.srw(length, height, kind)
        rows = [("Caps", str(r["caps_with_waste"])),
                ("Gravel base", f"{cy(r['base'])} ({r['base_tons']:.1f} tons)"),
                ("Drainage stone", f"{cy(r['drain'])} ({r['drain_tons']:.1f} tons)"),
                ("Drain pipe", f"{fi(r['pipe_lf'] * 12)} of 4 in perforated"),
                ("Geogrid", f"{r['grid_layers']} layers, {fi(r['grid_len'])} long" if r["grid_layers"] else "None needed")]
        return example(
            tab, [("Wall", "Segmental block (dry stack)"), ("Block", r["block_name"]),
                  ("Length", f"{length} ft"), ("Height above grade", fi(height))],
            "Wall block", f"{r['blocks_with_waste']:,}",
            f"blocks: {r['courses']} courses × {r['per_course']}, with 5% waste", rows,
            note=("Over 4 ft from the bottom of the base to the top: a permit and an engineered design are likely."
                  if r["total"] + retaining.BASE_DEPTH_IN > 48 else
                  "4 ft or less with nothing above it: often permit-exempt. Check locally."))

    def cmu(tab, length, height):
        r = retaining.cmu(length, height)
        m = r["masonry"]
        return example(
            tab, [("Wall", "CMU block (grouted, reinforced)"), ("Block", r["unit"]),
                  ("Length", f"{length} ft"), ("Height above grade", fi(height)), ("Below grade", "12 in")],
            "CMU block", f"{m['units_with_waste']:,}", f"blocks for {m['net_sf']:,.0f} SF of wall, with 5% waste",
            [("Grout", f"{m['grout']['order_cy']:g} CY"), ("Footing", f"{fi(r['footing_w'])} × {fi(r['footing_t'])}, {cy(r['footing'])}"),
             ("Rebar", f"{r['steel']['lb']:,.0f} lb (#5 verticals, #4 horizontals at 16 in)"),
             ("Drainage stone", cy(r["drain"]))],
            note="The footing here is a rule-of-thumb starting size for pricing. An engineer sizes the real footing and steel.")

    def poured(tab, length, height):
        r = retaining.concrete(length, height, vert_sp=12, horiz_sp=12)
        return example(
            tab, [("Wall", "Poured concrete (cantilever)"), ("Stem", "8 in thick"),
                  ("Length", f"{length} ft"), ("Height above grade", fi(height)), ("Below grade", "12 in")],
            "Concrete", f"{r['concrete']['order_cy']:g} CY", "to order, stem and footing with 5% waste",
            [("Stem", cy(r["stem_concrete"])), ("Footing", f"{fi(r['footing_w'])} × {fi(r['footing_t'])}, {cy(r['footing_concrete'])}"),
             ("Forms", f"{r['form_sf']:,.0f} SF"), ("Rebar", f"{r['steel']['lb']:,.0f} lb")],
            note="The footing here is a rule-of-thumb starting size for pricing. An engineer sizes the real footing and steel.")

    examples = [
        block("Garden wall", 30, 24, "garden"),
        block("3 ft block wall", 50, 36),
        block("4 ft with geogrid", 60, 48, "large"),
        cmu("CMU wall", 40, 48),
        poured("Poured wall", 40, 48),
    ]
    r = retaining.srw(50, 36)
    body = f"""
      <h2>How the retaining wall calculator works</h2>
      <p>A block wall is the height above grade plus a buried course, divided by the block height and rounded up: those are the courses. Each course is the wall length divided by the block length. The wall sits on a compacted gravel base about a foot wider than the block and 6 in deep, with a foot of clean drainage stone and a perforated pipe behind it.</p>
      <p class="formula">Courses = (height + buried) ÷ block height · Blocks per course = length ÷ block length · Base = length × (block depth + 12 in) × 6 in</p>
      <h2>Example: 50 ft of 3 ft block wall</h2>
      <p>36 in above grade plus {r['buried']:g} in buried is {r['total']:g} in, or <strong>{r['courses']} courses</strong> of 6 in block. 600 in ÷ 16 in is {r['per_course']} blocks a course, so {r['blocks_with_waste']} blocks with 5% waste and {r['caps_with_waste']} caps. Standard block usually stands about 3 ft without reinforcement, so this wall gets {r['grid_layers']} layers of geogrid. The block maker's chart sets the real layout.</p>
      <h2>When a retaining wall needs a permit or an engineer</h2>
      <p>Under the IBC and IRC (section 105.2), a retaining wall up to 4 ft from the bottom of the footing to the top is usually permit-exempt, unless it holds up a slope, driveway or building. The IRC (R404.4) calls for an engineered design over 48 in of soil held back, or over 24 in with a load above it. Where the drop is over 30 in and people walk near the top, add a guard. Your local code and building department always decide.</p>"""
    faq = [
        ("How many retaining wall blocks do I need?",
         f"Divide the wall height (plus one buried course) by the block height for the courses, and the length by the block length for each course. 50 ft of 3 ft wall in 16 × 6 in block is {r['blocks_with_waste']} blocks with 5% waste."),
        ("How much gravel goes behind a retaining wall?",
         f"About a foot of clean stone behind the block, full height: {r['drain']['cy_with_waste']:.1f} CY for 50 ft of 3 ft wall, plus {r['base']['cy_with_waste']:.1f} CY of base under it."),
        ("When does a retaining wall need geogrid?",
         "When it is taller than the block can stand alone, often about 3 ft for standard block. The block maker's chart or an engineer sets the layers and length."),
        ("Does a 4 foot retaining wall need a permit?",
         "Often not, if it is 4 ft or less from the bottom of the footing to the top and holds nothing up. Taller, or with a slope or driveway above, it usually needs a permit and an engineered design."),
    ]
    return dict(
        slug="retaining-wall",
        title="Retaining Wall Calculator: Block, Gravel, Geogrid and Concrete",
        desc="How many retaining wall blocks, caps, gravel and geogrid, and concrete and rebar for CMU and poured walls: worked examples with the permit and engineering limits. Run your own in QuantiSheet.",
        h1="Retaining Wall Calculator: Block, Gravel, Geogrid and Concrete",
        lede="Pick an example to see a wall go in and the block, base, drainage and steel come out. To run your own wall, use the Retaining Walls card in QuantiSheet.",
        cta="Run your own retaining wall in QuantiSheet, or trace it right on the site plan.",
        examples=examples, body=body, faq=faq)


# ---- ADA ramps (Dec 24: QuantiCalc 0.5's Ramps card)
def ramp_page():
    fi = ftin.feet_inches

    def run(tab, rise, slope="1:12", layout="straight"):
        r = access.ramp(rise, slope, layout=layout)
        fails = [c for c in r["checks"] if c[0] is False]
        return example(
            tab, [("Total rise", fi(rise)), ("Slope", r["slope_name"]), ("Layout", r["layout_name"]),
                  ("Clear width", "36 in")],
            "Ramp runs", f"{r['runs']} × {fi(r['run_len'])}",
            f"{r['mid_landings']} landing{'s' if r['mid_landings'] != 1 else ''} between",
            [("Rise per run", fi(r["run_rise"])), ("Footprint", f"{fi(r['length'])} × {fi(r['depth'])}"),
             ("Unfolded with landings", fi(r["total_len"])),
             ("Handrails", f"{fi(r['rail_lf'])}, both sides" if r["handrails"] else "Not needed (6 in or less)")],
            verdict=fails[0][1] if fails else "", over=bool(fails))

    examples = [
        run("Small step", 6),
        run("2 ft porch", 24),
        run("4 ft switchback", 48, layout="U"),
        run("Existing site, 1:10", 5, "1:10"),
        run("Too steep", 8, "1:10"),
    ]
    r = access.ramp(48)
    body = f"""
      <h2>How the ramp calculator works</h2>
      <p>An accessible ramp rises 1 in for every 12 in of run at most, and each run rises 30 in at most. Divide the total rise by 30 in and round up for the runs, multiply each run's rise by 12 for its length, and add a 60 in landing between runs and at the top and bottom. A ramp that turns needs a 60 × 60 in landing at the turn.</p>
      <p class="formula">Runs = rise ÷ 30 in, rounded up · Run length = rise per run × 12 · Unfolded = runs × run length + landings</p>
      <h2>Example: a 4 ft rise</h2>
      <p>48 in ÷ 30 in rounds up to <strong>{r['runs']} runs</strong> of {fi(r['run_rise'])} rise, each {fi(r['run_len'])} long, with {r['mid_landings']} landing between them. With the top and bottom landings that is {fi(r['total_len'])} of ramp unfolded, which is why most tall ramps switch back.</p>
      <h2>The other rules</h2>
      <p>Clear width is at least 36 in between handrails (2010 ADA Standards 405.5). A ramp that rises more than 6 in needs handrails on both sides, 34 to 38 in high, extending 12 in past each end (405.8, 505). Cross slope is 1:48 at most, and the edges need protection. On existing sites with no room, 1:10 is allowed for a total rise of 6 in or less and 1:8 for 3 in or less. Some states ask for more, so the local code decides.</p>"""
    faq = [
        ("How long does a wheelchair ramp need to be?",
         "1 ft of ramp for every inch of rise at 1:12, plus 5 ft landings. A 24 in rise is a 24 ft ramp with a landing at each end."),
        ("How often does an ADA ramp need a landing?",
         "Every 30 in of rise, and at the top, bottom and every turn. Landings are 60 in long and as wide as the ramp."),
        ("When does a ramp need handrails?",
         "When it rises more than 6 in: on both sides, 34 to 38 in high, with 12 in extensions."),
        ("Is 1:10 allowed for an ADA ramp?",
         "Only on existing sites where space is limited, and only for a total rise of 6 in or less. New ramps are 1:12 or gentler."),
    ]
    return dict(
        slug="ada-ramp",
        title="ADA Ramp Calculator: Length, Landings and Handrails",
        desc="How long an ADA ramp needs to be, where the landings go and when it needs handrails: worked examples to the 2010 ADA Standards and IBC 1012. Run your own in QuantiSheet.",
        h1="ADA Ramp Calculator: Length, Landings and Handrails",
        lede="Pick an example to see a rise go in and the runs, landings and handrails come out. To run your own ramp, use the Ramps card in QuantiSheet.",
        cta="Run your own ramp in QuantiSheet, or measure the rise right on the plans.",
        examples=examples, body=body, faq=faq)


# ---- PDF scale checker
def scale_check(stated, known_ft, measured_in):
    """Scales are paper inches per real foot: 1/4" = 1'-0" is 0.25."""
    actual = measured_in / known_ft
    ratio = actual / stated
    return dict(expected=known_ft * stated, actual=actual, ratio=ratio, correction=1 / ratio,
                at_scale=abs(ratio - 1) <= 0.02, half_size=abs(ratio - 0.5) <= 0.02)


def sheet_fit(drawn, page):
    """How much a sheet drawn for one paper size shrinks on another, fit to page."""
    return min(b / a for a, b in zip(sorted(drawn), sorted(page)))


def nearest_scale(in_per_ft):
    """The named scale within 2% of it, or None."""
    d, label = min((abs(math.log(v / in_per_ft)), label) for _, group in SCALES for label, v in group)
    return label if d <= math.log(1.02) else None


def scale_page():
    quarter = '1/4" = 1\'-0"'

    def known(tab, feet, measured, shown):
        r = scale_check(1 / 4, feet, measured)
        real = nearest_scale(r["actual"])
        real = real or f"{r['actual']:.3f}″ per foot"
        if r["at_scale"]:
            verdict = "At scale. The printed scale can be trusted."
        elif r["half_size"]:
            verdict = f"This is a half-size set. {quarter} now measures as {real}."
        else:
            verdict = f"Not at {quarter}. Calibrate before you take anything off."
        return example(
            tab, [("Scale printed on the sheet", quarter), ("A dimension says", f"{feet}′-0″"), ("It measures", shown)],
            "The sheet is printed at", f"{r['ratio'] * 100:.1f}%", verdict=verdict, over=not r["at_scale"],
            rows=[("Should measure", f"{n2(r['expected'], 3)}″"), ("Real scale of this sheet", real),
                  ("Multiply scaled lengths by", f"× {r['correction']:.4f}")],
            note="Within 2% counts as at scale. Paper stretches, and printers shrink pages to fit their margins.")

    fit = sheet_fit((24, 36), (11, 17))
    examples = [
        known("Half size", 10, 1.25, "1-1/4″"),
        known("At scale", 20, 5, "5″"),
        known("Shrunk to fit", 20, 4.6875, "4-11/16″"),
        example("24 × 36 on 11 × 17",
                [("Scale printed on the sheet", quarter), ("Drawn for", "ARCH D, 24 × 36 in"), ("Printed on", "Tabloid, 11 × 17 in")],
                "The sheet is printed at", f"{fit * 100:.1f}%", over=True,
                verdict="Shrunk to fit the page. The printed scale is wrong on this sheet.",
                rows=[("1/4″ per foot now measures", f"{fit / 4:.3f}″"),
                      ("Multiply scaled lengths by", f"× {1 / fit:.4f}")],
                note="Set the scale on a known dimension instead of the scale in the title block."),
    ]
    ex = 10 * 0.25
    body = f"""
      <h2>Why plan sheets come out of scale</h2>
      <p>A sheet drawn at 1/4″ = 1′-0″ on 24 × 36 paper is only at that scale when it is printed or viewed at full size. Print it on 11 × 17 and it is about 46%. Half-size sets on 12 × 18 or 11 × 17 change 1/4″ to 1/8″. "Fit to page" in a print dialog and PDFs saved from a scan can shrink a sheet by a few percent, which is enough to throw off a takeoff.</p>
      <h2>Example: a 10′-0″ dimension that measures 1-1/4″</h2>
      <p>At 1/4″ = 1′-0″, 10 feet should measure {n2(ex)}″. It measures 1-1/4″, so the sheet is at 50%: a half-size set, and the real scale is 1/8″ = 1′-0″. Multiply anything you scale at 1/4″ by 2, or better, measure with the right scale.</p>
      <p class="formula">Printed at = measured ÷ (dimension in feet × scale in inches per foot)</p>
      <h2>Skip the scale ruler</h2>
      <p>In QuantiSheet you set the scale by clicking the two ends of a known dimension, so a half-size or shrunk PDF measures right anyway. It runs on Windows, iPhone, iPad, Android, Linux and in the browser.</p>"""
    faq = [
        ("How do I know if my PDF drawing is to scale?",
         "Measure a dimension that is written on the sheet. If it measures what the printed scale says it should, the sheet is at scale. If not, divide what it measures by what it should measure: that is how much the sheet was shrunk."),
        ("What scale is a half-size set?",
         "Half the printed scale. A 1/4 inch = 1 foot sheet printed half size is 1/8 inch = 1 foot."),
        ("What happens when a 24 × 36 sheet is printed on 11 × 17?",
         "It shrinks to about 46%, so 1/4 inch = 1 foot measures a little under 1/8 inch per foot. Calibrate on a known dimension instead of trusting the printed scale."),
        ("Is my PDF uploaded?",
         "No. QuantiSheet opens your PDF on your own device."),
    ]
    return dict(
        slug="pdf-scale-checker",
        title="PDF Scale Checker: Is My Drawing to Scale?",
        desc="How to tell if a construction plan is at scale, half size or shrunk to fit: worked examples from a known dimension and the page size. Check your own in QuantiSheet.",
        h1="PDF Scale Checker: Is My Drawing to Scale?",
        lede="Pick an example to see how one known dimension shows whether a sheet is at scale, half size or shrunk to fit. QuantiSheet checks your own plans and warns you when a sheet looks reduced.",
        cta="Check your own plans in QuantiSheet. It reads the scale on each sheet and warns you when one looks reduced.",
        examples=examples, body=body, faq=faq)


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
    return ('    <nav class="foot-links" aria-label="Calculators">\n'
            f'      <a href="{prefix}">Calculators</a>\n' + links + "    </nav>\n")


def add_calc_footer(page):
    # a page built before has the row already: write it fresh
    page = re.sub(r'    <nav class="foot-links" aria-label="(?:Free c|C)alculators">.*?</nav>\n', "", page, flags=re.S)
    m = re.search(r'(    <nav class="foot-links" aria-label="Guides">.*?</nav>\n)', page, re.S)
    if not m:
        m = re.search(r'(    <nav class="foot-links" aria-label="Footer">.*?</nav>\n)', page, re.S)
    assert m, "no footer links to add the calculators row after"
    return page[:m.end()] + calc_footer_row() + page[m.end():]


CTA_JS_WAS = """  var path = (location.pathname.split("/").pop() || "index.html").toLowerCase();
  var home = path === "index.html" || path === "index";
"""
CTA_JS_NOW = """  var home = /^\\/(index(\\.html)?)?$/i.test(location.pathname);
"""


def fix_cta_js(js):
    """The site's download buttons took /tools/<slug>/ for the home page and
    pointed Android and Linux at #android and #linux, which only the home
    page has."""
    if CTA_JS_NOW in js:
        return js
    assert js.count(CTA_JS_WAS) == 1, "js/all-cta.js changed: check how it finds the home page"
    return js.replace(CTA_JS_WAS, CTA_JS_NOW)


class Template:
    def __init__(self, site):
        with open(os.path.join(site, "free-pdf-redaction-and-ocr.html"), encoding="utf-8") as f:
            src = f.read()
        head_links = re.search(r'(<meta name="theme-color".*?<link rel="stylesheet"[^>]*>)', src, re.S).group(1)
        self.head_links = absolutize(head_links)
        self.top = absolutize(src[src.index("<body>"):src.index('<main id="content"')])
        foot = src[src.index("</main>") + len("</main>"):]
        foot = add_calc_footer(absolutize(foot))
        self.foot = re.sub(r"(/js/all-cta\.js)[^\"]*", rf"\1?v={V}", foot)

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


def faq_html(faq):
    return "".join(
        f'      <details class="faq">\n        <summary>{e(q)}</summary>\n'
        f'        <div class="a"><p>{e(a)}</p></div>\n      </details>\n' for q, a in faq)


def crumbs_ld(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(items)]}


def cta(line):
    return (f'<div class="pdf-cta">\n        <p>{e(line)}</p>\n'
            f'        <a class="cta big" href="{GET}">{CTA}</a>\n      </div>')


def build_tool(t, p):
    url = f"{BASE}/tools/{p['slug']}/"
    name = next(n for s, n, _ in TOOLS if s == p["slug"])
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": p["h1"], "url": url, "description": p["desc"],
         "publisher": {"@type": "Organization", "name": "Allstate Services LLC", "url": BASE + "/"}},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in p["faq"]]},
        crumbs_ld([("QuantiSheet", BASE + "/"), ("Calculators", BASE + "/tools/"), (name, url)]),
    ]}
    others = "".join(
        f'<li><a href="/tools/{s}/"><h3>{e(n)}</h3></a><p>{e(d)}</p></li>'
        for s, n, d in TOOLS if s != p["slug"])
    main = f"""  <section class="band calc-hero" id="overview">
    <div class="wrap">
      <p class="kicker"><a href="/tools/">Calculators</a> · Worked examples</p>
      <h1>{e(p['h1'])}</h1>
      <p class="lede">{e(p['lede'])}</p>
      {examples_html(p['examples'])}
      <p class="calc-note">Worked examples only. {e(disclaimer.SHORT)}</p>
      {cta(p['cta'])}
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
    title = "Construction Calculators: Concrete, Drywall, Conduit Fill & More"
    desc = ("Worked examples from QuantiSheet: concrete yardage, drywall sheets, conduit fill, markup and margin, "
            "and checking a PDF's scale. Run your own numbers in QuantiSheet.")
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": "Construction calculator examples", "url": url, "description": desc,
         "hasPart": [{"@type": "WebPage", "name": n, "url": f"{BASE}/tools/{s}/"} for s, n, _ in TOOLS]},
        crumbs_ld([("QuantiSheet", BASE + "/"), ("Calculators", url)]),
    ]}
    items = "".join(f'<li><a href="/tools/{s}/"><h2>{e(n)}</h2></a><p>{e(d)}</p></li>' for s, n, d in TOOLS)
    main = f"""  <section class="band calc-hero" id="overview">
    <div class="wrap">
      <p class="kicker">Worked examples</p>
      <h1>Construction Calculators</h1>
      <p class="lede">See what goes in and what comes out, for estimators, contractors and electricians. To run your own numbers, get QuantiSheet.</p>
      <ul class="tool-list">{items}</ul>
      {cta("Run your own numbers in QuantiSheet, right next to the plans you take them from.")}
    </div>
  </section>"""
    return t.page(url, title, desc, ld, main)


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

    for p in (concrete_page(), drywall_page(), conduit_page(), margin_page(), scale_page(),
              feet_inches_page(), stairs_page(), fence_page(), deck_page(),
              retaining_page(), ramp_page()):
        write(f"tools/{p['slug']}/index.html", build_tool(t, p))
    write("tools/index.html", build_hub(t))
    shutil.copyfile(os.path.join(HERE, "tools.css"), os.path.join(out, "tools", "tools.css"))
    with open(os.path.join(site, "js", "all-cta.js"), encoding="utf-8") as f:
        write("js/all-cta.js", fix_cta_js(f.read()))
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
