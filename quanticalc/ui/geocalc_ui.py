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
    """Risers, treads and stringer length for a straight stair."""
    TITLE = "Stairs"

    def __init__(self, doc=None, mode=cu.IMPERIAL):
        super().__init__(doc, mode)
        self.code = _combo([(n, k) for k, (n, *_r) in gc.CODES.items()])
        self.form.addRow("Code", self.code)
        self._rows_in((
            self._len("rise", "len", "Floor to floor",
                      "8' 10-1/2\""),
            self._len("riser", "small", "Largest riser", "7-3/4"),
            self._len("tread", "small", "Tread depth", "10"),
            self._len("thick", "small", "Tread thickness", "1")))
        self.code.currentIndexChanged.connect(self._code_changed)
        self.update()

    def _code_changed(self, *_):
        _n, riser, tread, _m = gc.CODES[self.code.currentData()]
        self._typed["riser"][2].setText(self._fmt("small", riser, self.mode))
        self._typed["tread"][2].setText(self._fmt("small", tread, self.mode))

    def result(self):
        return gc.stairs(self.inches("rise"), self.inches("riser"),
                         self.inches("tread"), self.code.currentData(),
                         self.inches("thick"))

    def html(self, r):
        return self.mat(
            f"{r['risers']} risers of {self.D(r['riser'])}, "
            f"{r['treads']} treads",
            [("", self.D(r["run"]), "total run (treads x depth)"),
             ("", self.D(r["stringer"]), "stringer length, floor to "
              "landing, before cuts"),
             ("", f"{r['angle']:.1f}°", "stair angle"),
             ("", self.D(r["first_riser_cut"]), "first riser on the "
              "stringer (one tread thickness off)")],
            (" ".join(r["notes"]) + " " if r["notes"] else
             f"Meets {r['code']} riser and tread limits. ") +
            "Check headroom (6' 8\" IRC) and handrails on site.")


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
