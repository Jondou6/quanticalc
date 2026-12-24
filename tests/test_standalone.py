"""QuantiCalc on its own: the engine and the forms with no host app."""
from decimal import Decimal

from quanticalc.engine import calchome, calcunits, haul


def test_sixteen_cards_and_search():
    assert len(calchome.CARDS) == 27           # 15 + Calculator (Dec 19) + 6 (Dec 23) + 5 (Dec 24)
    keys = [c[0] for c in calchome.CARDS]
    assert len(set(keys)) == 27


def test_haul_engine():
    r = haul.haul({"cy_bank": 1000, "swell_pct": 25, "miles": 5})
    assert r["loose_cy"] == Decimal("1250.0")
    assert r["trucks"] == r["trucks_needed"] > 0


def test_units_remembered_through_a_plugged_store():
    seen = {}
    calcunits.use_store(seen.get, seen.__setitem__)
    try:
        assert calcunits.get() == calcunits.IMPERIAL
        calcunits.remember(calcunits.METRIC)
        assert calcunits.get() == calcunits.METRIC
    finally:
        calcunits._store = None


def test_dialog_without_a_host(qapp):
    from quanticalc.ui import calculators_ui as ui, host
    assert host.current.name == "QuantiCalc"
    d = ui.CalculatorDialog(None, None)
    assert d.tabs.count() >= 21
    assert not d.add_btn.isEnabled()          # no estimate on its own
    assert d.roofing.report_btn.isHidden()    # no roof-report reader
    titles = [d.tabs.tabText(i).replace("&&", "&")
              for i in range(d.tabs.count())]
    cards = calchome.cards(titles)
    assert all(c["tab"] is not None for c in cards if c["key"] != "more")
