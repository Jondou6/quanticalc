"""Stairs, Right Triangle & Rafters, and Circles & Arcs (Dec 23, Jon:
"make QuantiCalc better"). The math is engine/geocalc.py; these are the
forms, Imperial or Metric like the other new tabs, and they run headless on
the web the same way."""
from ..engine import calcunits as cu, ftin, geocalc as gc
from .calculators_ui import _combo, _spin
from .tradecalc_ui import _UnitTab


class _GeoTab(_UnitTab):
    def D(self, inches):
        """A length to read: 8' 10-1/2" or 2,705 mm (2.705 m)."""
        if self.mode == cu.METRIC:
            mm = inches * 25.4
            return (f"{mm:,.0f} mm" if mm < 1000 else
                    f"{mm / 1000:,.3f} m")
        return ftin.feet_inches(inches, 16)

    def A(self, sf):
        return (f"{sf * cu.SF_M2:,.2f} m²" if self.mode == cu.METRIC
                else f"{sf:,.2f} SF")

    def inches(self, key):
        kind = self._typed[key][0]
        v = self.val(key)
        return v * 12 if kind == "len" else v


class StairsTab(_GeoTab):
    """A stair laid out to the residential (IRC) or commercial (IBC) code:
    straight, L or U, with landings, stringers, the stairwell opening for
    headroom, a check of every limit with its section, and a drawing
    (Dec 24, Jon: "residential and commercial are completely different")."""
    TITLE = "Stairs"
    ALL = ("code", "layout", "rise", "riser", "tread", "nosing", "thick",
           "width", "occ", "after", "landing", "floor", "opening", "space",
           "board", "spacing")

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QSpinBox
        from ..engine import stairs as st
        self.code = _combo([(r["name"], k) for k, r in st.RULES.items()])
        self.shape = _combo([(n, k) for k, n in st.LAYOUTS.items()])
        self.occ = _combo([("50 or more people", True),
                           ("Fewer than 50 people", False)])
        self.after = QSpinBox()
        self.after.setRange(0, 60)
        self.after.setSpecialValueText("Auto (half way)")
        self.board = _combo([('2x12 (11-1/4")', 11.25), ('2x10 (9-1/4")', 9.25),
                             ('2x14 (13-1/4")', 13.25)])
        self.spacing = _combo([('16" apart', 16.0), ('12" apart', 12.0),
                               ('18" apart', 18.0), ('24" apart', 24.0)])
        self._rows_in((
            ("code", "Code", self.code),
            ("layout", "Layout", self.shape),
            self._len("rise", "len", "Floor to floor", "8' 10-1/2\""),
            self._len("riser", "small", "Largest riser", "7-3/4"),
            self._len("tread", "small", "Tread depth (run)", "10"),
            self._len("nosing", "small", "Nosing", "3/4"),
            self._len("thick", "small", "Tread thickness", "1"),
            self._len("width", "small", "Stair width", "36"),
            ("occ", "Occupant load", self.occ),
            ("after", "Landing after riser", self.after),
            self._len("landing", "small", "Landing depth (0 = code minimum)",
                      "0"),
            self._len("floor", "small", "Floor above, thickness", "10"),
            self._len("opening", "small", "Stairwell opening (0 = work it out)",
                      "0"),
            self._len("space", "len", "Space available (0 = any)", "0"),
            ("board", "Stringer board", self.board),
            ("spacing", "Stringers", self.spacing)))
        self.code.currentIndexChanged.connect(self._code_changed)
        self.shape.currentIndexChanged.connect(self._refresh)
        self._refresh()
        self._add_drawing()

    def _add_drawing(self):
        """The drawing under the answer, on the desktop (the web draws the
        same SVG itself)."""
        self.svg = None
        try:
            from PySide6.QtSvgWidgets import QSvgWidget
        except ImportError:                  # the web's stand-in Qt
            return
        try:
            self.svg = QSvgWidget()
            self.svg.setMinimumHeight(260)
            self.v.insertWidget(1, self.svg)
        except (TypeError, AttributeError):
            self.svg = None
        self.update()

    def _code_changed(self, *_):
        from ..engine import stairs as st
        r = st.rules(self.code.currentData())
        self._quiet = True
        for key, v in (("riser", r["riser_max"]), ("tread", r["tread_min"]),
                       ("width", r["width_min"]),
                       ("nosing", r["nosing_min"] or 0.0)):
            self._typed[key][2].setText(self._fmt("small", v, self.mode))
        self._quiet = False
        self._refresh()

    def _refresh(self, *_):
        ibc = self.code.currentData() == "ibc"
        turn = self.shape.currentData() in ("L", "U")
        self._show([k for k in self.ALL
                    if not (k == "occ" and not ibc)
                    and not (k == "after" and not turn)])
        self.update()

    def plan(self):
        from ..engine import stairs as st
        return st.plan(
            self.inches("rise"), self.code.currentData(),
            self.inches("riser"), self.inches("tread"), self.inches("nosing"),
            self.inches("thick"), self.inches("width"),
            self.occ.currentData(), self.shape.currentData(),
            self.after.value() or None, self.inches("landing") or None,
            self.inches("floor"), self.inches("opening") or None,
            self.board.currentData(), self.spacing.currentData(),
            self.inches("space") or None)

    def result(self):
        return self.plan()

    def diagram(self, colors=None):
        """The drawing as SVG, for the web page and Print."""
        from ..engine import stairs as st
        try:
            return st.diagram(self.plan(), self.D, colors)
        except (ValueError, ZeroDivisionError, KeyError):
            return ""

    def update(self, *_):
        r = super().update()
        svg = getattr(self, "svg", None)
        if svg is not None:
            # the desktop's SVG renderer has no currentColor: the theme's text
            try:
                ink = svg.palette().windowText().color().name()
            except AttributeError:
                ink = "#888888"
            d = self.diagram({"text": ink})
            if d:
                svg.load(d.split("</svg>")[0].encode() + b"</svg>")
        return r

    def html(self, r):
        D = self.D
        fl = r["flights"]
        flights = (f"{len(fl)} flights of " + " and ".join(
            str(f["risers"]) for f in fl) + " risers, "
            f"{r['landings']} landing{'s' if r['landings'] > 1 else ''} "
            f"{D(r['landing_depth'])} deep" if r["landings"] else "")
        if r["auto_landings"]:
            flights += (f" (added: one flight may rise at most "
                        f"{D(r['rules']['flight_rise_max'])})")
        rows = [
            ("", r["code"], r["layout_name"].lower()),
            ("", flights and "", ""),
            ("", D(r["run"]), f"total run ({r['treads']} treads × "
             f"{D(r['tread'])})"),
            ("", f"{D(r['length'])} × {D(r['depth'])}",
             "footprint (length × width)"),
            ("", f"{r['angle']:.1f}°", "stair angle"),
            ("", D(r["opening_needed"]), f"stairwell opening needed for "
             f"{D(r['headroom'])} headroom ({D(r['floor_thick'])} floor)"),
            ("", f"{r['stringers']}", f"stringers, {r['stringer_stock']}' "
             f"boards ({D(r['stringer_line'])} along the nosings)"),
            ("", D(r["throat"]), "of stringer left below the notches"),
            ("", D(r["first_riser_cut"]), "first riser on the stringer "
             "(one tread thickness off)"),
            ("", D(r["step_on_stringer"]), "between marks on the stringer "
             "edge, from one zero at the bottom"),
        ]
        if flights:
            rows[1] = ("", f"{len(fl)}", flights.split(" ", 1)[1])
        head = (f"{r['risers']} risers of {D(r['riser'])}, "
                f"{r['treads']} treads of {D(r['tread'])}")
        out = self.mat(head, rows)
        marks = " · ".join(D(m) for m in r["marks"][:16])
        if marks:
            out += (f"<br><small style='color:gray'>Marks from the bottom: "
                    f"{marks}</small>")
        sign = {True: "<span style='color:#2f9e44'>✓</span>",
                False: "<span style='color:#e03131'>✗</span>",
                None: "<span style='color:gray'>•</span>"}
        out += ("<br><b>Code check</b><table>" + "".join(
            f"<tr><td style='padding-right:6px'>{sign[ok]}</td><td>{what}"
            f"</td><td style='color:gray;padding-left:8px'>{ref}</td></tr>"
            for ok, what, ref in r["checks"]) + "</table>")
        if r["advice"]:
            out += "<small style='color:gray'>" + " ".join(r["advice"]) + \
                "</small><br>"
        out += ("<small style='color:gray'>Model codes (2021/2024 IRC and "
                "IBC); the local code and its amendments decide. Not a "
                "structural design.</small>")
        return out

    def text(self):
        try:
            r = self.plan()
        except ValueError as e:
            return f"Stairs - {e}"
        D = self.D
        lines = [f"Stairs - {r['risers']} risers of {D(r['riser'])}, "
                 f"{r['treads']} treads of {D(r['tread'])} ({r['code']}, "
                 f"{r['layout_name'].lower()})",
                 f"Total run {D(r['run'])}; footprint {D(r['length'])} x "
                 f"{D(r['depth'])}; angle {r['angle']:.1f} deg",
                 f"Stairwell opening {D(r['opening_needed'])}; "
                 f"{r['stringers']} stringers, {r['stringer_stock']}' boards"]
        for ok, what, ref in r["checks"]:
            mark = {True: "OK", False: "FAILS", None: "Note"}[ok]
            lines.append(f"{mark}: {what} ({ref})")
        return "\n".join(lines)


class TriangleTab(_GeoTab):
    """A right triangle from any two sides or a side and pitch/angle -
    roof slopes, ramps, braces and squaring a layout (3-4-5)."""
    TITLE = "Right Triangle"
    HOW = [("Rise and run", ("rise", "run")),
           ("Run and pitch", ("run", "pitch")),
           ("Run and angle", ("run", "angle")),
           ("Rise and diagonal", ("rise", "diag")),
           ("Run and diagonal", ("run", "diag"))]

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        self.how = _combo([(n, i) for i, (n, _k) in enumerate(self.HOW)])
        self.form.addRow("Know", self.how)
        self.pitch = _spin(6, " in 12", 48, 2)
        self.angle = _spin(30, "°", 89.99, 2)
        self._rows_in((
            self._len("rise", "len", "Rise", "4"),
            self._len("run", "len", "Run", "8"),
            self._len("diag", "len", "Diagonal", "10"),
            ("pitch", "Pitch", self.pitch),
            ("angle", "Angle from level", self.angle)))
        self.how.currentIndexChanged.connect(self._how_changed)
        self._how_changed()

    def _how_changed(self, *_):
        self._show(self.HOW[self.how.currentData()][1])
        self.update()

    def result(self):
        keys = self.HOW[self.how.currentData()][1]
        kw = {}
        for k in keys:
            if k == "pitch":
                kw["pitch"] = self.pitch.value()
            elif k == "angle":
                kw["angle"] = self.angle.value()
            else:
                kw[{"diag": "diagonal"}.get(k, k)] = self.inches(k)
        return gc.triangle(**kw)

    def html(self, r):
        return self.mat(
            f"Diagonal {self.D(r['diagonal'])}",
            [("", self.D(r["rise"]), "rise"),
             ("", self.D(r["run"]), "run"),
             ("", f"{r['pitch']:.2f} in 12", "pitch"),
             ("", f"{r['angle']:.2f}° / {r['other_angle']:.2f}°",
              "angles"),
             ("", self.A(r["area_sf"]), "area of the triangle")],
            "Squaring a layout: the diagonal of a rectangle is the "
            "diagonal here with its two sides as rise and run.")


class RafterTab(_GeoTab):
    """A common rafter's length, with overhang, and its cut angles."""
    TITLE = "Rafter"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        self.pitch = _spin(6, " in 12", 48, 2)
        self._rows_in((
            self._len("span", "len", "Building width (span)", "24"),
            ("pitch", "Pitch", self.pitch),
            self._len("over", "small", "Overhang (level)", "12"),
            self._len("ridge", "small", "Ridge board thickness", "1-1/2")))
        self.update()

    def result(self):
        return gc.rafter(self.inches("span") / 2, self.pitch.value(),
                         self.inches("over"), self.inches("ridge"))

    def html(self, r):
        return self.mat(
            f"Rafter {self.D(r['length'])} long",
            [("", self.D(r["body"]), "ridge to wall (plumb cut to "
              "birdsmouth)"),
             ("", self.D(r["tail"]), "tail (overhang)"),
             ("", self.D(r["rise"]), "rise to the ridge"),
             ("", f"{r['plumb_angle']:.1f}°", "plumb cut angle"),
             ("", f"{r['seat_angle']:.1f}°", "seat cut angle"),
             ("", self.D(r["per_foot"]), "rafter length per foot of run")],
            "Lengths are along the rafter's measuring line, before fascia "
            "and ridge cuts. Buy the next stock length up.")


class CircleTab(_GeoTab):
    """A circle, or a curve from its chord and rise or radius and angle."""
    TITLE = "Circles & Arcs"
    HOW = [("Circle from diameter", "diameter"),
           ("Circle from circumference", "circumference"),
           ("Curve from chord and rise", "chord"),
           ("Curve from radius and angle", "radius")]

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        self.how = _combo(self.HOW)
        self.form.addRow("Know", self.how)
        self.angle = _spin(90, "°", 360, 2)
        self._rows_in((
            self._len("diameter", "len", "Diameter", "3"),
            self._len("circumference", "len", "Circumference", "10"),
            self._len("chord", "len", "Chord", "10"),
            self._len("arise", "len", "Rise at the middle", "1"),
            self._len("radius", "len", "Radius", "5"),
            ("angle", "Angle turned", self.angle)))
        self.how.currentIndexChanged.connect(self._how_changed)
        self._how_changed()

    def _how_changed(self, *_):
        h = self.how.currentData()
        self._show({"diameter": ("diameter",),
                    "circumference": ("circumference",),
                    "chord": ("chord", "arise"),
                    "radius": ("radius", "angle")}[h])
        self.update()

    def result(self):
        h = self.how.currentData()
        if h == "diameter":
            return dict(gc.circle(diameter=self.inches("diameter")),
                        kind="circle")
        if h == "circumference":
            return dict(gc.circle(circumference=self.inches("circumference")),
                        kind="circle")
        if h == "chord":
            return dict(gc.arc_from_chord(self.inches("chord"),
                                          self.inches("arise")), kind="arc")
        return dict(gc.arc_from_radius(self.inches("radius"),
                                       self.angle.value()), kind="arc")

    def html(self, r):
        if r["kind"] == "circle":
            return self.mat(
                f"Area {self.A(r['area_sf'])}",
                [("", self.D(r["diameter"]), "diameter"),
                 ("", self.D(r["radius"]), "radius"),
                 ("", self.D(r["circumference"]), "circumference")])
        return self.mat(
            f"Curve {self.D(r['length'])} long",
            [("", self.D(r["radius"]), "radius"),
             ("", self.D(r["chord"]), "chord (straight width)"),
             ("", self.D(r["rise"]), "rise at the middle"),
             ("", f"{r['angle']:.2f}°", "angle turned"),
             ("", self.A(r["area_sf"]), "area between the curve and the "
              "chord")],
            "For a curved wall or form: mark the radius from a centre "
            "point, or lay out the chord and rise.")


class ListDialog:
    """My List on the desktop: the kept answers, with Copy All, Remove and
    Clear. (Built on first use so the web build never needs it.)"""

    def __new__(cls, parent=None):
        from PySide6.QtWidgets import (QApplication, QDialog,
                                       QDialogButtonBox, QLabel,
                                       QListWidget, QVBoxLayout)
        from ..engine import joblist

        d = QDialog(parent)
        d.setWindowTitle("My List")
        d.resize(520, 420)
        v = QVBoxLayout(d)
        v.addWidget(QLabel("Answers you added. Copy them all at once, for "
                           "an estimate, an email or a text."))
        lw = QListWidget()
        lw.setWordWrap(True)
        v.addWidget(lw, 1)

        def fill():
            lw.clear()
            for i, t in enumerate(joblist.load(), 1):
                lw.addItem(f"{i}. {t}")
            has = lw.count() > 0
            copy.setEnabled(has)
            clear.setEnabled(has)

        bb = QDialogButtonBox(QDialogButtonBox.Close)
        copy = bb.addButton("Copy All", QDialogButtonBox.ActionRole)
        rem = bb.addButton("Remove", QDialogButtonBox.ActionRole)
        clear = bb.addButton("Clear", QDialogButtonBox.ActionRole)
        copy.clicked.connect(
            lambda: QApplication.clipboard().setText(joblist.as_text()))
        rem.clicked.connect(lambda: (joblist.remove(lw.currentRow()), fill()))
        clear.clicked.connect(lambda: (joblist.clear(), fill()))
        bb.rejected.connect(d.reject)
        v.addWidget(bb)
        fill()
        d.list_widget = lw
        return d


class FenceTab(_GeoTab):
    """Posts, rails, boards and post-hole concrete for a board fence."""
    TITLE = "Fence"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QSpinBox
        self.gates = QSpinBox()
        self.gates.setRange(0, 20)
        self.gates.setValue(1)
        self.bag = _combo([("80 lb bags", 80), ("60 lb bags", 60),
                           ("50 lb bags", 50)])
        self._rows_in((
            self._len("length", "len", "Fence length", "150"),
            self._len("height", "len", "Height", "6"),
            self._len("spacing", "len", "Post spacing", "8"),
            ("gates", "Gates", self.gates),
            self._len("gate", "len", "Gate width", "4"),
            self._len("board", "small", "Board width", "5-1/2"),
            self._len("gap", "small", "Gap between boards", "0"),
            ("bag", "Post concrete", self.bag)))
        self.update()

    def result(self):
        from ..engine import outdoor
        return outdoor.fence(self.inches("length") / 12,
                             self.inches("height") / 12,
                             self.inches("spacing") / 12, self.gates.value(),
                             self.inches("gate") / 12, self.inches("board"),
                             self.inches("gap"), bag_lb=self.bag.currentData())

    def html(self, r):
        return self.mat(
            f"{r['posts']} posts, {r['boards']:,} boards",
            [("", f"{r['posts']}", f"posts, {self.D(r['post_length'] * 12)} "
              "long (4x4)"),
             ("", f"{r['rails']}", f"rails, {r['rails_per_section']} per "
              f"section ({r['sections']} sections)"),
             ("", f"{r['boards']:,}", f"boards, {self.D(r['board_height'] * 12)}"
              " tall, with 5% waste"),
             ("", f"{r['bags']}", f"bags of concrete ({r['bag_lb']} lb), holes "
              f"{self.D(r['hole_depth_in'])} deep"),
             ("", f"{r['nails']:,}", "nails or screws (2 per board per rail)"),
             ("", f"{r['gates']}",
              "gate kit" if r["gates"] == 1 else "gate kits")],
            "Call 811 before you dig. Post depth and footing follow the local "
            "code and frost line.")


class DeckTab(_GeoTab):
    """Joists, decking, screws, hangers and footings for a rectangular deck."""
    TITLE = "Deck"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        self.kind = _combo([("Attached to the house (ledger)", True),
                            ("Freestanding", False)])
        self.spacing = _combo([('16" o.c.', 16), ('12" o.c.', 12),
                               ('24" o.c.', 24)])
        self.blen = _combo([(f"{n}' boards", n) for n in (16, 12, 20, 10, 8)])
        self.pattern = _combo([("Straight", False), ("Diagonal", True)])
        self._rows_in((
            ("kind", "Deck", self.kind),
            self._len("length", "len", "Length (along the house)", "16"),
            self._len("width", "len", "Width (out from the house)", "12"),
            ("spacing", "Joist spacing", self.spacing),
            self._len("board", "small", "Deck board width", "5-1/2"),
            ("blen", "Board length", self.blen),
            ("pattern", "Pattern", self.pattern)))
        self.update()

    def result(self):
        from ..engine import outdoor
        return outdoor.deck(self.inches("length") / 12,
                            self.inches("width") / 12,
                            self.spacing.currentData(), self.inches("board"),
                            board_length=self.blen.currentData(),
                            attached=self.kind.currentData(),
                            diagonal=self.pattern.currentData())

    def html(self, r):
        return self.mat(
            f"{r['boards']:,} deck boards, {r['joists']} joists",
            [("", self.A(r["area_sf"]), "of deck"),
             ("", f"{r['joists']}", f"joists, {self.D(r['joist_length'] * 12)} "
              f"long, {self.spacing.currentText()}"),
             ("", f"{r['boards']:,}", f"deck boards, {r['board_length']}' long, "
              f"with {r['waste_pct']:g}% waste"),
             ("", f"{r['screws']:,}", "deck screws (2 per board per joist)"),
             ("", f"{r['hangers']}", "joist hangers"),
             ("", f"{r['beams']}", f"beam{'s' if r['beams'] > 1 else ''}, "
              f"{self.D(r['beam_length'] * 12)} long"),
             ("", f"{r['posts']}", "posts and footings"),
             ("", self.D(r["rim_lf"] * 12), "rim and end joists"),
             ("", self.D(r["ledger_lf"] * 12) if r["ledger_lf"] else "",
              "ledger board, bolted to the house")],
            "Quantities only: joist size, beam size and footing size follow "
            "the span tables and local code (IRC R507).")


class PaversTab(_GeoTab):
    """Pavers, compacted base, bedding sand and edging for a patio or walk."""
    TITLE = "Pavers"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        self.pattern = _combo([("Running bond", "running"),
                               ("Herringbone", "herringbone"),
                               ("Basketweave", "basketweave")])
        self.waste = _spin(10, " %", 50, 1)
        self._rows_in((
            self._len("area", "area", "Area", "300"),
            self._len("plen", "small", "Paver length", "8"),
            self._len("pwid", "small", "Paver width", "4"),
            self._len("joint", "small", "Joint", "1/8"),
            ("pattern", "Pattern", self.pattern),
            ("waste", "Waste", self.waste),
            self._len("base", "small", "Base depth", "6"),
            self._len("sand", "small", "Bedding sand", "1"),
            self._len("edge", "len", "Edge restraint", "70")))
        self.update()

    def result(self):
        from ..engine import paving
        return paving.pavers(self.val("area"), self.inches("plen"),
                             self.inches("pwid"), self.inches("joint"),
                             self.waste.value(), self.inches("base"),
                             self.inches("sand"), self.inches("edge") / 12,
                             self.pattern.currentData())

    def html(self, r):
        m = self.mode
        return self.mat(
            f"{r['pavers']:,} pavers",
            [("", f"{r['pavers']:,}", f"pavers ({r['per_sf']:.2f} per SF, "
              f"{r['waste_pct']:g}% waste)"),
             ("", cu.tons(r["base_tons"], m), f"crushed stone base "
              f"({cu.volume_cy(r['base_cy'], m)})"),
             ("", cu.tons(r["sand_tons"], m), f"bedding sand "
              f"({cu.volume_cy(r['sand_cy'], m)})"),
             ("", f"{r['edge_pieces']}" if r["edge_pieces"] else "",
              "8' pieces of edge restraint"),
             ("", f"{r['polymeric_bags']}", "bags of polymeric joint sand "
              "(50 lb)")],
            "Base and sand are compacted depths. Clay or wet soil may need "
            "more base: check the paver maker's guide.")


class ParkingTab(_GeoTab):
    """Sealcoat, crack filler and line striping for a parking lot."""
    TITLE = "Parking Lot"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QSpinBox

        def count(v, top=5000):
            s = QSpinBox()
            s.setRange(0, top)
            s.setValue(v)
            return s
        self.coats = count(2, 3)
        self.coats.setMinimum(1)
        self.cover = _spin(80, " SF / gal per coat", 500, 0)
        self.stalls = count(60)
        self.prows = count(4, 200)
        self.ada = count(3, 200)
        self.arrows = count(4, 200)
        self.paint = _spin(320, " LF / gal", 2000, 0)
        self._rows_in((
            self._len("area", "area", "Lot area", "20000"),
            ("coats", "Sealcoat coats", self.coats),
            ("cover", "Sealcoat coverage", self.cover),
            self._len("cracks", "len", "Cracks to fill", "400"),
            self._len("cw", "small", "Crack width", "1/2"),
            self._len("cd", "small", "Crack depth", "1/2"),
            ("stalls", "Parking stalls", self.stalls),
            ("prows", "Rows of stalls", self.prows),
            self._len("sline", "len", "Stall line length", "18"),
            self._len("extra", "len", "Other lines (crosswalks, fire lanes)",
                      "150"),
            ("paint", "Paint coverage (4\" line)", self.paint),
            ("ada", "Accessible stall symbols", self.ada),
            ("arrows", "Arrows", self.arrows)))
        self.update()

    def result(self):
        from ..engine import paving
        return paving.parking_lot(
            self.val("area"), self.coats.value(), self.cover.value(),
            self.stalls.value(), self.prows.value(),
            self.inches("sline") / 12, self.inches("extra") / 12,
            self.paint.value(), self.inches("cracks") / 12,
            self.inches("cw"), self.inches("cd"), self.ada.value(),
            self.arrows.value())

    def html(self, r):
        lf = (f"{r['stripe_lf'] * 0.3048:,.0f} m" if self.mode == cu.METRIC
              else f"{r['stripe_lf']:,.0f} LF")
        return self.mat(
            f"{r['seal_gal']:,} gal sealcoat, {r['paint_gal']} gal paint",
            [("", f"{r['seal_gal']:,}", f"gallons of sealcoat, {r['coats']} "
              f"coat{'s' if r['coats'] > 1 else ''} ({r['seal_pails']:,} "
              f"five-gallon pails or {r['seal_drums']} drums)"),
             ("", f"{r['filler_lb']:,.0f} lb" if r["filler_lb"] else "",
              f"hot-pour crack filler ({r['filler_boxes']} boxes of 30 lb)"),
             ("", lf if r["stripe_lf"] else "", f"of 4\" line ({r['lines']} "
              "stall lines plus the others)"),
             ("", f"{r['paint_gal']}" if r["paint_gal"] else "",
              "gallons of traffic paint"),
             ("", f"{r['ada_symbols']}" if r["ada_symbols"] else "",
              "accessible symbols (stencils)"),
             ("", f"{r['arrows']}" if r["arrows"] else "", "arrows")],
            "Coverage is a starting point: check the sealer's and paint's "
            "data sheets. Accessible stalls and signs follow the ADA "
            "Standards and the local code.")


class SidingTab(_GeoTab):
    """Siding squares, panels or boards, and the trim around them."""
    TITLE = "Siding"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QSpinBox
        from ..engine import exterior

        def count(v, top=200):
            s = QSpinBox()
            s.setRange(0, top)
            s.setValue(v)
            return s
        self.kind = _combo([(n, k) for k, (n, *_r) in exterior.KINDS.items()])
        self.gables = count(2, 20)
        self.openings = count(12)
        self.outside = count(4, 50)
        self.inside = count(0, 50)
        self.waste = _spin(10, " %", 50, 1)
        self._rows_in((
            ("kind", "Siding", self.kind),
            self._len("perim", "len", "Wall perimeter", "160"),
            self._len("height", "len", "Wall height", "9"),
            ("gables", "Gable ends", self.gables),
            self._len("gw", "len", "Gable width", "30"),
            self._len("gr", "len", "Gable rise", "7' 6\""),
            ("openings", "Windows and doors", self.openings),
            ("outside", "Outside corners", self.outside),
            ("inside", "Inside corners", self.inside),
            ("waste", "Waste", self.waste)))
        self.update()

    def result(self):
        from ..engine import exterior
        return exterior.siding(self.inches("perim") / 12,
                               self.inches("height") / 12,
                               self.gables.value(), self.inches("gw") / 12,
                               self.inches("gr") / 12, self.openings.value(),
                               outside_corners=self.outside.value(),
                               inside_corners=self.inside.value(),
                               kind=self.kind.currentData(),
                               waste_pct=self.waste.value())

    def html(self, r):
        return self.mat(
            f"{r['squares']:.1f} squares, {r['pieces']:,} pieces",
            [("", self.A(r["net_sf"]), "of wall to cover, less openings"),
             ("", f"{r['pieces']:,}", f"{r['name'].split(',')[0].lower()} "
              f"pieces, {r['piece_ft']:g}' long, with "
              f"{self.waste.value():g}% waste"),
             ("", f"{r['starter_pieces']}", "starter strip, 12' pieces"),
             ("", f"{r['j_pieces']}" if r["j_pieces"] else "",
              f"J-channel, 12-1/2' pieces ({r['j_lf']:,.0f} LF around "
              "openings and up the rakes)"),
             ("", f"{r['outside_posts']}" if r["outside_posts"] else "",
              "outside corner posts, 10'"),
             ("", f"{r['inside_posts']}" if r["inside_posts"] else "",
              "inside corner posts, 10'"),
             ("", f"{r['nails_lb']} lb", "siding nails")],
            "Openings count as 15 SF each, with 16 LF of J-channel. Soffit, "
            "fascia and house wrap are separate.")


class SpacingTab(_GeoTab):
    """Even spacing for balusters, pickets, slats, deck boards or studs, with
    marks from one zero (Dec 24)."""
    TITLE = "Spacing"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QSpinBox
        self.ends = _combo([("Between two posts (a gap at each end)", "posts"),
                            ("A member at each end (boards, slats)", "boards")])
        self.how = _combo([("Fewest members, every gap under the largest gap",
                            "gap"), ("A set number of members", "count")])
        self.count = QSpinBox()
        self.count.setRange(1, 2000)
        self.count.setValue(20)
        self.angle = _spin(0, "°", 60, 1)
        self._rows_in((
            ("ends", "Run", self.ends),
            self._len("length", "len", "Length (post to post, level)", "6"),
            self._len("member", "small", "Member width", "1-1/2"),
            ("how", "Work out", self.how),
            self._len("gap", "small", "Largest gap", "4"),
            ("count", "Members", self.count),
            ("angle", "Rail slope (0 = level; stairs about 35°)",
             self.angle)))
        self.how.currentIndexChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self, *_):
        hide = "gap" if self.how.currentData() == "count" else "count"
        self._show([k for k in ("ends", "length", "member", "how", "gap",
                                "count", "angle") if k != hide])
        self.update()

    def result(self):
        from ..engine import layout
        n = self.count.value() if self.how.currentData() == "count" else None
        return layout.spacing(self.inches("length"), self.inches("member"),
                              n, self.inches("gap"), self.ends.currentData(),
                              self.angle.value())

    def html(self, r):
        D = self.D
        rail = " along the rail" if r["along"] != 1 else ""
        out = self.mat(
            f"{r['count']} members, gaps of {D(r['gap'])}",
            [("", D(r["gap"]), f"between members ({r['gaps']} gaps, level)"),
             ("", D(r["rail_gap"]) if r["along"] != 1 else "",
              "gap measured along the rail"),
             ("", D(r["on_center"] * r["along"]), f"on center{rail}")],
            ("Every gap is under 4\": a 4\" sphere can't pass (guards, IRC "
             "R312.1.3 and IBC 1015.4). " if r["ok"] else
             "Gaps of 4\" or more: guards must stop a 4\" sphere (IRC "
             "R312.1.3, IBC 1015.4). ") + "Check the cut ends fit before "
            "fixing.")
        near = " · ".join(D(x) for x in r["near"][:40])
        more = " …" if r["count"] > 40 else ""
        out += (f"<br><b>Marks from zero{rail}</b> (near edge of each member)"
                f"<br><small>{near}{more}</small>")
        return out


class LumberTab(_GeoTab):
    """Board feet, and a cut list packed into stock lengths with the boards
    to buy (Dec 24)."""
    TITLE = "Lumber & Cut List"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QLineEdit
        from ..engine import layout
        self.size = _combo([(k, k) for k in ("2x4", "2x6", "2x8", "2x10",
                                             "2x12", "2x3", "4x4", "4x6",
                                             "6x6", "1x4", "1x6", "1x8",
                                             "1x10", "1x12")])
        self.cuts = QLineEdit("6 x 8' 6\", 4 x 32\", 2 x 10' 2\"")
        self.cuts.setToolTip("Quantity x length, separated by commas")
        self.stock = QLineEdit("8, 10, 12, 16")
        self.price = _spin(0, " $ / board ft", 100, 2)
        self._rows_in((
            ("size", "Board", self.size),
            ("cuts", "Cuts (qty x length, ...)", self.cuts),
            ("stock", "Stock lengths (ft)", self.stock),
            self._len("kerf", "small", "Saw kerf", "1/8"),
            ("price", "Price (optional)", self.price)))
        self._layout = layout
        self.update()

    def _len_in(self, text):
        from ..engine import ftin
        t = str(text).strip()
        if self.mode == cu.METRIC:
            try:
                return float(t) / 25.4            # a bare number is mm
            except ValueError:
                pass
        r = ftin.evaluate(t)
        if r["error"] or r["dim"] not in (0, 1):
            raise ValueError(f"Can't read the length {t!r}.")
        v = r["quantity"].v
        return v if r["dim"] == 1 else v          # a bare number: inches

    def result(self):
        lay = self._layout
        cuts = lay.parse_cuts(self.cuts.text(), self._len_in)
        try:
            stock = [float(x) for x in self.stock.text().replace(";", ",")
                     .split(",") if x.strip()]
        except ValueError:
            raise ValueError("Stock lengths: feet, separated by commas.")
        if self.mode == cu.METRIC:
            stock = [s / 0.3048 for s in stock]   # typed as metres
        r = lay.cut_list(cuts, stock or lay.STOCK_FT, self.inches("kerf"))
        t, w = (int(x) for x in self.size.currentData().split("x"))
        bf = sum(lay.board_feet(t, w, b["stock_in"] / 12) for b in r["boards"])
        return dict(r, bf=bf, cost=bf * self.price.value(), nominal=(t, w))

    def html(self, r):
        D = self.D
        size = self.size.currentData()
        shop = ", ".join(f"{n} × {D(s)}" for s, n in r["shopping"])
        rows = [("", f"{r['count']}", f"{size} boards to buy: {shop}"),
                ("", f"{r['bf']:,.1f}", "board feet"),
                ("", f"${r['cost']:,.2f}" if r["cost"] else "", "lumber"),
                ("", f"{r['waste_pct']:.1f}%", f"offcuts ({r['pieces']} cuts)")]
        out = self.mat(f"{r['count']} boards: {shop}", rows,
                       "Longest cuts first, each board bought as the shortest "
                       "stock length its cuts fit, with one kerf per cut.")
        plan = "".join(
            f"<tr><td style='padding-right:8px'><b>{D(b['stock_in'])}</b></td>"
            f"<td>{' + '.join(D(c) for c in b['cuts'])}</td>"
            f"<td style='color:gray;padding-left:8px'>offcut "
            f"{D(b['offcut'])}</td></tr>" for b in r["boards"][:60])
        return out + f"<br><b>Cutting plan</b><table>{plan}</table>"
