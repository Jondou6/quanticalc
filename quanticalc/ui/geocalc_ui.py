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
    ALL = ("code", "layout", "landings", "rise", "riser", "tread", "nosing",
           "thick", "width", "occ", "after", "landing", "floor", "opening",
           "space", "board", "spacing")

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from PySide6.QtWidgets import QSpinBox
        from ..engine import stairs as st
        self.code = _combo([(r["name"], k) for k, r in st.RULES.items()])
        self.shape = _combo([(n, k) for k, n in st.LAYOUTS.items()])
        self.landings = _combo([("Only where the code needs one", 0),
                                ("1 landing", 1), ("2 landings", 2)])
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
            ("landings", "Landings (straight)", self.landings),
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
        self.landings.currentIndexChanged.connect(self._refresh)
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
            from PySide6.QtWidgets import QComboBox
            # Dec 31: Side, Plan or 3D, one at a time
            self.view = QComboBox()
            self.view.addItems(["Side view", "Plan view", "3D view"])
            self.view.currentIndexChanged.connect(self.update)
            self.svg = QSvgWidget()
            self.svg.setMinimumHeight(320)
            self.v.insertWidget(1, self.view)
            self.v.insertWidget(2, self.svg)
        except (TypeError, AttributeError, ImportError):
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
        straight = self.shape.currentData() == "straight"
        one = (not straight) or self.landings.currentData() == 1
        self._show([k for k in self.ALL
                    if not (k == "occ" and not ibc)
                    and not (k == "landings" and not straight)
                    and not (k == "after" and not one)])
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
            self.inches("space") or None,
            self.landings.currentData() or None)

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
                parts = [x for x in d.split("</svg>") if x.strip()]
                view = getattr(self, "view", None)
                i = view.currentIndex() if view is not None else 0
                part = parts[min(max(i, 0), len(parts) - 1)]
                svg.load(part.encode() + b"</svg>")
                # keep the drawing's shape, not stretched to the widget
                import re
                m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', part)
                if m:
                    try:
                        from PySide6.QtCore import Qt
                        svg.renderer().setAspectRatioMode(Qt.KeepAspectRatio)
                    except (ImportError, AttributeError):
                        pass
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
        if len(fl) > 1:
            rows.insert(7, ("", " / ".join(f"{f['stock']}'" for f in fl),
                            "stringer boards, flight by flight"))
        out = self.mat(head, rows)
        if r["landing_list"]:
            out += "<br><b>Landings</b><table>" + "".join(
                f"<tr><td style='padding-right:8px'>{i}</td><td>after riser "
                f"{l['after']}: walking surface <b>{D(l['height'])}</b> up "
                f"(frame top {D(l['frame'])}), {D(l['width'])} × "
                f"{D(l['depth'])}</td></tr>"
                for i, l in enumerate(r["landing_list"], 1)) + "</table>"
        out += (f"<small style='color:gray'>Plus clear floor at the top and "
                f"bottom, at least {D(r['end_depth'])} deep: "
                f"{D(r['length_with_ends'])} overall.</small>")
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
        self._lay = layout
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
        lay = self._lay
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


def _stairs_work(self):
    import math
    p = self.plan()
    D = self.D
    r = p["rules"]
    try:
        most = self.inches("riser") or r["riser_max"]
    except (ValueError, KeyError):
        most = r["riser_max"]
    most = min(most, r["riser_max"])
    steps = [
        (f"Risers: {D(p['rise'])} floor to floor ÷ {D(most)} "
         f"largest riser = {p['rise'] / most:.2f}, rounded up = "
         f"{p['risers']}", f"{p['short']} {r['sec'].get('riser', '')}".strip()),
        (f"Each riser: {D(p['rise'])} ÷ {p['risers']} = {p['riser']:.3f}\" "
         f"({D(p['riser'])})", ""),
        (f"Treads: one fewer than risers in each flight = {p['treads']}", ""),
        (f"Run: {p['treads']} × {D(p['tread'])} = {D(p['run'])}", ""),
        (f"Angle: atan({p['riser']:.3f} ÷ {p['tread']:g}) = "
         f"{p['angle']:.1f}°", ""),
        (f"Stringer: √(rise² + run²) of each flight; longest "
         f"{D(max(f['line'] for f in p['flights']))}, plus the board depth "
         f"for the cuts → {p['stringer_stock']}' stock", ""),
        (f"Throat: {D(p['board_depth'])} board − {D(p['notch'])} notch "
         f"(riser × tread ÷ their diagonal) = {D(p['throat'])}", ""),
        (f"Opening: where the nosing line comes within {D(p['headroom'])} "
         f"headroom of the floor above ({D(p['floor_thick'])} thick) = "
         f"{D(p['opening_needed'])}", ""),
        (f"Comfort: 2 × riser + tread = {p['comfort']:.2f}\" (about 24\" "
         "to 25\" feels right)", "Rule of thumb")]
    if p["landing_list"]:
        steps.append((f"Landings: {len(p['landing_list'])}, each at least "
                      f"{D(p['landing_list'][0]['depth'])} deep", ""))
    return steps


StairsTab.work = _stairs_work


class RampTab(_GeoTab):
    """An accessible ramp to the 2010 ADA Standards and IBC 1012: runs,
    landings, footprint, handrails and a code check, with a drawing."""
    TITLE = "Ramp (ADA)"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from ..engine import access as ac
        self.slope = _combo([(n, k) for k, (_r, _c, n) in ac.SLOPES.items()])
        self.shape = _combo([(n, k) for k, n in ac.RAMP_LAYOUTS.items()])
        self._rows_in((
            self._len("rise", "small", "Total rise", "30"),
            ("slope", "Slope", self.slope),
            ("shape", "Layout", self.shape),
            self._len("width", "small", "Clear width (between handrails)", "36"),
            self._len("landing", "small", "Landing length", "60"),
            self._len("space", "len", "Space available (0 = any)", "0")))
        self._ac = ac
        self.svg = None
        try:
            from PySide6.QtSvgWidgets import QSvgWidget
            self.svg = QSvgWidget()
            self.svg.setMinimumHeight(160)
            self.v.insertWidget(1, self.svg)
        except (ImportError, TypeError, AttributeError):
            self.svg = None
        self.update()

    def result(self):
        return self._ac.ramp(self.inches("rise"), self.slope.currentData(),
                             self.inches("width"), self.shape.currentData(),
                             self.inches("landing"),
                             self.inches("space") or None)

    def diagram(self, colors=None):
        try:
            return self._ac.ramp_diagram(self.result(), self.D, colors)
        except (ValueError, ZeroDivisionError):
            return ""

    def update(self, *_):
        r = super().update()
        svg = getattr(self, "svg", None)
        if svg is not None:
            try:
                ink = svg.palette().windowText().color().name()
            except AttributeError:
                ink = "#888888"
            d = self.diagram({"text": ink})
            if d:
                svg.load(d.encode())
        return r

    def html(self, r):
        D = self.D
        out = self.mat(
            f"{r['runs']} run{'s' if r['runs'] > 1 else ''} of "
            f"{D(r['run_len'])}, {r['mid_landings']} landing"
            f"{'' if r['mid_landings'] == 1 else 's'} between",
            [("", r["slope_name"], ""),
             ("", f"{r['percent']:.2f}%", f"slope ({r['angle']:.2f}°)"),
             ("", D(r["run_rise"]), "rise per run (30\" at most)"),
             ("", f"{D(r['length'])} × {D(r['depth'])}",
              f"footprint, {r['layout_name'].lower()}, without the top and "
              "bottom landings"),
             ("", D(r["total_len"]), "of ramp and landings unfolded, with 60\" "
              "landings at the top and bottom"),
             ("", D(r["mid_len"]) if r["mid_landings"] else "",
              "each landing between runs"),
             ("", D(r["rail_lf"]) if r["rail_lf"] else "",
              "of handrail, both sides, with the 12\" extensions")])
        sign = {True: "<span style='color:#2f9e44'>✓</span>",
                False: "<span style='color:#e03131'>✗</span>",
                None: "<span style='color:gray'>•</span>"}
        out += ("<br><b>Code check</b><table>" + "".join(
            f"<tr><td style='padding-right:6px'>{sign[ok]}</td><td>{what}"
            f"</td><td style='color:gray;padding-left:8px'>{ref}</td></tr>"
            for ok, what, ref in r["checks"]) + "</table>")
        return out + ("<small style='color:gray'>2010 ADA Standards and IBC "
                      "1012. Some states require more (48\" exterior ramps); "
                      "the local code decides.</small>")

    def text(self):
        try:
            r = self.result()
        except ValueError as e:
            return f"Ramp - {e}"
        D = self.D
        lines = [f"Ramp (ADA) - {r['runs']} runs of {D(r['run_len'])} at "
                 f"{r['slope']}, {r['mid_landings']} landings between; "
                 f"{D(r['total_len'])} overall unfolded"]
        for ok, what, ref in r["checks"]:
            lines.append(f"{ {True: 'OK', False: 'FAILS', None: 'Note'}[ok]}: "
                         f"{what} ({ref})")
        return "\n".join(lines)


class EgressTab(_GeoTab):
    """Means of egress to the IBC: occupant load from the spaces, egress
    width, exits, exit separation and travel distance."""
    TITLE = "Egress"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from ..engine import access as ac
        self._ac = ac
        items = [(n, k) for k, (n, *_r) in ac.FUNCTIONS.items()]
        self.funcs = [_combo(items) for _ in range(3)]
        self.funcs[1].setCurrentIndex(
            list(ac.FUNCTIONS).index("assembly_tables"))  # restaurant
        self.funcs[2].setCurrentIndex(list(ac.FUNCTIONS).index("storage"))
        self.spk = _combo([("Sprinklered throughout (NFPA 13)", True),
                           ("Not sprinklered", False)])
        self.voice = _combo([("No voice alarm system", False),
                             ("Emergency voice/alarm system", True)])
        rows = []
        defaults = ("12000", "1500", "0")
        for i in range(3):
            rows.append((f"f{i}", f"Space {i + 1}", self.funcs[i]))
            rows.append(self._len(f"a{i}", "area", f"Space {i + 1} area",
                                  defaults[i]))
        rows += [("spk", "Sprinklers", self.spk), ("voice", "Alarm", self.voice),
                 self._len("blen", "len", "Building length (for separation)", "150"),
                 self._len("bwid", "len", "Building width", "80")]
        self._rows_in(rows)
        self.update()

    def result(self):
        spaces = [(self.funcs[i].currentData(), self.val(f"a{i}"))
                  for i in range(3)]
        return self._ac.egress(spaces, self.spk.currentData(),
                               self.voice.currentData(), self.inches("blen") / 12,
                               self.inches("bwid") / 12)

    def html(self, r):
        D = self.D
        sp = "".join(
            f"<tr><td style='padding-right:8px'>{s['name']}</td>"
            f"<td align='right'>{self.A(s['area'])}</td>"
            f"<td style='padding-left:8px'>÷ {s['factor']} {s['kind']}</td>"
            f"<td align='right' style='padding-left:8px'><b>{s['load']}</b></td></tr>"
            for s in r["spaces"])
        rows = [
            ("", f"{r['exits']}", "exits or exit access doorways at least "
             "(IBC 1006.3.3: 2 up to 500 people, 3 up to 1,000, 4 above)"),
            ("", D(r["stair_need"]), f"total stair width: {r['load']} × "
             f"{r['stair_factor']}\" = {D(r['stair_width'])}, but at least "
             f"{D(r['min_stair'])} (IBC 1005.3.1, 1011.2)"),
            ("", D(r["corridor_need"]), f"total door and corridor width: "
             f"{r['load']} × {r['other_factor']}\" = {D(r['other_width'])}, "
             f"corridors at least {D(r['min_corridor'])} (IBC 1005.3.2, 1020.3)"),
            ("", D(r["per_exit_door"]), "clear width per exit door, split "
             "evenly (32\" clear at least, IBC 1010.1.1)"),
            ("", f"{r['separation']:.0f}'" if r["separation"] else "",
             f"between two exits at least: {'1/3' if r['sprinklered'] else '1/2'}"
             f" of the {r['diagonal']:.0f}' diagonal (IBC 1007.1.1)"),
            ("", f"{r['travel']}'", "exit access travel distance at most, for "
             f"group {', '.join(r['groups'])} (IBC Table 1017.2)")]
        out = self.mat(f"{r['load']} occupants, {r['exits']} exits", rows)
        out += ("<br><b>Occupant load</b> (IBC Table 1004.5)<table>" + sp +
                "</table>")
        notes = []
        if r["single_exit_maybe"]:
            notes.append("With 49 or fewer people a single exit may be "
                         "allowed (IBC 1006.2.1 and 1006.3.3), depending on "
                         "the occupancy and the common path of travel.")
        if r["reduced"]:
            notes.append("Width factors reduced for a sprinklered building "
                         "with an emergency voice/alarm system.")
        notes.append("Each story is figured on its own; doors, stairs and "
                     "corridors must keep at least half the capacity if one "
                     "exit is lost (IBC 1005.5). A design professional and "
                     "the building official confirm egress.")
        return out + "<small style='color:gray'>" + " ".join(notes) + "</small>"


class RetainingTab(_GeoTab):
    """Retaining walls (Dec 24): segmental block, CMU or poured concrete,
    with the base, drainage, geogrid or footing and steel, and the code
    lines for when it needs a permit, an engineer or a guard."""
    TITLE = "Retaining Wall"
    COMMON = ("type", "length", "exposed", "surcharge", "terraced", "waste")
    BY_TYPE = {
        "srw": ("block", "buried", "cap"),
        "cmu": ("unit", "below", "fw", "ft", "vbar", "vsp", "hbar", "hsp",
                "grout"),
        "concrete": ("stem", "below", "fw", "ft", "vbar", "vsp", "hbar",
                     "hsp", "key"),
    }

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        from ..engine import retaining as rw
        self._rw = rw
        self.type = _combo([(n, k) for k, n in rw.WALL_TYPES.items()])
        self.block = _combo([(v[0], k) for k, v in rw.SRW.items()])
        self.block.setCurrentIndex(1)
        self.unit = _combo([(u, u) for u in ("8x8x16 CMU", "10x8x16 CMU",
                                             "12x8x16 CMU", "6x8x16 CMU")])
        bars = [(f"#{b}", b) for b in (4, 5, 6, 7, 8)]
        self.vbar, self.hbar = _combo(bars), _combo(bars)
        self.vbar.setCurrentIndex(1)
        self.grout = _combo([("Every cell (solid)", "solid"),
                             ("Cells at 16\"", 16), ("Cells at 24\"", 24),
                             ("Cells at 32\"", 32), ("Cells at 48\"", 48)])
        yes_no = [("No", False), ("Yes", True)]
        self.cap = _combo([("Yes", True), ("No", False)])
        self.key = _combo(yes_no)
        self.surcharge = _combo(yes_no)
        self.terraced = _combo(yes_no)
        self.waste = _spin(5, " %", 50, 1)
        self._rows_in((
            ("type", "Wall", self.type),
            self._len("length", "len", "Wall length", "50"),
            self._len("exposed", "small", "Height above grade", "36"),
            ("block", "Block", self.block),
            self._len("buried", "small", "Buried (0 = a course or 1\"/ft + 6\")", "0"),
            ("cap", "Caps", self.cap),
            ("unit", "Block", self.unit),
            self._len("stem", "small", "Stem thickness", "8"),
            self._len("below", "small", "Wall below grade (to the footing)", "12"),
            self._len("fw", "small", "Footing width (0 = rule of thumb)", "0"),
            self._len("ft", "small", "Footing thickness (0 = rule of thumb)", "0"),
            ("vbar", "Vertical bars", self.vbar),
            self._len("vsp", "small", "Vertical spacing", "16"),
            ("hbar", "Horizontal bars", self.hbar),
            self._len("hsp", "small", "Horizontal spacing", "16"),
            ("grout", "Grout", self.grout),
            ("key", "Shear key", self.key),
            ("surcharge", "Holds a surcharge (slope, driveway, building)",
             self.surcharge),
            ("terraced", "Another wall above or below", self.terraced),
            ("waste", "Waste", self.waste)))
        self.svg = None
        try:
            from PySide6.QtSvgWidgets import QSvgWidget
            self.svg = QSvgWidget()
            self.svg.setMinimumHeight(180)
            self.v.insertWidget(1, self.svg)
        except (ImportError, TypeError, AttributeError):
            self.svg = None
        self.type.currentIndexChanged.connect(self._refresh)
        self._refresh()

    def _refresh(self, *_):
        t = self.type.currentData()
        self._show(list(self.COMMON[:3]) + list(self.BY_TYPE[t])
                   + list(self.COMMON[3:]))
        self.update()

    def result(self):
        rw, t = self._rw, self.type.currentData()
        common = dict(length_ft=self.inches("length") / 12,
                      exposed_in=self.inches("exposed"),
                      waste_pct=self.waste.value(),
                      surcharge=self.surcharge.currentData(),
                      terraced=self.terraced.currentData())
        if t == "srw":
            return rw.srw(block=self.block.currentData(),
                          buried_in=self.inches("buried") or None,
                          cap=self.cap.currentData(), **common)
        steel = dict(below_in=self.inches("below"),
                     footing_w=self.inches("fw") or None,
                     footing_t=self.inches("ft") or None,
                     vert_bar=self.vbar.currentData(),
                     vert_sp=self.inches("vsp"),
                     horiz_bar=self.hbar.currentData(),
                     horiz_sp=self.inches("hsp"))
        if t == "cmu":
            return rw.cmu(unit=self.unit.currentData(),
                          grout=self.grout.currentData(), **steel, **common)
        return rw.concrete(stem_t=self.inches("stem"),
                           key=self.key.currentData(), **steel, **common)

    def diagram(self, colors=None):
        try:
            return self._rw.section(self.result(), self.D, colors)
        except (ValueError, ZeroDivisionError):
            return ""

    def update(self, *_):
        r = super().update()
        svg = getattr(self, "svg", None)
        if svg is not None:
            try:
                ink = svg.palette().windowText().color().name()
            except AttributeError:
                ink = "#888888"
            d = self.diagram({"text": ink})
            if d:
                svg.load(d.encode())
        return r

    def _cy(self, c):
        if self.mode == cu.METRIC:
            return f"{c['cy_with_waste'] * 0.764555:,.2f} m³"
        return f"{c['cy_with_waste']:,.2f} CY"

    def _wt(self, tons):
        return (f"{tons * 0.907185:,.1f} t" if self.mode == cu.METRIC
                else f"{tons:,.1f} tons")

    def _lf(self, inches):
        return self.L(inches / 12)

    def _rows(self, r):
        D = self.D
        if r["type"] == "srw":
            rows = [("", f"{r['blocks_with_waste']:,}",
                     f"{r['block_name']} ({r['courses']} courses × "
                     f"{r['per_course']}, {self.waste.value():g}% waste)")]
            if r["caps"]:
                rows.append(("", f"{r['caps_with_waste']:,}", "cap units"))
            rows += [("", self._cy(r["base"]), f"crushed stone base "
                      f"({self._wt(r['base_tons'])}), {D(r['base_width'])} wide "
                      f"× {D(self._rw.BASE_DEPTH_IN)} deep, compacted"),
                     ("", self._cy(r["drain"]), "clean drainage stone behind "
                      f"the wall ({self._wt(r['drain_tons'])}), "
                      f"{D(self._rw.DRAIN_ZONE_IN)} wide"),
                     ("", self.L(r["pipe_lf"]), "4\" perforated drain pipe"),
                     ("", D(r["buried"]), f"buried; {D(r['total'])} of block "
                      "in all"),
                     ("", self._cy(r["excavation"]), "trench to dig (about)")]
            if r["grid_layers"]:
                rows.append(("", f"{r['grid_layers']} layers",
                             f"geogrid, {D(r['grid_len'])} long "
                             f"({self.A(r['grid_sf'])}, about "
                             f"{r['grid_rolls']} roll(s)): the maker's chart "
                             "or an engineer sets the real layout"))
            return rows
        st = r["steel"]
        rows = []
        if r["type"] == "cmu":
            m = r["masonry"]
            rows += [("", f"{m['units_with_waste']:,}",
                      f"{r['unit']} block ({self.A(m['net_sf'])} of wall)"),
                     ("", f"{m['mortar_bags']:,}", "bags of masonry cement, "
                      f"{m['sand_tons']:g} tons of sand"),
                     ("", f"{m['grout']['order_cy']:g} CY" if self.mode !=
                      cu.METRIC else self._cy(m["grout"]), "grout"),
                     ("", self._cy(r["footing"]), "footing concrete")]
        else:
            rows += [("", self._cy(r["concrete"]), f"concrete in all, order "
                      f"{r['concrete']['order_cy']:g} CY" if self.mode !=
                      cu.METRIC else "concrete in all"),
                     ("", self._cy(r["stem_concrete"]),
                      f"stem, {D(r['stem_t'])} thick"),
                     ("", self._cy(r["footing_concrete"]), "footing"
                      + (" and shear key" if r["key"] else "")),
                     ("", self.A(r["form_sf"]), "of forms (both faces)")]
        n, ln, bar, sp = st["vert"]
        hn, hl, hbar, hsp = st["horiz"]
        rows += [("", f"{D(r['footing_w'])} × {D(r['footing_t'])}",
                  "footing" + (" (rule-of-thumb start, about 0.6 × height "
                               "wide: an engineer sizes it)"
                               if r["proportions"] else "")),
                 ("", f"{n} × #{bar}", f"verticals at {D(sp)}, {D(ln)} long "
                  "with the hook into the footing"),
                 ("", f"{hn} × #{hbar}", f"horizontals at {D(hsp)}, "
                  f"{D(hl)} each with laps"),
                 ("", f"{st['lb']:,.0f} lb" if self.mode != cu.METRIC else
                  f"{st['lb'] * 0.453592:,.0f} kg",
                  f"rebar in all with the footing bars ({self.L(st['lf'] )})"),
                 ("", self._cy(r["drain"]), "clean drainage stone "
                  f"({self._wt(r['drain_tons'])}) and "
                  f"{self.L(r['pipe_lf'])} of 4\" perforated drain")]
        return rows

    def html(self, r):
        head = (f"{r['type_name']}: {self.L(r['length'] / 12)} × "
                f"{self.D(r['exposed'])} above grade")
        out = self.mat(head, self._rows(r))
        sign = {True: "<span style='color:#2f9e44'>✓</span>",
                False: "<span style='color:#e03131'>✗</span>",
                None: "<span style='color:gray'>•</span>"}
        out += ("<br><b>Code check</b><table>" + "".join(
            f"<tr><td style='padding-right:6px'>{sign[ok]}</td><td>{what}"
            f"</td><td style='color:gray;padding-left:8px'>{ref}</td></tr>"
            for ok, what, ref in r["checks"]) + "</table>")
        return out + ("<small style='color:gray'>A materials take-off, not a "
                      "design. Wall stability, footing and steel come from "
                      "an engineer or the block maker's charts.</small>")

    def text(self):
        try:
            r = self.result()
        except ValueError as e:
            return f"Retaining Wall - {e}"
        lines = [f"Retaining Wall - {r['type_name']}, {self.L(r['length'] / 12)}"
                 f" x {self.D(r['exposed'])} above grade"]
        for _b, val, what in self._rows(r):
            lines.append(f"{val}: {what}")
        for ok, what, ref in r["checks"]:
            lines.append(f"{ {True: 'OK', False: 'FAILS', None: 'Note'}[ok]}: "
                         f"{what} ({ref})")
        return "\n".join(lines)



def _ramp_work(self):
    r = self.result()
    D = self.D
    ac = self._ac
    steps = [
        (f"Runs: {D(r['rise'])} rise ÷ 30\" most per run = "
         f"{r['rise'] / ac.RAMP_RISE_MAX:.2f}, rounded up = {r['runs']}",
         "ADA 405.6"),
        (f"Each run rises {D(r['rise'])} ÷ {r['runs']} = {D(r['run_rise'])}", ""),
        (f"Each run is {D(r['run_rise'])} × {r['ratio']:g} (slope {r['slope']})"
         f" = {D(r['run_len'])} long", "ADA 405.2"),
        (f"Landings between runs: {r['runs']} − 1 = {r['mid_landings']}, "
         f"each {D(r['mid_len'])}", "ADA 405.7"),
        (f"Unfolded: {r['runs']} × {D(r['run_len'])} + {r['mid_landings']} × "
         f"{D(r['mid_len'])} + 2 × 60\" top and bottom landings = "
         f"{D(r['total_len'])}", "")]
    if r["handrails"]:
        steps.append((f"Handrail: 2 sides × (each run's sloped length + 12\" "
                      f"at each end) = {D(r['rail_lf'])}", "ADA 505.10"))
    return steps


RampTab.work = _ramp_work


def _egress_work(self):
    r = self.result()
    D = self.D
    steps = [(f"{s['name']}: {s['area']:,.0f} SF ÷ {s['factor']} {s['kind']} = "
              f"{s['area'] / s['factor']:.1f}, rounded up = {s['load']} people",
              "IBC Table 1004.5") for s in r["spaces"]]
    steps += [
        (f"Occupant load: {' + '.join(str(s['load']) for s in r['spaces'])} = "
         f"{r['load']}", "IBC 1004.1.2"),
        (f"Stairs: {r['load']} × {r['stair_factor']}\" = "
         f"{r['stair_width']:.1f}\", at least {D(r['min_stair'])}", "IBC 1005.3.1"),
        (f"Doors and corridors: {r['load']} × {r['other_factor']}\" = "
         f"{r['other_width']:.1f}\"", "IBC 1005.3.2"),
        (f"Exits: {r['load']} people → {r['exits']}", "IBC 1006.3.3")]
    if r["diagonal"]:
        steps.append((f"Separation: {r['diagonal']:.0f}' diagonal ÷ "
                      f"{3 if r['sprinklered'] else 2} = {r['separation']:.0f}'",
                      "IBC 1007.1.1"))
    steps.append((f"Travel distance: the least of group "
                  f"{', '.join(r['groups'])} "
                  f"{'with' if r['sprinklered'] else 'without'} sprinklers = "
                  f"{r['travel']}'", "IBC Table 1017.2"))
    return steps


EgressTab.work = _egress_work


def _retaining_work(self):
    r = self.result()
    D = self.D
    rw = self._rw
    L = r["length"]
    if r["type"] == "srw":
        name, bl, bh, bd, _g = rw.SRW.get(self.block.currentData(),
                                         rw.SRW["standard"])
        steps = [
            (f"Block height in all: {D(r['exposed'])} above grade + "
             f"{D(r['buried'])} buried = {D(r['total'])}", ""),
            (f"Courses: {D(r['total'])} ÷ {D(bh)} block = "
             f"{r['total'] / bh:.2f}, rounded up = {r['courses']}", ""),
            (f"Per course: {D(L)} ÷ {D(bl)} = {L / bl:.2f}, rounded up = "
             f"{r['per_course']}", ""),
            (f"Blocks: {r['courses']} × {r['per_course']} = {r['blocks']}, + "
             f"{self.waste.value():g}% waste = {r['blocks_with_waste']}", ""),
            (f"Base: {D(L)} × {D(r['base_width'])} × "
             f"{D(rw.BASE_DEPTH_IN)} = {r['base']['cf']:.1f} cu ft = "
             f"{r['base']['cy']:.2f} CY (× {rw.STONE_TONS_PER_CY} tons/CY)", ""),
            (f"Drain stone: {D(L)} × {D(rw.DRAIN_ZONE_IN)} × {D(r['total'])} = "
             f"{r['drain']['cy']:.2f} CY", "")]
        if r["grid_layers"]:
            steps.append((f"Geogrid: a layer about every "
                          f"{D(rw.GRID_EVERY_IN)} above the first course = "
                          f"{r['grid_layers']}, each the larger of 0.6 × "
                          f"{D(r['total'])} or 4' = {D(r['grid_len'])}", "Maker"))
        return steps
    st = r["steel"]
    n, ln, bar, sp = st["vert"]
    steps = [(f"Wall height: {D(r['exposed'])} above grade + {D(r['below'])} "
              f"below = {D(r['stem'])}", "")]
    if r["proportions"]:
        h = r["stem"] + 12
        steps.append((f"Footing (rule of thumb): 0.6 × {D(h)} (wall + a 12\" "
                      f"footing) → {D(r['footing_w'])} wide (24\" least), "
                      f"{D(h)} ÷ 10 → {D(r['footing_t'])} thick (10\" least)",
                      "Rule of thumb"))
    if r["type"] == "cmu":
        m = r["masonry"]
        steps += [(f"Wall area: {D(L)} × {D(r['stem'])} = "
                   f"{m['net_sf']:.1f} SF × {m['per_sf']:.3f} block/SF = "
                   f"{m['units']:.0f}, + waste = {m['units_with_waste']}", ""),
                  (f"Grout: {m['net_sf']:.1f} SF × {m['grout']['cf_per_sf']:.2f}"
                   f" cu ft/SF = {m['grout']['cf']:.1f} cu ft = "
                   f"{m['grout']['cy']:.2f} CY", "")]
    else:
        steps.append((f"Stem: {D(L)} × {D(r['stem_t'])} × {D(r['stem'])} = "
                      f"{r['stem_concrete']['cy']:.2f} CY", ""))
    steps += [(f"Footing: {D(L)} × {D(r['footing_w'])} × {D(r['footing_t'])}"
               + (" + key" if r.get("key") else "") + " = "
               f"{(r.get('footing') or r.get('footing_concrete'))['cy']:.2f} CY", ""),
              (f"Verticals: {D(L)} ÷ {D(sp)} + 1 = {n}, each wall height + "
               f"12\" hook + half the footing = {D(ln)}", ""),
              (f"Rebar weight: each size's length × its lb/ft = "
               f"{st['lb']:,.0f} lb", "")]
    return steps


RetainingTab.work = _retaining_work


# Dec 24: show your work for the rest of the calculators
from . import work as _work  # noqa: E402
_work.install()
