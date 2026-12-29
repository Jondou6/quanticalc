"""Dec 29 (Jon): opening the Calculators froze QuantiSheet for 11 s on
Windows, because all 36 calculators were built before the window showed.
Each is now built the first time it is shown or used."""
from quanticalc.engine import calcunits as cu
from quanticalc.ui import host


def _dlg(qapp, tab="home", units=None):
    from quanticalc.ui.calculators_ui import CalculatorDialog
    return CalculatorDialog(None, None, tab, units)


def test_opens_with_only_the_current_calculator_built(qapp):
    d = _dlg(qapp)
    assert d.tabs.count() >= 36
    assert len(d._lazy) == d.tabs.count() - 1      # only tab 0 built
    assert d.tabs.widget(5).widget() is None


def test_switching_builds_that_one(qapp):
    d = _dlg(qapp)
    i = d.titles.index("Stairs")
    d.open_card({"tab": i})
    assert i not in d._lazy
    assert d._tab() is d.stairs
    assert d.tabs.widget(i).widget() is d.stairs
    assert d._tab().out.objectName() == "calcResult"   # answer first


def test_asking_by_name_builds_it(qapp):
    d = _dlg(qapp)
    beam = d.beam
    assert beam is d.beam and beam is d._tab_at(d.titles.index(
        "Beam / Header"))


def test_metric_reaches_a_calculator_built_later(qapp):
    d = _dlg(qapp, units=cu.METRIC)
    d.set_units(cu.METRIC, remember=False)
    assert d.tiles.mode == cu.METRIC
    assert d.rebar.out.show_metric is True
    d.set_units(cu.IMPERIAL, remember=False)
    assert d.rebar.out.show_metric is False
    assert d.framing.mode == cu.IMPERIAL


def test_host_hears_of_each_calculator_built(qapp, monkeypatch):
    seen = []
    monkeypatch.setattr(host.current, "widgets_added",
                        lambda w: seen.append(w), raising=False)
    d = _dlg(qapp)
    seen.clear()
    d.open_card({"tab": d.titles.index("Fence")})
    assert seen == [d.fence]


def test_unknown_names_still_raise(qapp):
    import pytest
    d = _dlg(qapp)
    with pytest.raises(AttributeError):
        d.no_such_calculator
