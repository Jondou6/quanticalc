"""The calculators on the web: the desktop's own Calculators dialog run
headless (webqt in place of Qt), driven by the page through these calls.

Moved from QuantiSheet's webapi.py (web stage W5, Dec 19) so QuantiSheet
on the web and QuantiCalc (web, iPhone, iPad, Android) run the same code
and get the same numbers and wording as the desktop. Every call returns
state(): the card home or the open calculator's rows to draw, its answer
and Copy Results text. The host may pass a drawing (doc) for From
takeoff; Add to Estimate stays with the host (QuantiSheet's calc_add)."""

_CALC = {"dlg": None, "doc": None, "reg": {}}


def dialog():
    return _CALC["dlg"]


def _dlg():
    dlg = _CALC["dlg"]
    if dlg is None:
        raise ValueError("Open the calculators first.")
    return dlg


def state():
    dlg = _dlg()
    from . import webqt
    from ..engine.calchome import card_for_tab
    tab = dlg._tab()
    rows, reg = webqt.form(tab)
    out = getattr(tab, "out", None)
    keep = []
    for r in rows:
        if out is not None and r.get("id") == out._qid:
            continue
        # a file picker (Import Roof Report...) isn't on the web yet
        if r.get("kind") == "button" and r.get("text", "").startswith("Import"):
            continue
        keep.append(r)
    _CALC["reg"] = reg
    try:
        text = tab.text()                  # Copy Results' own wording
    except (ValueError, AttributeError, KeyError, ZeroDivisionError):
        text = ""
    if getattr(out, "show_metric", False):
        from ..engine.calcunits import metric_beside
        text = metric_beside(text)
    card = card_for_tab(dlg.cards, dlg.tabs.currentIndex())
    return {"tab": dlg.tabs.currentIndex(), "text": text,
            "tabs": [dlg.tabs.tabText(i).replace("&&", "&")
                     for i in range(dlg.tabs.count())],
            "rows": keep, "result": out.text() if out is not None else "",
            # Dec 24: a drawing for tabs that make one (Stairs)
            "svg": _svg(tab),
            "can_add": hasattr(tab, "estimate_rows"),
            # Dec 18: the card home, the card's quick switches, the units
            "page": getattr(dlg, "page", "calc"), "cards": dlg.cards,
            "chips": card["tabs"] if card and len(card["tabs"]) > 1 else [],
            "units": dlg.units}


def _svg(tab):
    try:
        return tab.diagram() if hasattr(tab, "diagram") else ""
    except (ValueError, AttributeError, KeyError, ZeroDivisionError):
        return ""


def open(tab=None, units=None, doc=None):  # noqa: A001 - the page's word
    """Every calculator, run as on a PC. With no tab it opens on the card
    home; `units` is the page's remembered Imperial / Metric; `doc` (the
    host's open drawing, optional) lets a takeoff group fill the sizes."""
    from . import webqt
    webqt.install()
    from . import calculators_ui
    if _CALC["doc"] is not None and _CALC["doc"] is not doc:
        try:
            _CALC["doc"].close()
        except Exception:                                 # noqa: BLE001
            pass
    _CALC.update(doc=doc, dlg=calculators_ui.CalculatorDialog(
        None, doc, calculators_ui.HOME if tab in (None, "home") else int(tab),
        units=units))
    return state()


def tab(i):
    dlg = _CALC["dlg"]
    if dlg is not None:
        dlg.tabs.setCurrentIndex(int(i))
        dlg.show_calc()
    return state()


def home():
    """Back to the cards (the desktop's All calculators)."""
    _dlg().show_home()
    return state()


def units(u):
    """Imperial or Metric, for every calculator."""
    _dlg().set_units(u)
    return state()


def set(id, value=None):  # noqa: A001,A002 - the page's words
    from . import webqt
    w = _CALC["reg"].get(int(id))
    if w is None:
        raise ValueError("That field isn't on the form any more.")
    webqt.set_value(w, value)
    return state()


# ---- More: the Date and Time Calculators (Dec 19) ----------------------------
# The More card's calculators that need no drawing, run the same way: the
# desktop's own dialog, headless. Only Date and Time for now; Wood Sheathing
# and Traced Grades need a PDF and stay in QuantiSheet.
_MORE = {"dlg": None, "reg": {}}
MORE = {"datecalc": "Date and Time Calculators"}


def more_state():
    d = _MORE["dlg"]
    if d is None:
        raise ValueError("Open a calculator first.")
    from . import webqt
    page = d.pages[d.tabs.currentIndex()]
    rows, reg = webqt.form(d)
    keep = [r for r in rows if r.get("id") != page.out._qid and not (
        r.get("kind") == "button" and r.get("text") in ("Close",
                                                        "Copy Results"))]
    _MORE["reg"] = reg
    try:
        text = page.text()
    except (ValueError, AttributeError, KeyError, ZeroDivisionError):
        text = ""
    return {"page": "more", "title": MORE["datecalc"], "rows": keep,
            "result": page.out.text(), "text": text,
            "units": _CALC["dlg"].units if _CALC["dlg"] is not None else None}


def more_open(name="datecalc"):
    if name not in MORE:
        raise ValueError("That calculator isn't here yet.")
    from . import webqt
    webqt.install()
    from . import datecalc_ui
    _MORE["dlg"] = datecalc_ui.DateCalcDialog(None)
    return more_state()


def more_set(id, value=None):  # noqa: A002 - the page's word
    from . import webqt
    w = _MORE["reg"].get(int(id))
    if w is None:
        raise ValueError("That field isn't on the form any more.")
    webqt.set_value(w, value)
    return more_state()


# ---- the Calculator card's keypad (Dec 19) ----------------------------------
# The web page draws the keys itself (a grid of buttons reads better than a
# form); every key press comes here so the engine's Keypad decides what it
# does, the same as the desktop's buttons.
_PAD = {"pad": None}


def keypad_open():
    from ..engine import keypad as kp
    if _PAD["pad"] is None:
        _PAD["pad"] = kp.Keypad()
    return dict(_PAD["pad"].state(), page="keypad", basic=kp.BASIC_KEYS,
                sci=kp.SCI_KEYS, labels=kp.LABELS)


def keypad_press(key):
    from ..engine import keypad as kp
    if _PAD["pad"] is None:
        _PAD["pad"] = kp.Keypad()
    try:
        st = _PAD["pad"].press(key)
    except kp.CalcError:
        st = _PAD["pad"].state()
    return dict(st, page="keypad", pressed=key)


def keypad_set(expr):
    """Typed straight into the display (a keyboard)."""
    from ..engine import keypad as kp
    if _PAD["pad"] is None:
        _PAD["pad"] = kp.Keypad()
    _PAD["pad"].expr = str(expr or "")[:500]
    _PAD["pad"].done = False
    _PAD["pad"].expr_ans = _PAD["pad"].ans
    return dict(_PAD["pad"].state(), page="keypad")


# ---- the Feet-Inch keypad (Dec 23) ------------------------------------------
# Lengths in feet, inches and fractions (engine/ftin.py); drawn by the page
# like the other keypad, every press worked out here.
_FT = {"pad": None}


def _ftpad():
    from ..engine import ftin
    if _FT["pad"] is None:
        _FT["pad"] = ftin.FtInPad()
    return _FT["pad"]


def ftin_open():
    from ..engine import ftin
    return dict(_ftpad().state(), page="keypad", ftin=ftin.KEYS,
                ftlabels=ftin.LABELS, denoms=list(ftin.DENOMS))


def ftin_press(key):
    from ..engine import ftin
    try:
        st = _ftpad().press(key)
    except ftin.FtInError:
        st = _ftpad().state()
    return dict(st, page="keypad", pressed=key)


def ftin_set(expr):
    """Typed straight into the display (a keyboard)."""
    p = _ftpad()
    p.expr = str(expr or "")[:500]
    p.done = False
    p.close_in = False
    p.expr_ans = p.ans
    return dict(p.state(), page="keypad")


# ---- the Construction keypad (Dec 29) ---------------------------------------
# Feet-inch-fraction math with store-and-solve keys: rise, run, diag, pitch,
# hip/valley, jacks, stairs, circles, arcs, board feet, weight, studs
# (engine/conpad.py). Drawn by the page like the other keypads.
_CON = {"pad": None}


def _conpad():
    from ..engine import conpad
    if _CON["pad"] is None:
        _CON["pad"] = conpad.ConPad()
    return _CON["pad"]


def conpad_open():
    from ..engine import conpad, ftin
    return dict(_conpad().state(), page="keypad", con=conpad.KEYS,
                conlabels=conpad.LABELS, denoms=list(ftin.DENOMS))


def conpad_press(key):
    from ..engine import ftin
    try:
        st = _conpad().press(key)
    except ftin.FtInError:
        st = _conpad().state()
    return dict(st, page="keypad", pressed=key)


def conpad_set(expr):
    """Typed straight into the display (a keyboard)."""
    p = _conpad()
    p.expr = str(expr or "")[:500]
    p.done = False
    p.close_in = False
    p.label = None
    p.expr_ans = p.ans
    return dict(p.state(), page="keypad")
