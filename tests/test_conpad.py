"""The Calculator card's Construction keypad (Dec 29)."""
import math
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine.conpad import ConPad


def keys(p, *ks):
    st = None
    for k in ks:
        st = p.press(k)
    return st


def test_store_then_solve_the_right_triangle():
    p = ConPad()
    assert keys(p, "1", "2", "ft", "run")["stored"] == [["Run", "12'"]]
    keys(p, "6", "pitch")
    st = keys(p, "diag")
    assert st["value"] == "13' 5\"" and st["done"]
    rows = dict(st["solved"]["rows"])
    assert rows["Rise"] == "6'" and rows["Pitch"].startswith("6/12 (26.57°")
    assert rows["Plumb cut"] == "26.57°" and rows["Level (seat) cut"] == "63.43°"
    assert st["solved"]["steps"][0].startswith("Rise = run × pitch ÷ 12")
    assert keys(p, "rise")["value"] == "6'"
    assert keys(p, "×", "2", "=")["value"] == "12'"        # math goes on from it


def test_any_two_set_the_triangle():
    p = ConPad()
    keys(p, "3", "ft", "rise", "4", "ft", "run")
    assert keys(p, "diag")["value"] == "5'"
    p = ConPad()
    keys(p, "5", "ft", "diag", "3", "ft", "rise")
    assert keys(p, "run")["value"] == "4'"
    p = ConPad()
    keys(p, "1", "0", "ft", "diag", "1", "2", "pitch")     # 45°
    assert keys(p, "run")["value"] == "7' 7/8\""
    # a third value pushes out the oldest
    keys(p, "8", "ft", "rise")
    assert [k for k, _ in p.state()["stored"]] == ["Rise", "Pitch"]


def test_needs_two_values():
    p = ConPad()
    st = keys(p, "diag")
    assert "Store two" in st["error"]


def test_hip_and_jacks():
    p = ConPad()
    keys(p, "1", "2", "ft", "run", "6", "pitch")
    st = keys(p, "hip")
    rows = dict(st["solved"]["rows"])
    assert st["value"] == "18'"                             # √(2×12² + 6²) ft
    assert rows["Hip run"] == "16' 11-5/8\"" and rows["Cheek cut"].startswith("45°")
    st = keys(p, "jack")
    rows = dict(st["solved"]["rows"])
    assert rows["Jacks"].startswith("8 on each side") and rows["Each shorter by"] == "1' 5-7/8\""
    assert rows["Jack 1"] == "11' 11-1/8\""                 # (144 − 16) × √1.25
    keys(p, "2", "4", "in", "oc")                           # 24" on center
    assert dict(keys(p, "jack")["solved"]["rows"])["Jacks"].startswith("5 on each side")


def test_stair_from_the_stored_rise():
    p = ConPad()
    keys(p, "8", "ft", "1", "0", "in", "1", "/", "2", "rise")
    assert p.stored["rise"] == pytest.approx(106.5)
    st = keys(p, "stair")
    rows = dict(st["solved"]["rows"])
    assert rows["Risers"] == "14 at 7-5/8\" (7.607\")" and rows["Treads"] == "13 at 10\""
    assert rows["Total run"] == "10' 10\"" and "IRC" in st["solved"]["title"]
    keys(p, "1", "0", "ft", "run")
    assert dict(keys(p, "stair")["solved"]["rows"])["Fits the run"].startswith("No")


def test_circle_arc_bdft_weight_studs():
    p = ConPad()
    st = keys(p, "3", "ft", "circle")
    assert st["value"] == "7.07 sq ft" and dict(st["solved"]["rows"])["Circumference"] == "9' 5-1/8\""
    keys(p, "AC", "AC", "8", "ft", "run", "1", "ft", "rise")
    st = keys(p, "arc")
    assert dict(st["solved"]["rows"])["Radius"] == "8' 6\""
    st = keys(p, "AC", "2", "in", "×", "6", "in", "×", "1", "2", "ft", "bdft")
    assert st["value"] == "12"
    st = keys(p, "AC", "1", "0", "ft", "×", "1", "0", "ft", "×", "4", "in", "weight")
    assert st["value"] == "5,000" and dict(st["solved"]["rows"])["Concrete"].startswith("5,000 lb (2.5 tons)")
    st = keys(p, "AC", "2", "4", "ft", "studs")
    assert st["value"] == "19"
    assert "volume" in keys(p, "AC", "3", "ft", "bdft")["error"]


def test_square_root_memory_metric_and_clear():
    p = ConPad()
    assert keys(p, "1", "2", "ft", "sq")["value"] == "144 sq ft"
    assert keys(p, "sqrt")["value"] == "12'"
    keys(p, "AC", "5", "ft", "M+")
    assert keys(p, "AC", "3", "ft", "+", "MR", "=")["value"] == "8'"
    assert keys(p, "AC", "2", "5", "0", "mm", "=")["value"] == "9-13/16\""
    keys(p, "AC", "1", "ft", "run")
    assert keys(p, "AC", "AC")["stored"] == []              # AC, AC clears stored
    assert p.state()["memory"] == "5'"                       # memory stays
    assert keys(p, "MC")["memory"] is None


def test_an_answer_can_be_stored():
    p = ConPad()
    st = keys(p, "1", "2", "ft", "+", "3", "ft", "=", "run")
    assert st["stored"] == [["Run", "15'"]]


def test_copy_text():
    p = ConPad()
    keys(p, "1", "2", "ft", "run", "6", "pitch", "diag")
    t = p.state()["text"]
    assert t.startswith("Right triangle\nRise: 6'") and "Diag: 13' 5\"" in t


WEB = textwrap.dedent("""
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    st = w.conpad_open()
    assert st["con"][0][:4] == ["rise", "run", "diag", "pitch"], st["con"]
    for k in ["1", "2", "ft", "run", "6", "pitch", "diag"]:
        st = w.conpad_press(k)
    assert st["value"] == "13' 5\\"" and st["solved"]["title"] == "Right triangle", st
    st = w.conpad_set("10' + 2'")
    assert st["value"] == "12'", st
    print("ok")
""")


def test_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True, text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr


def test_on_the_desktop(qapp):
    from quanticalc.ui.keypad_ui import KeypadTab
    t = KeypadTab()
    t.set_mode("con")
    for k in ["1", "2", "ft", "run", "6", "pitch", "hip"]:
        st = t.key(k)
    assert st["value"] == "18'" and "Hip or valley rafter" in t.out.text()
    assert "How it's worked out" in t.out.text()
    assert t.text().startswith("Hip or valley rafter")


def test_the_page_has_the_mode():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    page = (root / "apps" / "web" / "index.html").read_text(encoding="utf-8")
    js = (root / "apps" / "web" / "app.js").read_text(encoding="utf-8")
    assert page.index('data-mode="basic"') < page.index('data-mode="con"') < page.index('data-mode="sci"')
    assert 'id="kcon"' in page and 'id="ksolved"' in page and "conpad_" in js
