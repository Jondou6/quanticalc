"""Siding & Trim (Dec 23)."""
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import exterior


def test_vinyl_house():
    r = exterior.siding(160, 9, gables=2, gable_width=30, gable_rise=7.5,
                        openings=12)
    assert r["gable_sf"] == 225 and r["net_sf"] == 1485     # 1,440 + 225 - 180
    assert r["squares"] == pytest.approx(16.335)
    assert r["pieces"] == 205                               # 8 SF per 12' panel
    assert r["starter_pieces"] == 14 and r["j_pieces"] == 21
    assert r["j_lf"] == pytest.approx(192 + 4 * 16.7705, abs=1e-3)
    assert r["outside_posts"] == 4 and r["nails_lb"] == 17


def test_fiber_cement_two_story():
    r = exterior.siding(120, 18, kind="fiber", outside_corners=6,
                        inside_corners=2, waste_pct=12)
    assert r["pieces"] == 346             # 2,419.2 SF / 7 SF per 12' board
    assert r["outside_posts"] == 12 and r["inside_posts"] == 4
    assert r["nails_lb"] == 37


def test_refuses_no_walls():
    with pytest.raises(ValueError):
        exterior.siding(0, 9)


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    names = w.open(units="imperial")["tabs"]
    st = w.tab(names.index("Siding"))
    assert "16.3 squares, 205 pieces" in st["result"], st["result"]
    print("ok")
''')


def test_form_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True,
                       text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
