"""My List (Dec 23)."""
import pytest

from quanticalc.engine import calcunits, joblist


@pytest.fixture
def store():
    saved = calcunits._store
    box = {}
    calcunits.use_store(box.get, box.__setitem__)
    yield box
    calcunits._store = saved


def test_add_remove_clear(store):
    assert joblist.load() == []
    assert joblist.add("") == "empty"
    assert joblist.add("32 gal finish", "Paint") == "added"
    assert joblist.add("Paint - 32 gal finish", "Paint") == "same"
    assert joblist.add("Stairs - 14 risers", "Stairs") == "added"
    assert joblist.as_text() == "1. Paint - 32 gal finish\n2. Stairs - 14 risers"
    assert joblist.remove(0) == ["Stairs - 14 risers"]
    assert joblist.remove(5) == ["Stairs - 14 risers"]
    joblist.clear()
    assert joblist.load() == []


def test_keeps_the_last_hundred(store):
    for i in range(105):
        joblist.add(f"answer {i}")
    items = joblist.load()
    assert len(items) == 100 and items[-1] == "answer 104"


def test_bad_store_is_harmless(store):
    store[joblist.KEY] = "not json"
    assert joblist.load() == []
    calcunits._store = None
    assert joblist.save(["x"]) is False


def test_desktop_buttons(qapp, store):
    from quanticalc.ui.calculators_ui import CalculatorDialog
    d = CalculatorDialog(None, None)
    d.tabs.setCurrentIndex(d.titles.index("Stairs"))
    assert d.add_to_list() == "added"
    assert d.list_btn.text() == "My List (1)"
    d.tabs.setCurrentIndex(d.titles.index("Calculator"))
    d.keypad.set_mode("ftin")
    for k in ["1", "2", "ft", "="]:
        d.keypad.key(k)
    assert d.add_to_list() == "added"
    items = joblist.load()
    assert items[0].startswith("Stairs - 14 risers")
    assert items[1] == "Feet-Inch - 12' = 12' (12 ft, 144 in)"
    dlg = d.show_list()
    assert dlg.list_widget.count() == 2
    dlg.reject()


def test_recently_used_come_first_on_the_desktop(qapp, store):
    from quanticalc.engine import calchome
    from quanticalc.ui.calculators_ui import CalculatorDialog
    assert calchome.recent_first(["a", "b", "c"], ["c", "x"]) == ["c", "a", "b"]
    d = CalculatorDialog(None, None)
    home = d.home
    first = home.shown()[:2]
    assert first == ["calc", "concrete"]
    home._open(next(c for c in home.cards if c["key"] == "stairs"))
    home._open(next(c for c in home.cards if c["key"] == "paint"))
    assert home.shown()[:3] == ["paint", "stairs", "calc"]
    home.search.setText("stair")
    assert home.shown() == ["stairs"]
    assert calchome.recent()[:2] == ["paint", "stairs"]
