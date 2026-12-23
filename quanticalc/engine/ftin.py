"""The Calculator card's Feet-Inch keypad: lengths in feet, inches and
fractions, the way a tape measure reads.

    evaluate("12' 6-3/8\" + 4' 9-1/2\"")  -> 17' 3-7/8"
    evaluate("12' × 10'")                 -> 120 sq ft
    evaluate("12' × 10' × 4\"")           -> 40 cu ft (1.48 cu yd)
    evaluate("20' ÷ 16\"")                -> 15 (a count: 15 spaces)

Every value carries a dimension: a plain number (0), a length (1), an area
(2) or a volume (3). Lengths add to lengths; multiplying lengths makes area
and volume; dividing a length by a length gives a plain count. Lengths are
kept in inches internally, so nothing is rounded until it is shown, and
then only to the fraction picked (1/16 unless changed).

What can be typed (spaces and dashes inside a length are optional):
    12'   6"   12' 6"   6-3/8"   6 3/8"   3/8"   12' 6 3/8   12'6"
    2.5'  1.5yd  3m  30cm  250mm   (and plain numbers: 4, 0.5, 3/4)
A fraction straight after a length with no mark of its own counts as
inches: 12' 3/4 is 12 feet three-quarter inch, and 6" 3/8 is 6-3/8"."""
import math
import re
from fractions import Fraction

IN_PER = {"ft": 12.0, "in": 1.0, "yd": 36.0, "m": 1 / 0.0254,
          "cm": 1 / 2.54, "mm": 1 / 25.4}
DENOMS = (2, 4, 8, 16, 32, 64)
MAX_ABS = 1e12


class FtInError(ValueError):
    """Something the person typed can't be worked out (the message says
    what to fix)."""


class Q:
    """A quantity: a value in inches^dim (dim 0 is a plain number)."""
    __slots__ = ("v", "dim")

    def __init__(self, v, dim):
        if v != v or abs(v) > MAX_ABS * 12 ** max(dim, 0):
            raise FtInError("That's too big to work out.")
        if dim > 3:
            raise FtInError("That's more than a volume - check the "
                            "multiplications.")
        if dim < 0:
            raise FtInError("Dividing by a length here gives no useful "
                            "unit - check the order.")
        self.v, self.dim = float(v), dim

    def __add__(self, o):
        if self.dim != o.dim:
            raise FtInError(_mismatch(self.dim, o.dim))
        return Q(self.v + o.v, self.dim)

    def __sub__(self, o):
        if self.dim != o.dim:
            raise FtInError(_mismatch(self.dim, o.dim))
        return Q(self.v - o.v, self.dim)

    def __mul__(self, o):
        return Q(self.v * o.v, self.dim + o.dim)

    def __truediv__(self, o):
        if o.v == 0:
            raise FtInError("Can't divide by zero.")
        return Q(self.v / o.v, self.dim - o.dim)

    def __neg__(self):
        return Q(-self.v, self.dim)


_NAMES = {0: "a plain number", 1: "a length", 2: "an area", 3: "a volume"}


def _mismatch(a, b):
    if 0 in (a, b):
        return ("Add a unit: put ' (feet) or \" (inches) on every number "
                "you add to a length.")
    return f"Can't add {_NAMES[a]} and {_NAMES[b]}."


# ---- reading what was typed ----------------------------------------------

_TOK = re.compile(r"""
    \s*(?:
      (?P<num>\d+(?:\.\d*)?|\.\d+)
    | (?P<frac>/)
    | (?P<unit>'|"|ft\b|in\b|yd\b|mm\b|cm\b|m\b)
    | (?P<ans>Ans)
    | (?P<op>[-+×÷*/()−x])
    )""", re.X)


def _tokens(text):
    s = (text.replace("′", "'").replace("″", '"').replace("’", "'")
         .replace("”", '"').replace("“", '"').replace("''", '"')
         .replace(",", ""))
    out, i = [], 0
    while i < len(s):
        j = i
        while i < len(s) and s[i].isspace():
            i += 1
        if i >= len(s):
            break
        m = _TOK.match(s, i)
        if not m or m.end() == i:
            raise FtInError(f"QuantiCalc doesn't know {s[i]!r} here.")
        kind = m.lastgroup
        val = m.group(kind)
        if kind == "op":
            val = {"-": "−", "*": "×", "x": "×"}.get(val, val)
            if val == "/":
                kind = "frac"
        out.append((kind, val, m.start(kind), s[j:m.start(kind)]))
        i = m.end()
    return out


class _Parser:
    """expr := term (+|− term)*; term := unary (×|÷ unary)*;
    unary := − unary | atom; atom := ( expr ) | Ans | quantity.
    A quantity is a run of numbers, fractions and unit marks with no
    operator between them (12' 6-3/8")."""

    def __init__(self, toks, ans):
        self.t, self.i, self.ans = toks, 0, ans

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else (None, None, 0, "")

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def parse(self):
        if not self.t:
            return Q(0, 0)
        q = self.expr()
        if self.i < len(self.t):
            raise FtInError("Check the expression - something's missing "
                            "between the numbers.")
        return q

    def expr(self):
        q = self.term()
        while self.peek()[1] in ("+", "−"):
            op = self.take()[1]
            r = self.term()
            q = q + r if op == "+" else q - r
        return q

    def term(self):
        q = self.unary()
        while self.peek()[1] in ("×", "÷"):
            op = self.take()[1]
            r = self.unary()
            q = q * r if op == "×" else q / r
        return q

    def unary(self):
        if self.peek()[1] == "−":
            self.take()
            return -self.unary()
        if self.peek()[1] == "+":
            self.take()
            return self.unary()
        return self.atom()

    def atom(self):
        kind, val, _, _ = self.peek()
        if val == "(":
            self.take()
            q = self.expr()
            if self.peek()[1] != ")":
                raise FtInError("A bracket isn't closed.")
            self.take()
            return q
        if kind == "ans":
            self.take()
            return Q(self.ans.v, self.ans.dim)
        if kind in ("num", "frac"):
            return self.quantity()
        if kind is None:
            raise FtInError("Check the expression - it ends too soon.")
        raise FtInError(f"Check the expression near {val!r}.")

    def _number(self):
        """A number with an optional fraction after it: 6, 3/8, 6 3/8,
        6-3/8 (the dash only when a fraction follows)."""
        kind, val, _, _ = self.take()
        if kind != "num":
            raise FtInError("A fraction needs a number on top: 3/8.")
        n = float(val)
        if self.peek()[0] == "frac":          # 3/8
            self.take()
            k2, d, _, _ = self.take()
            if k2 != "num" or float(d) == 0:
                raise FtInError("A fraction needs a number underneath: 3/8.")
            return n / float(d)
        # 6 3/8 or 6-3/8: a whole number then a fraction
        if (self.peek()[0] == "num" and self.peek(1)[0] == "frac") or \
                (self.peek()[1] == "−" and self.peek(1)[0] == "num"
                 and self.peek(2)[0] == "frac" and n == int(n)
                 and self._dash_is_tight()):
            if self.peek()[1] == "−":
                self.take()
            return n + self._number()
        return n

    def _dash_is_tight(self):
        """6-3/8 is a mixed number; 6 - 3/8 (spaced) is a subtraction."""
        dash = self.peek()
        nxt = self.peek(1)
        return dash[3] == "" and nxt[3] == ""

    def quantity(self):
        total, dim, units_seen, last_unit = 0.0, None, 0, None
        while self.peek()[0] in ("num",):
            n = self._number()
            unit = self.peek()[1] if self.peek()[0] == "unit" else None
            if unit is not None:
                self.take()
                u = {"'": "ft", '"': "in"}.get(unit, unit)
                total += n * IN_PER[u]
                units_seen += 1
                last_unit = u
                dim = 1
            elif dim == 1:
                # a bare number after a length: inches (12' 6 or 6" 3/8)
                total += n
                last_unit = "in"
            else:
                if units_seen == 0 and self.peek()[0] != "num":
                    return Q(n, 0)
                total += n
            if last_unit == "ft" and self.peek()[1] == "−" and \
                    self.peek()[3] == "" and self.peek(1)[0] == "num" and \
                    self.peek(1)[3] == "":
                self.take()                    # 10'-6": the dash joins
            if self.peek()[0] != "num":
                break
            if dim is None:
                raise FtInError("Put an operator between the numbers.")
            if last_unit == "in" and not (self.peek(1)[0] == "frac"):
                raise FtInError("Put an operator between the numbers.")
        return Q(total, dim or 0)


# ---- showing a value ------------------------------------------------------

def _num(v, digits=4):
    # half up, as people round (128.125 sq ft shows as 128.13, not 128.12)
    from decimal import ROUND_HALF_UP, Decimal
    q = Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-digits),
                                         rounding=ROUND_HALF_UP)
    s = f"{q:,.{digits}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def feet_inches(inches, denom=16):
    """12' 6-3/8" for 150.375 at 1/16 (rounded to the nearest 1/denom)."""
    neg = inches < 0
    n = round(abs(inches) * denom)
    whole_in, part = divmod(n, denom)
    ft, inch = divmod(whole_in, 12)
    f = Fraction(part, denom)
    out = []
    if ft:
        out.append(f"{ft:,}'")
    if inch or f or not ft:
        frac = f"{f.numerator}/{f.denominator}" if f else ""
        if inch and frac:
            out.append(f'{inch}-{frac}"')
        elif frac:
            out.append(f'{frac}"')
        else:
            out.append(f'{inch}"')
    text = " ".join(out)
    return ("−" + text) if neg and n else text


def show(q, denom=16):
    """{"value": the answer, "lines": other ways to read it, "dim"}."""
    v = q.v
    if q.dim == 0:
        return {"value": _num(v, 6), "lines": [], "dim": 0}
    if q.dim == 1:
        return {"value": feet_inches(v, denom), "dim": 1, "lines": [
            f"{_num(v / 12)} ft", f"{_num(v)} in",
            f"{_num(v / 36)} yd", f"{_num(v * 0.0254)} m",
            f"{_num(v * 25.4, 1)} mm"]}
    if q.dim == 2:
        sqft = v / 144
        return {"value": f"{_num(sqft, 2)} sq ft", "dim": 2, "lines": [
            f"{_num(sqft / 9, 2)} sq yd", f"{_num(sqft / 100, 2)} squares "
            "(roofing)", f"{_num(v * 0.00064516, 3)} sq m"]}
    cuft = v / 1728
    return {"value": f"{_num(cuft, 2)} cu ft", "dim": 3, "lines": [
        f"{_num(cuft / 27, 2)} cu yd", f"{_num(v * 1.6387064e-5, 3)} cu m",
        f"{_num(cuft * 7.48052, 1)} US gal"]}


def evaluate(expr, denom=16, ans=None):
    """{"value", "lines", "dim", "quantity", "error"} for what was typed."""
    ans = ans or Q(0, 0)
    try:
        q = _Parser(_tokens(str(expr or "")), ans).parse()
        return dict(show(q, denom), quantity=q, error=None)
    except FtInError as e:
        return {"value": "", "lines": [], "dim": None, "quantity": None,
                "error": str(e)}
    except (OverflowError, RecursionError):
        return {"value": "", "lines": [], "dim": None, "quantity": None,
                "error": "That's too big to work out."}


# ---- the keypad -------------------------------------------------------------

KEYS = [["AC", "⌫", "(", ")", "÷"],
        ["7", "8", "9", "ft", "×"],
        ["4", "5", "6", "in", "−"],
        ["1", "2", "3", "/", "+"],
        ["yd", "0", ".", "m", "="]]
LABELS = {"ft": "ft '", "in": "in \"", "/": "a/b", "yd": "yd", "m": "m"}
OPS = ("+", "−", "×", "÷")
_MARK = {"ft": "'", "in": '"', "yd": "yd", "m": "m"}
_LAST_FRAC = re.compile(r"/\d*$")


class FtInPad:
    """The Feet-Inch keypad's state, shared by the desktop and the web."""

    def __init__(self, denom=16):
        self.expr = ""
        self.denom = denom
        self.ans = Q(0, 0)
        self.expr_ans = self.ans   # what Ans means in the expression shown
        self.done = False
        self.close_in = False      # an inch mark waiting for its fraction
        self.history = []

    def state(self):
        r = evaluate(self.expr, self.denom, self.expr_ans)
        r.pop("quantity", None)
        return dict(r, expr=self.expr or "0", done=self.done,
                    denom=self.denom, history=self.history[:10],
                    text=(f"{self.expr} = {r['value']}" +
                          (f" ({', '.join(r['lines'][:2])})"
                           if r["lines"] else "")
                          if self.expr and r["error"] is None else ""))

    def press(self, key):
        k = str(key)
        e = self.expr
        if k == "AC":
            self.expr, self.done, self.close_in = "", False, False
            self.expr_ans = self.ans
            return self.state()
        if k.startswith("1/") and k[2:].isdigit() and int(k[2:]) in DENOMS:
            self.denom = int(k[2:])
            return self.state()
        if k == "⌫":
            if self.done:
                self.expr, self.done = "", False
                self.expr_ans = self.ans
                return self.state()
            for tok in ("Ans", "yd", " m", "'", '"'):
                if e.endswith(tok):
                    self.expr = e[:-len(tok)].rstrip()
                    return self.state()
            self.expr = e[:-1].rstrip()
            return self.state()
        if k == "=":
            if self.close_in and e and e[-1].isdigit():
                e += '"'
            self.close_in = False
            e = e.rstrip(" +−×÷/")
            e += ")" * max(0, e.count("(") - e.count(")"))
            self.expr = e
            r = evaluate(e, self.denom, self.expr_ans)
            if e and r["error"] is None:
                self.history.insert(0, (e, r["value"]))
                del self.history[20:]
                self.ans = r["quantity"]
                self.done = True
            st = self.state()
            return st
        if self.done:
            self.done = False
            self.expr_ans = self.ans
            e = "Ans " if k in OPS else ""
        if self.close_in and not (k.isdigit() or k == "."):
            self.close_in = False
            if k == "in":
                self.expr = e + '"'
                return self.state()
            if e and e[-1].isdigit():
                e += '"'
            self.expr = e          # kept even if the key itself is refused
        if k.isdigit() or k == ".":
            if e.endswith(("'", '"', "yd", "m", "Ans", ")")):
                e += " "
            self.expr = e + k
        elif k in _MARK:
            if not e or not (e[-1].isdigit() or e[-1] == "."):
                return self.state()            # a unit needs a number
            self.expr = e + _MARK[k]
        elif k == "/":
            if not e or not e[-1].isdigit() or _LAST_FRAC.search(e):
                return self.state()
            # 6 in 3 a/b 8 is 6-3/8": the inch mark moves to the end once
            # the fraction is typed (the next key, or =, puts it there)
            m = re.search(r'(\d+)" (\d+)$', e)
            if m:
                self.expr = e[:m.start()] + f"{m.group(1)}-{m.group(2)}/"
                self.close_in = True
            else:
                self.expr = e + "/"
        elif k == "sp":
            if e and not e.endswith(" "):
                self.expr = e + " "
        elif k in OPS:
            e = e.rstrip()
            if not e:
                if k != "−":
                    return self.state()
            elif e.endswith(OPS):
                e = e[:-1].rstrip()
            self.expr = (e + " " + k + " ").lstrip() if e else "−"
        elif k in ("(", ")"):
            if k == "(" and e and not e.endswith((" ", "(", "−")):
                e += " × "
            self.expr = e + k
        else:
            raise FtInError(f"Unknown key {k!r}.")
        return self.state()
