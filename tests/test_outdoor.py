"""Fence & Deck (Dec 23)."""
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import outdoor


def test_fence_with_a_gate():
    r = outdoor.fence(150, 6, 8, gates=1, gate_width=4, board_in=5.5)
    assert r["run"] == 146 and r["sections"] == 19 and r["posts"] == 21
    assert r["rails_per_section"] == 3 and r["rails"] == 57
    assert r["boards"] == 335                    # 146' / 5.5" + 5%
    assert r["hole_depth_in"] == 30 and r["post_length"] == 10
    assert r["bags"] == 41


def test_short_fence_two_rails_and_gaps():
    r = outdoor.fence(40, 4, 8, gates=0, board_in=3.5, gap_in=2.5)
    assert r["posts"] == 6 and r["rails"] == 10
    assert r["boards"] == 84                     # 40' / 6" + 5%
    assert r["post_length"] == 8


def test_fence_refuses():
    with pytest.raises(ValueError):
        outdoor.fence(0)
    with pytest.raises(ValueError):
        outdoor.fence(8, gates=2, gate_width=4)


def test_attached_deck():
    r = outdoor.deck(16, 12)
    assert r["joists"] == 13 and r["rows"] == 26 and r["boards"] == 29
    assert r["screws"] == 676 and r["hangers"] == 13
    assert r["beams"] == 1 and r["posts"] == 3 and r["rim_lf"] == 40
    assert r["ledger_lf"] == 16 and r["area_sf"] == 192


def test_freestanding_diagonal_deck():
    r = outdoor.deck(20, 10, joist_spacing=12, board_length=12,
                     attached=False, diagonal=True)
    assert r["joists"] == 21 and r["beams"] == 2 and r["posts"] == 8
    assert r["hangers"] == 42 and r["ledger_lf"] == 0 and r["waste_pct"] == 15
    assert r["boards"] == 51                     # 22 rows x 2 boards + 15%


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    names = w.open(units="imperial")["tabs"]
    st = w.tab(names.index("Fence"))
    assert "21 posts, 335 boards" in st["result"], st["result"]
    st = w.tab(names.index("Deck"))
    assert "29 deck boards, 13 joists" in st["result"], st["result"]
    assert "ledger" in st["result"]
    st = w.units("metric")
    assert "m²" in st["result"], st["result"]
    print("ok")
''')


def test_forms_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True,
                       text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
