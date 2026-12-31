"""Stairs to the IRC or the IBC (Dec 24)."""
import math

import pytest

from quanticalc.engine import stairs as st


def fails(p):
    return [c for c in p["checks"] if c[0] is False]


def test_residential_straight():
    p = st.plan(106.5)
    assert p["short"] == "IRC" and p["risers"] == 14 and p["treads"] == 13
    assert p["riser"] == pytest.approx(7.607, abs=1e-3) and p["run"] == 130
    assert p["width"] == 36 and p["nosing"] == 0.75 and p["ok"]
    assert p["landings"] == 0 and p["stringers"] == 4 and p["stringer_stock"] == 16
    assert p["opening_needed"] == pytest.approx(118.3, abs=0.1)
    r = 106.5 / 14
    assert p["throat"] == pytest.approx(11.25 - r * 10 / math.hypot(r, 10))
    refs = [c[2] for c in p["checks"]]
    assert "IRC R311.7.5.1" in refs and "IRC R311.7.2" not in refs


def test_commercial_is_different():
    p = st.plan(106.5, code="ibc")
    assert p["short"] == "IBC" and p["risers"] == 16          # 7" risers
    assert p["tread"] == 11 and p["width"] == 44 and p["nosing"] == 0
    assert p["ok"] and any("42\"" in c[1] for c in p["checks"])  # guards
    small = st.plan(106.5, code="ibc", occupants_50=False)
    assert small["width"] == 36
    bad = st.plan(106.5, code="ibc", riser_max=7.75, tread=10, width=36)
    texts = " ".join(c[1] for c in fails(bad))
    assert "Risers" in texts and "Treads" in texts and "Width" in texts


def test_residential_limits_fail():
    p = st.plan(106.5, riser_max=8.25, tread=9, width=32, nosing=0)
    refs = {c[2] for c in fails(p)}
    assert refs == {"IRC R311.7.5.1", "IRC R311.7.5.2", "IRC R311.7.5.3",
                    "IRC R311.7.1"}


def test_long_rise_gets_a_landing():
    p = st.plan(168, code="ibc", width=48)                 # 14' floor to floor
    assert [f["risers"] for f in p["flights"]] == [12, 12]
    assert p["auto_landings"] == 1 and p["landing_depth"] == 48   # capped
    assert p["length"] == pytest.approx(242 + 48)
    irc = st.plan(160)                                      # over 151"
    assert irc["landings"] == 1 and irc["landing_depth"] == 36


def test_l_and_u_layouts():
    L = st.plan(120, layout="L")
    assert [f["risers"] for f in L["flights"]] == [8, 8]
    assert L["length"] == pytest.approx(70 + 36) and L["depth"] == pytest.approx(36 + 70)
    U = st.plan(144, code="ibc", layout="U", width=44, landing_at=10)
    assert [f["risers"] for f in U["flights"]] == [10, 11]
    assert U["depth"] == 88 and U["landing_depth"] == 44
    assert U["length"] == pytest.approx(max(9, 10) * 11 + 44)


def test_opening_and_space_checks():
    p = st.plan(144, code="ibc", layout="U", width=44, opening=100)
    assert not p["ok"] and fails(p)[0][2] == "IBC 1011.3"
    q = st.plan(106.5, space=120)
    assert not q["ok"] and "needs 10.0\" more" in fails(q)[0][1]


def test_drawing():
    # Dec 31: side, plan and 3D for every layout, each marked QuantiCalc
    for kw in ({}, {"landings_wanted": 1}, {"layout": "L"}, {"layout": "U"},
               {"code": "ibc", "width": 48, "landings_wanted": 2}):
        svg = st.diagram(st.plan(120 if "code" not in kw else 168, **kw))
        assert svg.startswith("<svg") and svg.count("<svg") == 3
        for view in ("Side view", "Plan view", "3D view"):
            assert f'aria-label="{view}"' in svg
        assert svg.count("Made with QuantiCalc") == 3
        assert "headroom" in svg and "Opening" in svg and ">UP<" in svg
        assert "Plan:" in svg and "3D:" in svg


def test_plan_numbers_every_tread_and_sizes_landings():
    p = st.plan(120, landings_wanted=1)
    plan = st.plan_view(p)
    n = sum(f["treads"] for f in p["flights"])
    for k in range(1, n + 1):
        assert f">{k}</text>" in plan
    assert "Landing" in plan and "3' × 3'" in plan
    assert "14' 8\" long" in plan            # the length with the landing
    u = st.plan_view(st.plan(120, layout="U"))
    assert "3' × 6'" in u                   # the U landing spans both flights


def test_pieces_fit_the_plan_size():
    for kw in ({}, {"landings_wanted": 1}, {"layout": "L"}, {"layout": "U"}):
        p = st.plan(120, **kw)
        x0, y0, x1, y1 = st._pieces(p)["box"]
        assert x1 - x0 == pytest.approx(p["length"])
        assert y1 - y0 == pytest.approx(p["depth"])


def test_up_arrow_turns_on_the_landing():
    p = st.plan(120, layout="U")
    pc = st._pieces(p)
    pts = st._walk(pc, p["width"])
    (lx, ly, la, lb), _ = pc["landings"][0]
    assert any(abs(x - (lx + la / 2)) < 1e-6 for x, _ in pts)


def test_refuses():
    with pytest.raises(st.StairError):
        st.plan(0)


def test_landings_you_choose_on_a_straight_run():
    p = st.plan(106.5, landings_wanted=1)
    assert [f["risers"] for f in p["flights"]] == [7, 7]
    (land,) = p["landing_list"]
    assert land["after"] == 7 and land["height"] == pytest.approx(53.25)
    assert land["frame"] == pytest.approx(52.25) and land["depth"] == 36
    assert p["length"] == pytest.approx(6 * 10 * 2 + 36)
    assert p["length_with_ends"] == pytest.approx(p["length"] + 72)
    assert [f["stock"] for f in p["flights"]] == [8, 8]
    q = st.plan(106.5, landings_wanted=1, landing_at=5)
    assert [f["risers"] for f in q["flights"]] == [5, 9]
    two = st.plan(168, code="ibc", width=48, landings_wanted=2)
    assert [l["height"] for l in two["landing_list"]] == [56, 112]


def test_u_landing_spans_both_flights():
    (land,) = st.plan(120, layout="U")["landing_list"]
    assert land["width"] == 72 and land["height"] == 60
    assert "Landing 5'" in st.diagram(st.plan(120, layout="U"))
