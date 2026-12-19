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
            "can_add": hasattr(tab, "estimate_rows"),
            # Dec 18: the card home, the card's quick switches, the units
            "page": getattr(dlg, "page", "calc"), "cards": dlg.cards,
            "chips": card["tabs"] if card and len(card["tabs"]) > 1 else [],
            "units": dlg.units}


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
