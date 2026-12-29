"""The Calculator card's tab: a regular calculator, and a scientific one a
tap away. The keys' behaviour and the math are the engine's (keypad.py),
so the desktop and the web page work alike; this is only the buttons."""
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout,
                               QLineEdit, QPushButton, QVBoxLayout, QWidget)

from ..engine import conpad, ftin
from ..engine import keypad as kp
from .calculators_ui import _ResultLabel


class KeypadTab(QWidget):
    NO_ADD = "The calculator has nothing to add to an estimate"

    def __init__(self, doc=None):
        super().__init__()
        self.doc = doc
        self.pad = kp.Keypad()
        self.ft = ftin.FtInPad()
        self.con = conpad.ConPad()
        self.v = QVBoxLayout(self)
        self.out = _ResultLabel()
        self.out.setObjectName("calcResult")
        self.out.setWordWrap(True)
        self.v.addWidget(self.out)

        bar = QHBoxLayout()
        self.basic_btn = self._toggle("Basic", lambda: self.set_mode("basic"))
        self.con_btn = self._toggle("Construction",
                                    lambda: self.set_mode("con"))
        self.sci_btn = self._toggle("Scientific",
                                    lambda: self.set_mode("sci"))
        self.ftin_btn = self._toggle("Feet-Inch",
                                     lambda: self.set_mode("ftin"))
        self.deg_btn = self._toggle("Deg", lambda: self.key("deg"))
        self.rad_btn = self._toggle("Rad", lambda: self.key("rad"))
        # Feet-Inch answers round to this fraction of an inch
        self.denom = QComboBox()
        self.denom.setObjectName("calcChip")
        for d in ftin.DENOMS:
            self.denom.addItem(f"1/{d}\"", d)
        self.denom.setCurrentIndex(ftin.DENOMS.index(16))
        self.denom.setToolTip("Round answers to this fraction of an inch")
        self.denom.currentIndexChanged.connect(
            lambda _i: self.key(f"1/{self.denom.currentData()}"))
        for b in (self.basic_btn, self.con_btn, self.sci_btn, self.ftin_btn):
            bar.addWidget(b)
        bar.addStretch(1)
        for b in (self.deg_btn, self.rad_btn, self.denom):
            bar.addWidget(b)
        self.v.addLayout(bar)

        # what's typed: the keys add to it, and it can be typed into too
        self.display = QLineEdit()
        self.display.setObjectName("keypadDisplay")
        self.display.setPlaceholderText("0")
        self.display.textEdited.connect(self._typed)
        self.display.returnPressed.connect(lambda: self.key("="))
        self.v.addWidget(self.display)

        self.sci = QWidget()
        g = QGridLayout(self.sci)
        g.setContentsMargins(0, 0, 0, 0)
        for r, row in enumerate(kp.SCI_KEYS):
            for c, k in enumerate(row):
                g.addWidget(self._key(k, "keyFn"), r, c)
        self.v.addWidget(self.sci)

        self.basic = QWidget()
        g = QGridLayout(self.basic)
        g.setContentsMargins(0, 0, 0, 0)
        for r, row in enumerate(kp.BASIC_KEYS):
            for c, k in enumerate(row):
                g.addWidget(self._key(k, self._role(k)), r, c)
        self.v.addWidget(self.basic)

        self.ftgrid = QWidget()
        g = QGridLayout(self.ftgrid)
        g.setContentsMargins(0, 0, 0, 0)
        for r, row in enumerate(ftin.KEYS):
            for c, k in enumerate(row):
                role = ("keyFn" if k in ("ft", "in", "/", "yd", "m", "(", ")")
                        else self._role(k))
                b = self._key(k, role)
                b.setText(ftin.LABELS.get(k, k))
                g.addWidget(b, r, c)
        self.v.addWidget(self.ftgrid)

        # the Construction keypad (Dec 29): store-and-solve keys on top
        self.congrid = QWidget()
        g = QGridLayout(self.congrid)
        g.setContentsMargins(0, 0, 0, 0)
        for r, row in enumerate(conpad.KEYS):
            for c, k in enumerate(row):
                role = ("keyOp" if k in conpad.LABELS and k not in ("ft", "in", "/", "sq", "sqrt", "oc")
                        else "keyFn" if k in ("ft", "in", "/", "yd", "m", "mm", "oc", "sq",
                                              "sqrt", "M+", "MR", "MC")
                        else self._role(k))
                b = self._key(k, role)
                b.setText(conpad.LABELS.get(k, kp.LABELS.get(k, k)))
                g.addWidget(b, r, c)
        self.v.addWidget(self.congrid)
        self.v.addStretch(1)
        self.set_mode("basic")
        self.show_state(self.pad.state())

    @staticmethod
    def _role(k):
        return ("keyEq" if k == "=" else
                "keyOp" if k in ("÷", "×", "−", "+") else
                "keyFn" if k in ("AC", "⌫", "%", "±") else "keyNum")

    def _toggle(self, text, fn):
        b = QPushButton(text)
        b.setObjectName("calcChip")
        b.setCheckable(True)
        b.setMinimumWidth(64 if len(text) < 5 else 104)
        b.clicked.connect(lambda _c=False: fn())
        return b

    def _key(self, k, role):
        b = QPushButton(kp.LABELS.get(k, k))
        b.setObjectName(role)
        b.setMinimumHeight(48)
        b.clicked.connect(lambda _c=False, key=k: self.key(key))
        return b

    def set_mode(self, mode):
        self.mode = mode if mode in ("sci", "ftin", "con") else "basic"
        ft = self.mode in ("ftin", "con")
        self.sci.setVisible(self.mode == "sci")
        self.basic.setVisible(not ft)
        self.ftgrid.setVisible(self.mode == "ftin")
        self.congrid.setVisible(self.mode == "con")
        self.basic_btn.setChecked(self.mode == "basic")
        self.con_btn.setChecked(self.mode == "con")
        self.sci_btn.setChecked(self.mode == "sci")
        self.ftin_btn.setChecked(self.mode == "ftin")
        self.deg_btn.setVisible(self.mode == "sci")
        self.rad_btn.setVisible(self.mode == "sci")
        self.denom.setVisible(ft)
        self.display.setPlaceholderText("12' 6-3/8\"" if ft else "0")
        self.show_state(self._pad().state())

    def _pad(self):
        mode = getattr(self, "mode", "basic")
        return self.ft if mode == "ftin" else self.con if mode == "con" \
            else self.pad

    def _typed(self, text):
        pad = self._pad()
        pad.expr = text
        pad.expr_ans = pad.ans
        pad.done = False
        if hasattr(pad, "label"):
            pad.label = None
        self.show_state(pad.state(), keep_display=True)

    def key(self, k):
        pad = self._pad()
        try:
            st = pad.press(k)
        except (kp.CalcError, ftin.FtInError):
            return pad.state()
        self.show_state(st, show_error=(k == "=" or k in conpad.LABELS
                                        and k not in ("ft", "in", "/")))
        return st

    def show_state(self, st, keep_display=False, show_error=False):
        """The answer as it's typed (big once = is pressed); an error only
        after =, so half-typed sums don't flash red."""
        if not keep_display:
            self.display.setText("" if st["expr"] == "0" else st["expr"])
        self.deg_btn.setChecked(st.get("angle") == kp.DEG)
        self.rad_btn.setChecked(st.get("angle") == kp.RAD)
        if st["error"]:
            html = (f"<span style='color:#f05252'>{st['error']}</span>"
                    if show_error else "<span style='color:gray'>…</span>")
        else:
            size = "xx-large" if st["done"] else "x-large"
            html = f"<span style='font-size:{size}'><b>{_esc(st['value'])}</b></span>"
            if st.get("lines"):
                html += ("<br><span style='color:gray'>" +
                         " &middot; ".join(_esc(x) for x in st["lines"]) +
                         "</span>")
        if getattr(self, "mode", "") == "con":
            html += _con_html(st)
        self.out.setText(html)
        self.state = st

    def text(self):
        return self._pad().state()["text"]


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _con_html(st):
    """The Construction keypad's stored values and its last solve, with
    the steps that got there."""
    items = [f"{k} {v}" for k, v in st.get("stored") or []]
    if st.get("memory"):
        items.append(f"M {st['memory']}")
    out = ("<br><span style='color:gray'>" + _esc(" · ".join(items) if items else
           "Type a value and press Rise, Run, Diag or Pitch to store it; press a key "
           "with nothing typed to solve it.") + "</span>")
    s = st.get("solved")
    if s:
        out += f"<br><b>{_esc(s['title'])}</b><table>" + "".join(
            f"<tr><td style='color:gray;padding-right:10px'>{_esc(a)}</td>"
            f"<td><b>{_esc(b)}</b></td></tr>" for a, b in s["rows"]) + "</table>"
        if s.get("steps"):
            out += ("<b>How it's worked out</b><ol>" +
                    "".join(f"<li>{_esc(x)}</li>" for x in s["steps"]) + "</ol>")
    return out
