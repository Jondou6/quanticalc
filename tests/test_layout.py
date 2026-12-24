"""Spacing & Balusters, and Lumber & Cut List (Dec 24)."""
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import layout as lay


def test_balusters_under_the_sphere():
    r = lay.spacing(72, 1.5)                    # 6' between posts, 2x2s
    assert r["count"] == 13 and r["gap"] == pytest.approx(3.75) and r["ok"]
    assert r["near"][:3] == pytest.approx([3.75, 9.0, 14.25])
    assert r["centers"][0] == pytest.approx(4.5)
    assert r["near"][-1] + 1.5 + r["gap"] == pytest.approx(72)


def test_set_count_and_boards_at_the_ends():
    assert lay.spacing(72, 1.5, count=10)["gap"] == pytest.approx(5.1818, abs=1e-4)
    assert not lay.spacing(72, 1.5, count=10)["ok"]
    deck = lay.spacing(120, 5.5, ends="boards", max_gap=0.25)
    assert deck["count"] == 21 and deck["gaps"] == 20
    assert deck["near"][0] == 0 and deck["near"][-1] + 5.5 == pytest.approx(120)


def test_stair_rail_marks_along_the_slope():
    r = lay.spacing(120, 1.5, angle=35)
    assert r["along"] == pytest.approx(1 / 0.819152, abs=1e-5)
    assert r["rail_gap"] == pytest.approx(r["gap"] * r["along"])


def test_spacing_refuses():
    with pytest.raises(lay.LayoutError):
        lay.spacing(10, 12)
    with pytest.raises(lay.LayoutError):
        lay.spacing(10, 1, count=20)


def test_board_feet():
    assert lay.board_feet(2, 4, 8) == pytest.approx(5.3333, abs=1e-4)
    assert lay.board_feet(2, 12, 16, qty=3) == 96


def test_parse_cuts():
    cuts = lay.parse_cuts("6 x 102, 4@32 ; 50", float)
    assert cuts == [(102.0, 6), (32.0, 4), (50.0, 1)]
    with pytest.raises(lay.LayoutError):
        lay.parse_cuts("  ", float)


def test_cut_list_packs_and_shrinks_boards():
    r = lay.cut_list([(102, 6), (32, 4), (122, 2)], (8, 10, 12, 16))
    assert r["pieces"] == 12
    # every cut placed once, nothing over its board, one kerf between cuts
    placed = sorted(c for b in r["boards"] for c in b["cuts"])
    assert placed == sorted([102] * 6 + [32] * 4 + [122] * 2)
    for b in r["boards"]:
        assert sum(b["cuts"]) + 0.125 * (len(b["cuts"]) - 1) <= b["stock_in"]
        assert b["offcut"] >= 0
    assert dict(r["shopping"]) == {120.0: 6, 192.0: 2}       # 102s alone; 32s ride with 122s
    with pytest.raises(lay.LayoutError):
        lay.cut_list([(300, 1)], (8, 16))


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    names = w.open(units="imperial")["tabs"]
    st = w.tab(names.index("Spacing"))
    assert "13 members, gaps of 3-3/4" in st["result"], st["result"]
    st = w.tab(names.index("Lumber & Cut List"))
    assert "8 boards" in st["result"] and "Cutting plan" in st["result"], st["result"]
    labels = [r.get("label", "") for r in st["rows"]]
    assert any(l.startswith("Cuts") for l in labels), labels
    st = w.tab(names.index("Stairs"))
    assert st["svg"].startswith("<svg") and "Code check" in st["result"]
    print("ok")
''')


def test_forms_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True,
                       text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
