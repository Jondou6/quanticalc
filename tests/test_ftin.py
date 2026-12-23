"""The Feet-Inch keypad (quanticalc/engine/ftin.py)."""
import pytest

from quanticalc.engine.ftin import FtInPad, Q, evaluate, feet_inches


def val(expr, **kw):
    r = evaluate(expr, **kw)
    assert r["error"] is None, r["error"]
    return r["value"]


@pytest.mark.parametrize("expr,want", [
    ("12' 6-3/8\" + 4' 9-1/2\"", "17' 3-7/8\""),
    ("12'6\"", "12' 6\""),
    ("12' 6\"", "12' 6\""),
    ("10'-6\"", "10' 6\""),          # the dash joins feet and inches
    ("10' - 6\"", "9' 6\""),         # a spaced dash subtracts
    ("6-3/8\"", "6-3/8\""),
    ("6 3/8\"", "6-3/8\""),
    ("6\" 3/8", "6-3/8\""),          # a fraction after inches is inches
    ("12' 3/4", "12' 3/4\""),
    ("3/8\"", "3/8\""),
    ("5 1/2'", "5' 6\""),
    ("2 × 12' 6\"", "25'"),
    ("(12' + 6\") × 2", "25'"),
    ("100' ÷ 3", "33' 4\""),
    ("1.5yd", "4' 6\""),
    ("250mm", "9-13/16\""),
    ("−2' 3\"", "−2' 3\""),
    ("11-15/16\" + 1/16\"", "1'"),   # carries into feet
    ("12' × 10'", "120 sq ft"),
    ("12' × 10' × 4\"", "40 cu ft"),
    ("20' ÷ 16\"", "15"),            # a length over a length is a count
    ("3/4", "0.75"),
    ("6 - 3/8", "5.625"),
])
def test_values(expr, want):
    assert val(expr) == want


def test_conversions():
    r = evaluate("12' × 10' × 4\"")
    assert "1.48 cu yd" in r["lines"]
    r = evaluate("12' 6\"")
    assert r["lines"][:2] == ["12.5 ft", "150 in"]
    assert "1.2 squares (roofing)" in evaluate("12' × 10'")["lines"]


def test_precision():
    assert feet_inches(150.375, 16) == "12' 6-3/8\""
    assert feet_inches(150.375, 4) == "12' 6-1/2\""      # nearest 1/4
    assert feet_inches(150.39, 64) == "12' 6-25/64\""
    assert val("1/3\"", denom=32) == "11/32\""


@pytest.mark.parametrize("expr,msg", [
    ("12' + 4", "Add a unit"),
    ("12' × 10' × 4' × 2'", "more than a volume"),
    ("12' ÷ 0", "zero"),
    ("(12'", "bracket"),
    ("12' 6 7", "operator"),
    ("12' ×", "ends too soon"),
    ("12' # 3", "doesn't know"),
    ("6 ÷ 2'", "no useful unit"),
])
def test_errors(expr, msg):
    r = evaluate(expr)
    assert r["error"] and msg in r["error"]


def press(pad, keys):
    st = None
    for k in keys:
        st = pad.press(k)
    return st


def test_keypad_tape_measure_entry():
    p = FtInPad()
    st = press(p, ["1", "2", "ft", "6", "in", "3", "/", "8", "+",
                   "4", "ft", "9", "in", "1", "/", "2", "="])
    assert st["expr"] == "12' 6-3/8\" + 4' 9-1/2\""
    assert st["value"] == "17' 3-7/8\"" and st["done"]


def test_keypad_carries_on_from_the_answer():
    p = FtInPad()
    press(p, ["1", "2", "ft", "="])
    st = press(p, ["×", "1", "0", "ft", "="])
    assert st["expr"] == "Ans × 10'" and st["value"] == "120 sq ft"
    st = press(p, ["÷", "2", "="])
    assert st["value"] == "60 sq ft"
    st = press(p, ["5", "in"])                 # a digit starts afresh
    assert st["expr"] == "5\"" and not st["done"]


def test_keypad_fraction_closes_inches_on_equals_and_ops():
    p = FtInPad()
    st = press(p, ["6", "in", "3", "/", "8", "−", "1", "in", "="])
    assert st["expr"] == "6-3/8\" − 1\"" and st["value"] == "5-3/8\""
    p.press("AC")
    st = press(p, ["6", "in", "3", "/", "8", "="])
    assert st["value"] == "6-3/8\""


def test_keypad_guards_and_precision():
    p = FtInPad()
    assert p.press("ft")["expr"] == "0"         # a unit needs a number
    assert p.press("+")["expr"] == "0"
    st = press(p, ["1", "/", "3", "in"])
    assert st["value"] == "5/16\""
    assert p.press("1/32")["value"] == "11/32\""
    assert p.press("⌫")["expr"] == "1/3"
    p.press("AC")
    st = press(p, ["1", "ft", "⌫"])
    assert st["expr"] == "1"


def test_history_keeps_the_answers():
    p = FtInPad()
    press(p, ["1", "ft", "+", "6", "in", "="])
    assert p.state()["history"][0] == ("1' + 6\"", "1' 6\"")
    assert p.state()["text"] == "1' + 6\" = 1' 6\" (1.5 ft, 18 in)"
    p.press("AC")
    assert press(p, ["3", "ft", "×", "4", "="])["text"] == "3' × 4 = 12'" \
        " (12 ft, 144 in)"


def test_quantity_guards():
    with pytest.raises(ValueError):
        Q(float("nan"), 1)


def test_web_calls():
    from quanticalc.ui import webcalc
    st = webcalc.ftin_open()
    assert st["ftin"][1][3] == "ft" and 16 in st["denoms"]
    for k in ["1", "2", "ft", "+", "6", "in", "="]:
        st = webcalc.ftin_press(k)
    assert st["value"] == "12' 6\"" and st["pressed"] == "="
    assert st["lines"][0] == "12.5 ft"
    st = webcalc.ftin_set("3' × 3'")
    assert st["value"] == "9 sq ft" and not st["done"]
    assert webcalc.ftin_press("nonsense")["error"] is None   # ignored


def test_desktop_tab(qapp):
    from quanticalc.ui.keypad_ui import KeypadTab
    t = KeypadTab()
    t.set_mode("ftin")
    assert t.ftgrid.isVisibleTo(t) and not t.basic.isVisibleTo(t)
    for k in ["1", "2", "ft", "6", "in", "3", "/", "8", "="]:
        t.key(k)
    assert t.display.text() == "12' 6-3/8\""
    assert "12' 6-3/8\"" in t.out.text() and "12.5313 ft" in t.out.text()
    assert t.text() == "12' 6-3/8\" = 12' 6-3/8\" (12.5313 ft, 150.375 in)"
    t.denom.setCurrentIndex(1)                 # 1/4
    assert "12' 6-1/2\"" in t.out.text()
    t.set_mode("basic")
    assert t.basic.isVisibleTo(t) and not t.ftgrid.isVisibleTo(t)
    t.key("2"); t.key("+"); t.key("2"); t.key("=")
    assert "<b>4</b>" in t.out.text()


def test_inch_mark_kept_when_the_next_key_is_refused():
    p = FtInPad()
    st = press(p, ["6", "in", "3", "/", "8", "ft"])     # ft after inches: refused
    assert st["expr"] == "6-3/8\"" and st["value"] == "6-3/8\""


def test_rounds_half_up():
    assert val("12' 6\" × 10' 3\"") == "128.13 sq ft"
    assert evaluate("1.5\"")["lines"][0] == "0.125 ft"
