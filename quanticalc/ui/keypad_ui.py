"""The Calculator card's tab: a regular calculator, and a scientific one a
tap away. The keys' behaviour and the math are the engine's (keypad.py),
so the desktop and the web page work alike; this is only the buttons."""
from PySide6.QtWidgets import (QComboBox, QGridLayout, QHBoxLayout,
                               QLineEdit, QPushButton, QVBoxLayout, QWidget)

from ..engine import ftin
from ..engine import keypad as kp
from .calculators_ui import _ResultLabel


class KeypadTab(QWidget):
    NO_ADD = "The calculator has nothing to add to an estimate"

    def __init__(self, doc=None):
        super().__init__()
        self.doc = doc
        self.pad = kp.Keypad()
        self.ft = ftin.FtInPad()
        self.v = QVBoxLayout(self)
        self.out = _ResultLabel()
        self.out.setObjectName("calcResult")
        self.out.setWordWrap(True)
        self.v.addWidget(self.out)

        bar = QHBoxLayout()
        self.basic_btn = self._toggle("Basic", lambda: self.set_mode("basic"))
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
        for b in (self.basic_btn, self.sci_btn, self.ftin_btn):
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
        self.mode = mode if mode in ("sci", "ftin") else "basic"
        ft = self.mode == "ftin"
        self.sci.setVisible(self.mode == "sci")
        self.basic.setVisible(not ft)
        self.ftgrid.setVisible(ft)
        self.basic_btn.setChecked(self.mode == "basic")
        self.sci_btn.setChecked(self.mode == "sci")
        self.ftin_btn.setChecked(ft)
        self.deg_btn.setVisible(self.mode == "sci")
        self.rad_btn.setVisible(self.mode == "sci")
        self.denom.setVisible(ft)
        self.display.setPlaceholderText("12' 6-3/8\"" if ft else "0")
        self.show_state(self._pad().state())

    def _pad(self):
        return self.ft if getattr(self, "mode", "basic") == "ftin" \
            else self.pad

    def _typed(self, text):
        pad = self._pad()
        pad.expr = text
        pad.expr_ans = pad.ans
        pad.done = False
        self.show_state(pad.state(), keep_display=True)

    def key(self, k):
        pad = self._pad()
        try:
            st = pad.press(k)
        except (kp.CalcError, ftin.FtInError):
            return pad.state()
        self.show_state(st, show_error=(k == "="))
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
        self.out.setText(html)
        self.state = st

    def text(self):
        st = self._pad().state()
        if st.get("lines") and st["text"]:
            return st["text"] + " (" + ", ".join(st["lines"]) + ")"
        return st["text"]


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))
