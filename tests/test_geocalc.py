"""Stairs, right triangles and rafters, circles and arcs (Dec 23)."""
import math
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import geocalc as gc


def test_stairs_residential():
    r = gc.stairs(106.5)                     # 8' 10-1/2" floor to floor
    assert r["risers"] == 14 and r["treads"] == 13
    assert r["riser"] == pytest.approx(7.607, abs=1e-3)
    assert r["run"] == 130 and r["ok"]
    assert r["stringer"] == pytest.approx(math.hypot(106.5, 140))
    assert r["first_riser_cut"] == pytest.approx(r["riser"] - 1)


def test_stairs_flags_code_problems():
    r = gc.stairs(106.5, max_riser=8.5, tread=9, code="irc")
    assert not r["ok"]
    assert any("over 7.75" in n for n in r["notes"])
    assert any("under 10" in n for n in r["notes"])
    r = gc.stairs(100, max_riser=7, tread=11, code="ibc")
    assert r["risers"] == 15 and r["ok"]


def test_triangle_any_two():
    r = gc.triangle(rise=36, run=48)
    assert r["diagonal"] == pytest.approx(60) and r["pitch"] == pytest.approx(9)
    r = gc.triangle(run=96, pitch=6)
    assert r["rise"] == pytest.approx(48)
    assert r["diagonal"] == pytest.approx(107.3313, abs=1e-4)
    r = gc.triangle(rise=30, diagonal=50)
    assert r["run"] == pytest.approx(40)
    r = gc.triangle(diagonal=100, angle=30)
    assert r["rise"] == pytest.approx(50)
    assert r["other_angle"] == pytest.approx(60)


@pytest.mark.parametrize("kw", [dict(rise=1), dict(rise=1, run=2, diagonal=3),
                                dict(rise=5, diagonal=4), dict(run=1, angle=95),
                                dict(rise=0, run=4)])
def test_triangle_refuses(kw):
    with pytest.raises(gc.GeoError):
        gc.triangle(**kw)


def test_rafter():
    r = gc.rafter(144, 6, 12, 1.5)           # 24' span, 6/12, 1' overhang
    slope = math.hypot(12, 6) / 12
    assert r["body"] == pytest.approx(143.25 * slope)
    assert r["tail"] == pytest.approx(12 * slope)
    assert r["length"] == pytest.approx(155.25 * slope)
    assert r["plumb_angle"] == pytest.approx(26.565, abs=1e-3)
    assert r["per_foot"] == pytest.approx(13.4164, abs=1e-4)


def test_circles_and_arcs():
    r = gc.circle(diameter=36)
    assert r["area_sf"] == pytest.approx(math.pi * 18 ** 2 / 144)
    assert gc.circle(circumference=r["circumference"])["diameter"] == \
        pytest.approx(36)
    assert gc.circle(area_sf=r["area_sf"])["radius"] == pytest.approx(18)
    half = gc.arc_from_chord(120, 60)
    assert half["radius"] == pytest.approx(60)
    assert half["length"] == pytest.approx(math.pi * 60)
    a = gc.arc_from_chord(120, 12)
    assert a["radius"] == pytest.approx(156)
    b = gc.arc_from_radius(156, a["angle"])
    assert b["chord"] == pytest.approx(120) and b["rise"] == pytest.approx(12)
    with pytest.raises(gc.GeoError):
        gc.arc_from_chord(10, 6)


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    names = w.open(units="imperial")["tabs"]
    def row(st, label):
        return next(r for r in st["rows"] if r.get("label", "").startswith(label))
    st = w.tab(names.index("Stairs"))
    assert '14 risers of 7-5/8"' in st["result"], st["result"]
    st = w.set(row(st, "Floor to floor")["id"], "9' 1\\"")
    assert '15 risers of 7-1/4"' in st["result"], st["result"]
    st = w.tab(names.index("Right Triangle"))
    assert "Diagonal 8' 11-5/16\\"" in st["result"], st["result"]
    st = w.set(row(st, "Know")["id"], 1)
    assert "Diagonal 8' 11-5/16\\"" in st["result"], st["result"]
    st = w.tab(names.index("Rafter"))
    assert "Rafter 14' 5-9/16\\" long" in st["result"], st["result"]
    st = w.tab(names.index("Circles & Arcs"))
    assert "Area 7.07 SF" in st["result"], st["result"]
    st = w.set(row(st, "Know")["id"], 2)
    assert "Curve 10' 3-3/16\\" long" in st["result"], st["result"]
    st = w.units("metric")
    assert "mm" in st["result"] or " m" in st["result"], st["result"]
    print("ok")
''')


def test_forms_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True,
                       text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
