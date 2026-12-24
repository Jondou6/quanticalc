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
    t = cu.EarthworkTab()
    assert t.work_lines() == [] and t.work_html() == ""
