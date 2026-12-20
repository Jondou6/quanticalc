"""The Calculator card: a regular and a scientific calculator.

evaluate(expr) works out what was typed on the keypad - the same answer on
the desktop, the web and the phones. The expression is parsed into a tree
and only numbers, + - × ÷ ^ %, parentheses, the functions and constants
below and the previous answer (Ans) are allowed; nothing else is run.

    evaluate("12 × (3 + 4)")            -> {"value": "84", ...}
    evaluate("sin(30)", angle="deg")    -> {"value": "0.5", ...}
    evaluate("2^10")                    -> {"value": "1,024", ...}

Percent: "50%" is 0.5, and "200 + 10%" is 220 (a percent after + or −
is a percent of what comes before it, as on a desk calculator)."""
import ast
import math
import re

DEG, RAD = "deg", "rad"

FUNCTIONS = {
    "sin": 1, "cos": 1, "tan": 1, "asin": 1, "acos": 1, "atan": 1,
    "sinh": 1, "cosh": 1, "tanh": 1,
    "sqrt": 1, "cbrt": 1, "ln": 1, "log": 1, "log2": 1, "exp": 1,
    "abs": 1, "fact": 1, "inv": 1, "sq": 1, "cube": 1, "tenx": 1,
    "round": 1, "floor": 1, "ceil": 1,
}
# pct is the % key's own marker, not a function anyone types
CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}
MAX_EXP = 10000            # 2^10000 is fine; 10^10^10 isn't worth a freeze
MAX_FACT = 170             # 171! overflows a float


class CalcError(ValueError):
    """Something a person can fix: shown in place of the answer."""


def _operand_start(s, i):
    """Where the operand that ends just before s[i] starts: a bracketed
    group (with the function name in front of it, if any), a number, a
    constant or Ans. -1 when there's none."""
    j = i
    while j > 0 and s[j - 1] == " ":
        j -= 1
    if j > 0 and s[j - 1] == ")":
        depth, k = 0, j - 1
        while k >= 0:
            if s[k] == ")":
                depth += 1
            elif s[k] == "(":
                depth -= 1
                if depth == 0:
                    break
            k -= 1
        if k < 0:
            return -1
        m = re.search(r"[A-Za-z_][A-Za-z_0-9]*$", s[:k])
        return m.start() if m else k
    m = re.search(r"(\d+(?:\.\d*)?(?:E[+-]?\d+)?|\.\d+|pi|tau|e|ans)$", s[:j])
    return m.start() if m else -1


def _postfix(s, sym, fname):
    """x! -> fact(x), (2+3)! -> fact((2+3)); the same for % -> pct()."""
    while True:
        i = s.find(sym)
        if i < 0:
            return s
        start = _operand_start(s, i)
        if start < 0:
            raise CalcError("Check the expression - something's missing.")
        s = s[:start] + f"{fname}(" + s[start:i].rstrip() + ")" + s[i + 1:]


def _normalize(expr):
    """The keypad's symbols as Python: × ÷ − → * / -, ^ → **, π → pi,
    √x → sqrt(x), x² → sq(x), x! → fact(x), 3(4) and 2π → 3*(4), 2*π."""
    s = str(expr or "").strip()
    if len(s) > 500:
        raise CalcError("That's too long to work out.")
    s = (s.replace("×", "*").replace("÷", "/").replace("−", "-")
         .replace("–", "-").replace("π", "pi").replace("τ", "tau")
         .replace(",", "").replace("²", "^2").replace("³", "^3")
         .replace("Ans", "ans").replace("ANS", "ans"))
    # 1.5e-11 is a number, not 1.5 x e - 11 (E keeps it out of the e rules)
    s = re.sub(r"(\d\.?)e([+-]?\d)", r"\1E\2", s)
    s = re.sub(r"√\s*\(", "sqrt(", s)
    s = re.sub(r"√\s*(\d+(?:\.\d*)?|\.\d+|pi|e|ans)", r"sqrt(\1)", s)
    s = re.sub(r"∛\s*\(", "cbrt(", s)
    # 007 is 7 (Python won't read a leading zero), but 0.5 stays 0.5
    s = re.sub(r"(?<![\d.E])0+(?=\d)", "", s)
    s = _postfix(s, "!", "fact")
    s = s.replace("^", "**")
    # implicit multiplication: 2pi, 3(4), (2)(3), 2sin(30), )2
    names = "|".join(sorted(list(FUNCTIONS) + list(CONSTANTS) + ["ans"],
                            key=len, reverse=True))
    s = re.sub(r"(\d|\.)\s*(?=(\(|" + names + r")\b)", r"\1*", s)
    s = re.sub(r"(\d)\s*(?=\()", r"\1*", s)
    s = re.sub(r"\)\s*(?=[\d(]|(" + names + r")\b)", ")*", s)
    s = re.sub(r"\b(pi|e|tau|ans)\s*(?=[\d(])", r"\1*", s)
    # close what's left open, as a calculator does on =
    s += ")" * max(0, s.count("(") - s.count(")"))
    return s


def _percent(s):
    """b% → pct(b); the evaluator makes a + b% a + a·b/100."""
    return _postfix(s, "%", "pct")


def _is_pct(n):
    return isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and \
        n.func.id == "pct" and len(n.args) == 1


class _Eval:
    def __init__(self, angle, ans):
        self.angle = DEG if angle == DEG else RAD
        self.ans = ans

    def _ang_in(self, x):
        return math.radians(x) if self.angle == DEG else x

    def _ang_out(self, x):
        return math.degrees(x) if self.angle == DEG else x

    def call(self, name, x):
        a = self._ang_in
        if name == "sin":
            v = math.sin(a(x))
        elif name == "cos":
            v = math.cos(a(x))
        elif name == "tan":
            if self.angle == DEG and abs((x - 90) % 180) < 1e-12:
                raise CalcError("tan is undefined there.")
            v = math.tan(a(x))
        elif name in ("asin", "acos"):
            if not -1 <= x <= 1:
                raise CalcError(f"{name} needs a number from -1 to 1.")
            v = self._ang_out(getattr(math, name)(x))
        elif name == "atan":
            v = self._ang_out(math.atan(x))
        elif name in ("sinh", "cosh", "tanh", "exp"):
            v = getattr(math, name)(x)
        elif name == "sqrt":
            if x < 0:
                raise CalcError("Can't take the square root of a negative.")
            v = math.sqrt(x)
        elif name == "cbrt":
            v = math.copysign(abs(x) ** (1 / 3), x)
        elif name in ("ln", "log", "log2"):
            if x <= 0:
                raise CalcError("Logarithms need a number above 0.")
            v = {"ln": math.log, "log": math.log10, "log2": math.log2}[name](x)
        elif name == "abs":
            v = abs(x)
        elif name == "fact":
            if x < 0 or x != int(x):
                raise CalcError("! needs a whole number 0 or more.")
            if x > MAX_FACT:
                raise CalcError("That's too big to work out.")
            v = float(math.factorial(int(x)))
        elif name == "inv":
            if x == 0:
                raise CalcError("Can't divide by zero.")
            v = 1 / x
        elif name == "sq":
            v = x * x
        elif name == "cube":
            v = x * x * x
        elif name == "tenx":
            v = self.pow(10.0, x)
        elif name == "round":
            v = float(round(x))
        elif name == "floor":
            v = float(math.floor(x))
        elif name == "ceil":
            v = float(math.ceil(x))
        else:                                             # pragma: no cover
            raise CalcError(f"Unknown function {name}.")
        return v

    @staticmethod
    def pow(a, b):
        if abs(b) > MAX_EXP:
            raise CalcError("That's too big to work out.")
        if a < 0 and b != int(b):
            # an odd root of a negative (e.g. (-8)^(1/3)) is still real
            inv = 1 / b
            if abs(inv - round(inv)) < 1e-9 and round(inv) % 2:
                return -((-a) ** b)
            raise CalcError("A negative number to a fractional power "
                            "isn't a real number.")
        try:
            return float(a) ** b
        except OverflowError:
            raise CalcError("That's too big to work out.") from None
        except ZeroDivisionError:
            raise CalcError("Can't divide by zero.") from None

    def ev(self, n):
        if isinstance(n, ast.Expression):
            return self.ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) \
                and not isinstance(n.value, bool):
            return float(n.value)
        if isinstance(n, ast.Name):
            if n.id in CONSTANTS:
                return CONSTANTS[n.id]
            if n.id == "ans":
                return float(self.ans or 0)
            raise CalcError(f"\"{n.id}\" isn't something I can work out.")
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = self.ev(n.operand)
            return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp):
            a = self.ev(n.left)
            r = n.right
            if isinstance(n.op, (ast.Add, ast.Sub)) and _is_pct(r):
                b = a * self.ev(r.args[0]) / 100   # 200 + 10% = 220
            else:
                b = self.ev(r)
            if isinstance(n.op, ast.Add):
                return a + b
            if isinstance(n.op, ast.Sub):
                return a - b
            if isinstance(n.op, ast.Mult):
                return a * b
            if isinstance(n.op, (ast.Div, ast.Mod, ast.FloorDiv)):
                if b == 0:
                    raise CalcError("Can't divide by zero.")
                if isinstance(n.op, ast.Div):
                    return a / b
                return a % b if isinstance(n.op, ast.Mod) else float(a // b)
            if isinstance(n.op, ast.Pow):
                return self.pow(a, b)
        if _is_pct(n):
            return self.ev(n.args[0]) / 100
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and n.func.id in FUNCTIONS and len(n.args) == 1 \
                and not n.keywords:
            return self.call(n.func.id, self.ev(n.args[0]))
        raise CalcError("Check the expression - something's missing.")


def fmt(v, digits=15):
    """A number the way a calculator shows it: up to 15 significant
    digits, thousands separators, scientific notation when it's huge or
    tiny, and no -0 or 0.30000000000000004."""
    if v != v:
        raise CalcError("That isn't a number.")
    if v in (float("inf"), float("-inf")):
        raise CalcError("That's too big to work out.")
    if abs(v) < 1e-12:
        return "0"
    r = float(f"{v:.{digits}g}")
    if abs(r) >= 1e15 or abs(r) < 1e-6:
        m, ex = f"{r:.{digits - 1}e}".split("e")
        return f"{m.rstrip('0').rstrip('.')}e{int(ex)}"
    out = f"{r:,.{digits}f}"
    return out.rstrip("0").rstrip(".") if "." in out else out


def evaluate(expr, angle=DEG, ans=0.0):
    """{"value": the answer as shown, "number": it as a float, "error":
    None} - or {"value": "", "number": None, "error": what to fix}. An
    empty expression is 0."""
    text = str(expr or "").strip()
    if not text:
        return {"value": "0", "number": 0.0, "error": None}
    try:
        s = _percent(_normalize(text))
        try:
            tree = ast.parse(s, mode="eval")
        except SyntaxError:
            raise CalcError("Check the expression - something's missing.") \
                from None
        v = _Eval(angle, ans).ev(tree)
        return {"value": fmt(v), "number": v, "error": None}
    except CalcError as e:
        return {"value": "", "number": None, "error": str(e)}
    except (OverflowError, RecursionError):
        return {"value": "", "number": None,
                "error": "That's too big to work out."}


# ---- the keypad itself ---------------------------------------------------
# What each key does to what's on the display, shared by the desktop's
# buttons (keypad_ui.py) and the web page's, so they behave the same.

OPS = ("+", "−", "×", "÷", "^")
FUNC_KEYS = {"sin": "sin(", "cos": "cos(", "tan": "tan(", "asin": "asin(",
             "acos": "acos(", "atan": "atan(", "ln": "ln(", "log": "log(",
             "sqrt": "√(", "cbrt": "∛(", "abs": "abs("}
BASIC_KEYS = [["AC", "⌫", "%", "÷"], ["7", "8", "9", "×"],
              ["4", "5", "6", "−"], ["1", "2", "3", "+"],
              ["±", "0", ".", "="]]
SCI_KEYS = [["sin", "cos", "tan", "(", ")"],
            ["asin", "acos", "atan", "pi", "e"],
            ["sq", "pow", "sqrt", "cbrt", "fact"],
            ["ln", "log", "tenx", "inv", "ans"]]
LABELS = {"asin": "sin⁻¹", "acos": "cos⁻¹", "atan": "tan⁻¹", "pi": "π",
          "sq": "x²", "pow": "xʸ", "sqrt": "√", "cbrt": "∛", "fact": "x!",
          "tenx": "10ˣ", "inv": "1/x", "ans": "Ans"}
def _key_operand_start(e):
    """Where the number, π, Ans or bracketed group at the end of the
    display starts (for √ pressed after a number)."""
    if e.endswith(")"):
        depth = 0
        for k in range(len(e) - 1, -1, -1):
            depth += {")": 1, "(": -1}.get(e[k], 0)
            if depth == 0:
                m = re.search(r"(sin⁻¹|cos⁻¹|tan⁻¹|[a-z]+|√|∛)$", e[:k])
                return m.start() if m else k
        return 0
    m = re.search(r"(\d[\d,]*\.?\d*|\.\d+|π|Ans)$", e)
    return m.start() if m else len(e)


_LAST_NUM = re.compile(r"(\d[\d,]*\.?\d*|\.\d+)$")


class Keypad:
    """A calculator's state: what's on the display (expr), the last answer
    (ans), degrees or radians, and whether = was just pressed."""

    def __init__(self, angle=DEG):
        self.expr = ""
        self.ans = 0.0
        self.expr_ans = 0.0        # what Ans means in the expression shown
        self.angle = angle
        self.done = False          # = was the last key
        self.history = []          # (expr, value), newest first

    def state(self):
        r = evaluate(self.expr, self.angle, self.expr_ans)
        return {"expr": self.expr or "0", "value": r["value"],
                "error": r["error"], "done": self.done, "angle": self.angle,
                "history": self.history[:10],
                "text": f"{self.expr} = {r['value']}" if self.expr and
                r["error"] is None else ""}

    def _answer_text(self):
        """The last answer to carry on from: its shown digits when they are
        the whole answer (2+3 = 5), else Ans, which keeps every digit (1/3
        = then x3 is 1, not 0.999999999999)."""
        if not self.ans:
            return "0"
        shown = fmt(self.ans).replace(",", "")
        try:
            exact = float(shown) == self.ans
        except ValueError:
            exact = False
        return shown if exact else "Ans"

    def press(self, key):
        k = str(key)
        e = self.expr
        if k == "AC":
            self.expr, self.done = "", False
            self.expr_ans = self.ans
            return self.state()
        if k in ("deg", "rad"):
            self.angle = k
            return self.state()
        if k == "⌫":
            if self.done:
                self.expr, self.done = "", False
                self.expr_ans = self.ans
                return self.state()
            for tok in sorted(list(FUNC_KEYS.values()) + ["Ans", "π"],
                              key=len, reverse=True):
                if e.endswith(tok):
                    self.expr = e[:-len(tok)]
                    return self.state()
            self.expr = e[:-1]
            return self.state()
        if k == "=":
            e = e.rstrip("+−×÷^")              # 3 + = is 3
            e += ")" * max(0, e.count("(") - e.count(")"))   # sin(30 → sin(30)
            self.expr = e
            r = evaluate(e, self.angle, self.expr_ans)
            if e and r["error"] is None:
                self.history.insert(0, (e, r["value"]))
                del self.history[20:]
                self.ans = r["number"]
                self.done = True
            return dict(self.state(), expr=e or "0")
        # after =, an operator carries on from the answer; anything else
        # starts a new calculation
        if self.done:
            self.done = False
            self.expr_ans = self.ans
            if k in OPS or k in ("%", "pow", "sq", "fact", "inv"):
                e = self._answer_text()
            else:
                e = ""
        if k.isdigit() or k == ".":
            if k == "." and _LAST_NUM.search(e) and \
                    "." in _LAST_NUM.search(e).group(1):
                return self.state()              # one point per number
            if e.endswith(("Ans", "π", ")", "!", "e")):
                e += "×"
            self.expr = e + k
        elif k in OPS:
            if not e:
                e = "0" if k != "−" else ""
            if e.endswith(OPS) and k != "−":
                e = e[:-1]                       # change the operator
            self.expr = e + k
        elif k == "±":
            m = _LAST_NUM.search(e)
            if m:
                start = m.start()
                if e[:start].endswith("(−"):
                    self.expr = e[:start - 2] + m.group(1)
                else:
                    self.expr = e[:start] + "(−" + m.group(1)
            else:
                self.expr = e + "(−"
        elif k in ("%", "(", ")"):
            self.expr = e + k
        elif k in ("sqrt", "cbrt") and e and (e[-1].isdigit() or e[-1] in ")π"
                                             or e.endswith("Ans")):
            # 9 then √ is √(9), as on a desk calculator (x² goes after too)
            start = _key_operand_start(e)
            self.expr = e[:start] + FUNC_KEYS[k] + e[start:] + ")"
        elif k in FUNC_KEYS:
            if e and (e[-1].isdigit() or e.endswith((")", "π", "Ans"))):
                e += "×"
            self.expr = e + FUNC_KEYS[k]
        elif k == "pi":
            self.expr = e + ("×" if e and (e[-1].isdigit() or e[-1] == ")")
                             else "") + "π"
        elif k == "e":
            self.expr = e + ("×" if e and (e[-1].isdigit() or e[-1] == ")")
                             else "") + "e"
        elif k == "ans":
            self.expr = e + ("×" if e and (e[-1].isdigit() or e[-1] == ")")
                             else "") + "Ans"
        elif k == "sq":
            self.expr = e + "²"
        elif k == "pow":
            if e.endswith(OPS):
                e = e[:-1]                       # change the operator
            self.expr = (e or "0") + "^"
        elif k == "fact":
            self.expr = e + "!"
        elif k == "tenx":
            self.expr = e + ("×" if e and e[-1].isdigit() else "") + "10^"
        elif k == "inv":
            self.expr = f"1÷({e})" if e else "1÷("
        else:
            raise CalcError(f"Unknown key {k!r}.")
        return self.state()
