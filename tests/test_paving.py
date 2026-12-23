"""Pavers & Parking (Dec 23)."""
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import paving


def test_pavers():
    r = paving.pavers(300, 8, 4, 0.125, 10, 6, 1, 70)
    assert r["per_sf"] == pytest.approx(4.2965, abs=1e-4)
    assert r["pavers"] == 1418
    assert r["base_tons"] == pytest.approx(5.5556 * 1.4, abs=1e-3)
    assert r["sand_tons"] == pytest.approx(0.9259 * 1.35, abs=1e-3)
    assert r["edge_pieces"] == 9 and r["polymeric_bags"] == 5
    assert paving.pavers(300, pattern="herringbone")["waste_pct"] == 15


def test_parking_lot():
    r = paving.parking_lot(20000, 2, 80, stalls=60, rows=4, stall_line_ft=18,
                           extra_lf=150, crack_lf=400, ada_stalls=3, arrows=4)
    assert r["seal_gal"] == 500 and r["seal_pails"] == 100 and r["seal_drums"] == 10
    assert r["lines"] == 64 and r["stripe_lf"] == 1302 and r["paint_gal"] == 5
    assert r["filler_lb"] == pytest.approx(47.92, abs=0.01)
    assert r["filler_boxes"] == 2 and r["ada_symbols"] == 3


def test_sealcoat_only():
    r = paving.parking_lot(5000, 1)
    assert r["seal_gal"] == 63 and r["stripe_lf"] == 0 and r["paint_gal"] == 0
    assert r["filler_lb"] == 0
    with pytest.raises(ValueError):
        paving.parking_lot(0)


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    names = w.open(units="imperial")["tabs"]
    st = w.tab(names.index("Pavers"))
    assert "1,418 pavers" in st["result"], st["result"]
    st = w.tab(names.index("Parking Lot"))
    assert "500 gal sealcoat, 5 gal paint" in st["result"], st["result"]
    print("ok")
''')


def test_forms_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True,
                       text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
