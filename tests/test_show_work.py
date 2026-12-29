"""Show your work (Dec 24): each step with its numbers, under the answer."""


def test_work_under_the_answers(qapp):
    from quanticalc.ui import calculators_ui as cu, geocalc_ui as g
    t = cu.ConcreteTab()
    w = t.work()
    assert w[0][0] == "One piece: 20 ft × 20 ft × 4 in ÷ 12 = 133.33 cu ft"
    assert "order 5.25 CY" in w[3][0]
    assert "How it's worked out" in t.out.text()

    s = g.StairsTab()
    w = s.work()
    assert w[0] == ('Risers: 8\' 10-1/2" floor to floor ÷ 7-3/4" largest '
                    'riser = 13.74, rounded up = 14', "IRC R311.7.5.1")
    assert any(x[0].startswith("Comfort: 2 × riser + tread") for x in w)

    r = g.RampTab()
    assert r.work()[2][0] == "Each run is 2' 6\" × 12 (slope 1:12) = 30' long"

    e = g.EgressTab()
    assert ("Occupant load: 80 + 100 = 180", "IBC 1004.1.2") in e.work()

    rt = g.RetainingTab()
    assert rt.work()[1][0].startswith("Courses: 3' 9\" ÷ 6\" block")
    for i in (1, 2):
        rt.type.setCurrentIndex(i)
        assert any(x[0].startswith("Verticals:") for x in rt.work())
        assert "How it's worked out" in rt.out.text()


def test_tabs_without_work_show_nothing(qapp):
    from quanticalc.ui import calculators_ui as cu
    from quanticalc.ui import tradecalc_ui as tu
    t = tu.ConverterTab()
    assert t.work_lines() == [] and t.work_html() == ""


def test_every_estimating_calculator_shows_work(qapp):
    from quanticalc.ui.calculators_ui import CalculatorDialog
    d = CalculatorDialog(None, None)
    want = {"Concrete", "Brick && Block", "Roofing", "Earthwork",
            "Aggregate / Asphalt", "Drywall", "Paint", "Tiles && Flooring",
            "Framing && Lumber", "Right Triangle", "Rafter", "Circles && Arcs",
            "Fence", "Deck", "Pavers", "Siding", "Spacing",
            "Lumber && Cut List", "Stairs", "Ramp (ADA)", "Egress",
            "Retaining Wall", "Rebar", "Beam / Header", "Column / Post",
            "Footing Size", "Metal Studs", "Structural Steel", "Electrical",
            "Ductwork", "Haul", "Plaster && Stucco", "Steel && Rebar Weight",
            "Parking Lot"}
    seen = set()
    for i in range(d.tabs.count()):
        d.tabs.setCurrentIndex(i)
        t = d._tab()
        name = d.tabs.tabText(i)
        lines = t.work_lines() if hasattr(t, "work_lines") else []
        if name in want:
            assert lines, name
            assert "How it's worked out" in t.out.text(), name
            for text, _ref in lines:
                assert "{" not in text and "nan" not in text.lower(), (name, text)
            seen.add(name)
    assert seen == want


def test_numbers_read_right(qapp):
    from quanticalc.ui import calculators_ui as cu
    from quanticalc.ui.work import _n
    assert (_n(1480, 0), _n(2.30), _n(0.5), _n(1234.5, 1)) == ("1,480", "2.3", "0.5", "1,234.5")
    t = cu.DrywallTab()
    assert ("Tape: 4,000 ÷ 1,000 × 370 LF = 1,480 LF", "") in t.work()


def test_structural_and_mep_steps(qapp):
    from quanticalc.ui import calculators_ui as cu, geocalc_ui  # noqa: F401
    b = cu.BeamTab()
    assert ("Moment: w × L² ÷ 8 = 200 × 10² ÷ 8 = 2,500 ft-lb at midspan", "") in b.work()
    f = cu.FootingTab()
    assert f.work()[1][0].endswith("= 3' 4\"")
    e = cu.ElectricalTab()
    assert e.work()[0][0].endswith("= 7.9 V") and e.work()[0][1] == "NEC Ch. 9 Table 8"
