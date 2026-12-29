"""The Calculator card's Construction keypad (Dec 29, Jon: "build this as
its own calculator inside quanticalc, next to the regular calculator").

A feet-inch-fraction calculator (everything the Feet-Inch keypad does,
plus millimetres) with keys that store and solve construction values:

    Rise, Run, Diag, Pitch   type a value and press the key to store it;
                             press a key with nothing typed to work it out
                             from two of the others (pitch is the rise in
                             12 of run: 6 is 6/12)
    Hip/V, Jack              a regular hip or valley rafter, and the jack
                             rafters at the on-center spacing (OC, 16" to
                             start), from the stored run and pitch
    Stair                    a stair to the IRC from the stored rise (floor
                             to floor), fitted to the stored run if there
                             is one (the Stairs card does IBC and landings)
    Circle                   the value is the diameter
    Arc                      an arch from the stored run (span) and rise
    BdFt, Weight             of the value, a volume
    Studs                    of the value, a wall length, at the OC spacing
    x², √, M+, MR, MC        as on any calculator

Every solve keeps its results and the steps that got them ("solved"),
so the page can list them and Copy can share them. AC clears what's
typed; AC with nothing typed clears the stored values too."""
import math

from . import ftin
from .ftin import FtInError, FtInPad, Q, evaluate, feet_inches, show

KEYS = [
    ["rise", "run", "diag", "pitch", "hip", "jack"],
    ["stair", "circle", "arc", "bdft", "weight", "studs"],
    ["AC", "⌫", "M+", "MR", "MC", "÷"],
    ["7", "8", "9", "ft", "yd", "×"],
    ["4", "5", "6", "in", "m", "−"],
    ["1", "2", "3", "/", "mm", "+"],
    ["oc", "0", ".", "sq", "sqrt", "="],
]
LABELS = {"rise": "Rise", "run": "Run", "diag": "Diag", "pitch": "Pitch",
          "hip": "Hip/V", "jack": "Jack", "stair": "Stair",
          "circle": "Circle", "arc": "Arc", "bdft": "BdFt",
          "weight": "Weight", "studs": "Studs", "oc": "OC",
          "ft": "ft '", "in": "in \"", "/": "a/b", "sq": "x²",
          "sqrt": "√"}
SOLVE = ("rise", "run", "diag", "pitch")
# the right-triangle keys and what the page says while one is stored
NAMES = {"rise": "Rise", "run": "Run", "diag": "Diag", "pitch": "Pitch",
         "oc": "OC"}
OC_START = 16.0
# pounds per cubic foot, for Weight
DENSITY = [("Concrete", 150.0), ("Gravel", 105.0), ("Sand (dry)", 100.0),
           ("Soil (loose)", 80.0), ("Asphalt", 145.0), ("Steel", 490.0)]

# the Feet-Inch pad's unit marks, with millimetres and centimetres
ftin._MARK.setdefault("mm", "mm")
ftin._MARK.setdefault("cm", "cm")


def _whole(v):
    """A whole number with thousands commas: 5,000."""
    return f"{round(v):,}"


def _pitch_text(p):
    deg = math.degrees(math.atan(p / 12))
    return f"{ftin._num(p, 3)}/12 ({ftin._num(deg, 2)}°, {ftin._num(p / 12 * 100, 1)}%)"


class ConPad(FtInPad):
    """The Construction keypad's state, shared by the desktop and the web."""

    def __init__(self, denom=16):
        super().__init__(denom)
        self.stored = {}            # rise/run/diag in inches, pitch in 12, oc
        self.order = []             # the right-triangle values, oldest first
        self.memory = None          # a Q
        self.solved = None          # {"title", "rows", "steps"}
        self.label = None           # what a solve key put on the display

    # ---- what the page shows ------------------------------------------
    def L(self, inches):
        return feet_inches(inches, self.denom)

    def state(self):
        if self.label is not None and self.done:
            r = show(self.ans, self.denom)
            st = dict(r, error=None, expr=self.label, done=True, denom=self.denom,
                      history=self.history[:10],
                      text=f"{self.label} {r['value']}" + (
                          f" ({', '.join(r['lines'][:2])})" if r["lines"] else ""))
        else:
            st = super().state()
        stored = []
        for k in ("rise", "run", "diag", "pitch", "oc"):
            if k in self.stored:
                v = self.stored[k]
                stored.append([NAMES[k], ftin._num(v, 3) + "/12" if k == "pitch"
                               else self.L(v)])
        st["stored"] = stored
        st["memory"] = show(self.memory, self.denom)["value"] if self.memory else None
        st["solved"] = self.solved
        if self.solved and self.done:
            st["text"] = (self.solved["title"] + "\n" + "\n".join(
                f"{a}: {b}" for a, b in self.solved["rows"]))
        return st

    # ---- keys ---------------------------------------------------------
    def press(self, key):
        k = str(key)
        if k in SOLVE or k == "oc":
            return self._store_or_solve(k)
        if k == "=" and self.label is not None and self.done:
            return self.state()
        handler = {"hip": self._hip, "jack": self._jack, "stair": self._stair,
                   "circle": self._circle, "arc": self._arc, "bdft": self._bdft,
                   "weight": self._weight, "studs": self._studs,
                   "sq": self._square, "sqrt": self._root,
                   "M+": self._mplus, "MR": self._mrecall, "MC": self._mclear}.get(k)
        if handler:
            return handler()
        self.label = None
        if k == "AC" and (not self.expr or self.done):
            self.stored.clear()
            self.order.clear()
            self.solved = None
        if k == "⌫" and self.expr.endswith(("mm", "cm")):
            self.expr = self.expr[:-2].rstrip()
            return self.state()
        if k not in ("=",):
            self.solved = None if k == "AC" else self.solved
        return super().press(k)

    def _typing(self):
        return bool(self.expr) and not self.done

    def _value(self):
        """The value on the display: what's typed, worked out, or the last
        answer. Raises FtInError if what's typed can't be worked out."""
        if self._typing():
            e = self.expr.rstrip(" +−×÷/")
            if self.close_in and e and e[-1].isdigit():
                e += '"'
            e += ")" * max(0, e.count("(") - e.count(")"))
            r = evaluate(e, self.denom, self.expr_ans)
            if r["error"]:
                raise FtInError(r["error"])
            return r["quantity"]
        return self.ans

    def _answer(self, q, label, solved):
        """Put q on the display as the answer, keep the solve's results."""
        self.ans = q
        self.expr_ans = q
        self.expr = label
        self.label = label
        self.done = True
        self.close_in = False
        self.solved = solved
        r = show(q, self.denom)
        self.history.insert(0, (label, r["value"]))
        del self.history[20:]
        return self.state()

    def _error(self, message):
        st = self.state()
        st["error"] = message
        return st

    # ---- the right triangle -------------------------------------------
    def _store_or_solve(self, k):
        if self._typing():
            try:
                q = self._value()
            except FtInError as e:
                return self._error(str(e))
            return self._store(k, q)
        if k == "oc":
            return self._store("oc", self.ans) if self.done and self.ans.dim == 1 \
                else self._show_oc()
        try:
            return self._solve(k)
        except FtInError as e:
            if self.done and (self.ans.dim == 1 or (k == "pitch" and self.ans.dim == 0)):
                return self._store(k, self.ans)        # store the answer instead
            return self._error(str(e))

    def _store(self, k, q):
        if k == "pitch":
            if q.dim != 0:
                return self._error("Pitch is a plain number: the rise in 12 "
                                   "of run (6 is 6/12).")
            if q.v <= 0:
                return self._error("Pitch must be more than 0.")
        elif q.dim != 1:
            return self._error(f"{NAMES[k]} is a length: add ' or \".")
        elif q.v <= 0:
            return self._error(f"{NAMES[k]} must be more than 0.")
        self.stored[k] = q.v
        if k in SOLVE:
            if k in self.order:
                self.order.remove(k)
            self.order.append(k)
            while len(self.order) > 2:             # two values set a triangle
                self.stored.pop(self.order.pop(0), None)
        shown = (_pitch_text(q.v) if k == "pitch" else self.L(q.v))
        return self._answer(q, f"{NAMES[k]} stored", {
            "title": f"Stored {NAMES[k]}", "rows": [[NAMES[k], shown]],
            "steps": []})

    def _show_oc(self):
        oc = self.stored.get("oc", OC_START)
        return self._answer(Q(oc, 1), "OC", {
            "title": "On-center spacing", "rows": [["OC", self.L(oc)]],
            "steps": ["Type a length and press OC to change it (Jack and "
                      "Studs use it)."]})

    def triangle(self):
        """Rise, run, diag and pitch from the two stored ones."""
        s = self.stored
        have = [k for k in SOLVE if k in s]
        if len(have) < 2:
            raise FtInError("Store two of Rise, Run, Diag and Pitch first: type "
                            "a value and press its key.")
        r, n, d, p = (s.get(k) for k in SOLVE)
        steps = []
        if r is not None and n is not None:
            d = math.hypot(r, n)
            p = 12 * r / n
            steps += [f"Diag = √(rise² + run²) = √({self.L(r)}² + {self.L(n)}²) = {self.L(d)}",
                      f"Pitch = rise ÷ run × 12 = {ftin._num(p, 3)}/12"]
        elif r is not None and d is not None:
            if d <= r:
                raise FtInError("Diag must be longer than Rise.")
            n = math.sqrt(d * d - r * r)
            p = 12 * r / n
            steps += [f"Run = √(diag² − rise²) = {self.L(n)}",
                      f"Pitch = rise ÷ run × 12 = {ftin._num(p, 3)}/12"]
        elif n is not None and d is not None:
            if d <= n:
                raise FtInError("Diag must be longer than Run.")
            r = math.sqrt(d * d - n * n)
            p = 12 * r / n
            steps += [f"Rise = √(diag² − run²) = {self.L(r)}",
                      f"Pitch = rise ÷ run × 12 = {ftin._num(p, 3)}/12"]
        elif p is not None and n is not None:
            r = n * p / 12
            d = math.hypot(r, n)
            steps += [f"Rise = run × pitch ÷ 12 = {self.L(n)} × {ftin._num(p, 3)} ÷ 12 = {self.L(r)}",
                      f"Diag = √(rise² + run²) = {self.L(d)}"]
        elif p is not None and r is not None:
            n = r * 12 / p
            d = math.hypot(r, n)
            steps += [f"Run = rise × 12 ÷ pitch = {self.L(r)} × 12 ÷ {ftin._num(p, 3)} = {self.L(n)}",
                      f"Diag = √(rise² + run²) = {self.L(d)}"]
        else:                                   # pitch and diag
            n = d / math.sqrt(1 + (p / 12) ** 2)
            r = n * p / 12
            steps += [f"Run = diag ÷ √(1 + (pitch ÷ 12)²) = {self.L(n)}",
                      f"Rise = run × pitch ÷ 12 = {self.L(r)}"]
        return {"rise": r, "run": n, "diag": d, "pitch": p}, steps

    def _tri_rows(self, t):
        deg = math.degrees(math.atan(t["pitch"] / 12))
        return [["Rise", self.L(t["rise"])], ["Run", self.L(t["run"])],
                ["Diag", self.L(t["diag"])], ["Pitch", _pitch_text(t["pitch"])],
                ["Plumb cut", f"{ftin._num(deg, 2)}°"],
                ["Level (seat) cut", f"{ftin._num(90 - deg, 2)}°"]]

    def _solve(self, k):
        if k in self.stored and len([x for x in SOLVE if x in self.stored]) < 2:
            v = self.stored[k]
            q = Q(v, 0 if k == "pitch" else 1)
            return self._answer(q, NAMES[k], {"title": f"Stored {NAMES[k]}", "rows": [
                [NAMES[k], _pitch_text(v) if k == "pitch" else self.L(v)]], "steps": []})
        t, steps = self.triangle()
        q = Q(t[k], 0 if k == "pitch" else 1)
        return self._answer(q, NAMES[k], {"title": "Right triangle",
                                          "rows": self._tri_rows(t), "steps": steps})

    # ---- roof framing ---------------------------------------------------
    def _hip(self):
        try:
            t, _ = self.triangle()
        except FtInError:
            return self._error("Hip/V needs the common rafter's Run and Pitch "
                               "(or Rise) stored.")
        run, rise, p = t["run"], t["rise"], t["pitch"]
        hrun = run * math.sqrt(2)
        hip = math.hypot(hrun, rise)
        hp = rise / hrun * 12
        hdeg = math.degrees(math.atan(rise / hrun))
        rows = [["Hip/valley rafter", self.L(hip)], ["Hip run", self.L(hrun)],
                ["Rise", self.L(rise)],
                ["Hip pitch", f"{ftin._num(hp, 3)}/12 ({ftin._num(rise / hrun * 16.97, 3)} in 17)"],
                ["Hip plumb cut", f"{ftin._num(hdeg, 2)}°"],
                ["Hip level cut", f"{ftin._num(90 - hdeg, 2)}°"],
                ["Cheek cut", "45° (regular hip, equal pitches)"]]
        steps = [f"Hip run = common run × √2 = {self.L(run)} × 1.4142 = {self.L(hrun)}",
                 f"Hip length = √(hip run² + rise²) = {self.L(hip)}",
                 "Length to the center of the ridge, before shortening for the "
                 "ridge board and adding any tail"]
        return self._answer(Q(hip, 1), "Hip/V", {"title": "Hip or valley rafter (regular)",
                                                 "rows": rows, "steps": steps})

    def _jack(self):
        try:
            t, _ = self.triangle()
        except FtInError:
            return self._error("Jack needs the common rafter's Run and Pitch "
                               "(or Rise) stored.")
        oc = self.stored.get("oc", OC_START)
        per = math.sqrt(1 + (t["pitch"] / 12) ** 2)
        lengths = []
        i = 1
        while t["run"] - i * oc > 0 and i <= 40:
            lengths.append((t["run"] - i * oc) * per)
            i += 1
        if not lengths:
            return self._error("The run is shorter than the OC spacing: no jacks.")
        rows = [["Jacks", f"{len(lengths)} on each side of the hip, {self.L(oc)} on center"],
                ["Each shorter by", self.L(oc * per)]]
        rows += [[f"Jack {n}", self.L(v)] for n, v in enumerate(lengths, 1)][:16]
        steps = [f"Each jack's run is {self.L(oc)} shorter: run − n × OC",
                 f"Length = jack run × √(1 + (pitch ÷ 12)²) = jack run × {ftin._num(per, 4)}",
                 "Lengths to the hip's centerline; shorten by half the hip's "
                 "thickness on the 45°"]
        return self._answer(Q(lengths[0], 1), "Jack", {"title": "Jack rafters (regular hip)",
                                                      "rows": rows, "steps": steps})

    # ---- stairs ---------------------------------------------------------
    def _stair(self):
        from . import stairs as st
        rise = self.stored.get("rise")
        if not rise:
            return self._error("Stair needs the floor-to-floor height stored as "
                               "Rise (and Run if the space is set).")
        space = self.stored.get("run")
        try:
            p = st.plan(rise, space=space)
        except ValueError as e:
            return self._error(str(e))
        f = p["flights"][0]
        rows = [["Risers", f"{p['risers']} at {self.L(p['riser'])} ({ftin._num(p['riser'], 3)}\")"],
                ["Treads", f"{p['treads']} at {self.L(p['tread'])}"],
                ["Total run", self.L(p["run"])],
                ["Stringer", self.L(max(x["line"] for x in p["flights"]))],
                ["Angle", f"{ftin._num(p['angle'], 2)}°"],
                ["Stairwell opening", self.L(p["opening_needed"])]]
        if space:
            ok = p["run"] <= space + 1e-6
            rows.append(["Fits the run", ("Yes" if ok else "No") + f" ({self.L(space)} stored)"])
        steps = [f"Risers = {self.L(rise)} ÷ 7-3/4\" (IRC largest), rounded up = {p['risers']}",
                 f"Each riser = {self.L(rise)} ÷ {p['risers']} = {ftin._num(p['riser'], 3)}\"",
                 f"Run = {p['treads']} treads × {self.L(p['tread'])} = {self.L(p['run'])}",
                 "IRC R311.7: the Stairs card does commercial (IBC), landings "
                 "and the drawing"]
        del f
        return self._answer(Q(p["riser"], 1), "Stair", {"title": "Stair (IRC)",
                                                       "rows": rows, "steps": steps})

    # ---- circles and arches ----------------------------------------------
    def _circle(self):
        try:
            q = self._value()
        except FtInError as e:
            return self._error(str(e))
        if q.dim != 1 or q.v <= 0:
            return self._error("Circle takes the diameter: a length, like 3'.")
        d = q.v
        c = math.pi * d
        a = math.pi * d * d / 4
        rows = [["Diameter", self.L(d)], ["Radius", self.L(d / 2)],
                ["Circumference", self.L(c)],
                ["Area", show(Q(a, 2), self.denom)["value"]]]
        steps = [f"Circumference = π × {self.L(d)} = {self.L(c)}",
                 f"Area = π × diameter² ÷ 4 = {ftin._num(a / 144, 2)} sq ft"]
        return self._answer(Q(a, 2), "Circle", {"title": "Circle", "rows": rows,
                                               "steps": steps})

    def _arc(self):
        span, h = self.stored.get("run"), self.stored.get("rise")
        if not span or not h:
            return self._error("Arc needs the span stored as Run and the "
                               "arch's height as Rise.")
        if h > span / 2 + 1e-9:
            return self._error("Rise can be at most half the span for an arc.")
        r = (span * span / 4 + h * h) / (2 * h)
        ang = 2 * math.asin(min(1.0, span / 2 / r))
        arc = r * ang
        seg = r * r * (ang - math.sin(ang)) / 2
        rows = [["Radius", self.L(r)], ["Diameter", self.L(2 * r)],
                ["Arc length", self.L(arc)],
                ["Angle", f"{ftin._num(math.degrees(ang), 2)}°"],
                ["Segment area", show(Q(seg, 2), self.denom)["value"]]]
        steps = [f"Radius = (span² ÷ 4 + rise²) ÷ (2 × rise) = {self.L(r)}",
                 f"Angle = 2 × asin(span ÷ 2 ÷ radius) = {ftin._num(math.degrees(ang), 2)}°",
                 f"Arc length = radius × angle (radians) = {self.L(arc)}"]
        return self._answer(Q(arc, 1), "Arc", {"title": "Arc (Run = span, Rise = height)",
                                              "rows": rows, "steps": steps})

    # ---- lumber, weight, studs -----------------------------------------
    def _volume(self, what):
        q = self._value()
        if q.dim != 3:
            raise FtInError(f"{what} takes a volume: multiply three lengths, "
                            "like 2\" × 6\" × 12'.")
        return q

    def _bdft(self):
        try:
            q = self._volume("BdFt")
        except FtInError as e:
            return self._error(str(e))
        bf = q.v / 144
        rows = [["Board feet", ftin._num(bf, 2)], ["Volume", show(q, self.denom)["value"]]]
        return self._answer(Q(bf, 0), "BdFt", {"title": "Board feet", "rows": rows,
                                              "steps": ["1 board foot = 144 cubic inches (12\" × 12\" × 1\")",
                                                        f"{ftin._num(q.v, 1)} cu in ÷ 144 = {ftin._num(bf, 2)} BF"]})

    def _weight(self):
        try:
            q = self._volume("Weight")
        except FtInError as e:
            return self._error(str(e))
        cuft = q.v / 1728
        rows = [["Volume", f"{ftin._num(cuft, 2)} cu ft ({ftin._num(cuft / 27, 2)} cu yd)"]]
        for name, pcf in DENSITY:
            lb = cuft * pcf
            rows.append([name, f"{_whole(lb)} lb ({ftin._num(lb / 2000, 2)} tons) at {_whole(pcf)} lb/cu ft"])
        lb = cuft * DENSITY[0][1]
        return self._answer(Q(lb, 0), "Weight", {"title": "Weight", "rows": rows,
                                                "steps": ["Weight = cubic feet × pounds per cubic foot (typical values; "
                                                          "the supplier's figure decides)"]})

    def _studs(self):
        try:
            q = self._value()
        except FtInError as e:
            return self._error(str(e))
        if q.dim != 1 or q.v <= 0:
            return self._error("Studs takes the wall length: a length, like 24'.")
        oc = self.stored.get("oc", OC_START)
        n = math.ceil(q.v / oc - 1e-9) + 1
        rows = [["Studs", f"{n} at {self.L(oc)} on center"], ["Wall", self.L(q.v)]]
        return self._answer(Q(n, 0), "Studs", {"title": "Studs", "rows": rows, "steps": [
            f"Studs = {self.L(q.v)} ÷ {self.L(oc)}, rounded up, + 1 = {n}",
            "Add for corners, openings and blocking"]})

    # ---- x², √ and memory -------------------------------------------------
    def _square(self):
        try:
            q = self._value()
            r = q * q
        except FtInError as e:
            return self._error(str(e))
        return self._answer(r, f"({show(q, self.denom)['value']})²", None)

    def _root(self):
        try:
            q = self._value()
        except FtInError as e:
            return self._error(str(e))
        if q.v < 0:
            return self._error("No square root of a negative number.")
        if q.dim not in (0, 2):
            return self._error("√ takes a plain number or an area.")
        return self._answer(Q(math.sqrt(q.v), q.dim // 2), f"√({show(q, self.denom)['value']})", None)

    def _mplus(self):
        try:
            q = self._value()
            self.memory = q if self.memory is None else self.memory + q
        except FtInError as e:
            return self._error(str(e))
        return self._answer(q, show(q, self.denom)["value"], self.solved)

    def _mrecall(self):
        if self.memory is None:
            return self._error("Memory is empty: M+ adds the value on the display.")
        if self._typing() and not self.expr.rstrip().endswith(ftin.OPS):
            return self._error("Press an operator first, then MR.")
        if self._typing():
            # MR into a sum: the memory as a length or number to type with
            m = self.memory
            if m.dim == 1:
                self.expr = self.expr.rstrip() + " " + ftin._num(m.v, 6) + '"'
            elif m.dim == 0:
                self.expr = self.expr.rstrip() + " " + ftin._num(m.v, 6)
            else:
                return self._error("An area or volume in memory can't be typed into a sum.")
            return self.state()
        return self._answer(self.memory, "MR", None)

    def _mclear(self):
        self.memory = None
        return self.state()
