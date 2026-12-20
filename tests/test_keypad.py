"""The Calculator card: the regular and scientific calculator."""
import pytest

from quanticalc.engine.keypad import Keypad, evaluate


@pytest.mark.parametrize("expr,kw,want", [
    ("12 × (3 + 4)", {}, "84"), ("0.1+0.2", {}, "0.3"), ("7÷2", {}, "3.5"),
    ("2^10", {}, "1,024"), ("1/3", {}, "0.333333333333333"),
    ("sin(30)", {}, "0.5"), ("sin(30)", {"angle": "rad"}, "-0.988031624092862"),
    ("acos(0.5)", {}, "60"), ("log(1000)", {}, "3"), ("ln(e)", {}, "1"),
    ("√16", {}, "4"), ("5!", {}, "120"), ("2π", {}, "6.28318530717959"),
    ("3(4)", {}, "12"), ("2(3)(4)", {}, "24"), ("(-8)^(1/3)", {}, "-2"),
    ("50%", {}, "0.5"), ("200 + 10%", {}, "220"), ("200 − 10%", {}, "180"),
    ("200×10%", {}, "20"), ("ans×2", {"ans": 21}, "42"),
    ("1.5e-11", {}, "1.5e-11"), ("2e", {}, "5.43656365691809"),
    ("123456789012345678", {}, "1.23456789012346e17"), ("1,000 + 1", {}, "1,001"),
    ("sin(30", {}, "0.5"), ("", {}, "0"),
])
def test_evaluate(expr, kw, want):
    r = evaluate(expr, **kw)
    assert r["error"] is None and r["value"] == want


@pytest.mark.parametrize("expr", ["1/0", "tan(90)", "asin(2)", "9^9^9", "2+",
                                  "__import__('os')", "open('x')", "(lambda: 1)()",
                                  "sqrt(-1)", "fact(2.5)"])
def test_refuses(expr):
    r = evaluate(expr)
    assert r["error"] and r["value"] == ""


def press(keys, angle="deg"):
    k = Keypad(angle)
    st = None
    for x in keys:
        st = k.press(x)
    return st


@pytest.mark.parametrize("keys,want", [
    ("12×(3+4)=", "84"), ("2+3=×4=", "20"), ("5±=", "-5"), ("200+10%=", "220"),
    ("9=5", "5"), ("3+=", "3"), ("1..5=", "1.5"),
    (["sin", "3", "0", "="], "0.5"), (["2", "pi", "="], "6.28318530717959"),
    (["2", "pow", "1", "0", "="], "1,024"), (["4", "inv", "="], "0.25"),
    (["1", "+", "AC", "5", "="], "5"), (["1", "2", "⌫", "="], "1"),
    (["sin", "⌫", "5", "="], "5"), (["5", "fact", "="], "120"),
])
def test_keys(keys, want):
    st = press(list(keys))
    assert st["error"] is None and st["value"] == want


def test_history_and_ans():
    k = Keypad()
    for x in "6×7=":
        k.press(x)
    st = k.press("ans")
    assert st["expr"] == "Ans"
    st = k.press("=")
    assert st["value"] == "42" and st["history"][0] == ("Ans", "42")
    assert st["history"][1] == ("6×7", "42")


# Dec 20 review fixes
@pytest.mark.parametrize("expr,want", [
    ("(2+3)!", "120"), ("(3)!", "6"), ("(1+2)%", "0.03"), ("200+(10)%", "220"),
    ("05", "5"), ("1+07", "8"), ("0.05+1", "1.05"), ("100", "100"),
    ("sqrt(4)!", "2"), ("1.05E2", "105"),
])
def test_review_expressions(expr, want):
    r = evaluate(expr)
    assert r["error"] is None and r["value"] == want


@pytest.mark.parametrize("keys,want", [
    (["1", "÷", "3", "=", "×", "3", "="], "1"),
    (["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "1", "2", "3", "4", "=",
      "+", "1", "="], "12,345,678,901,235"),
    (["2", "÷", "3", "=", "−", "2", "÷", "3", "="], "0"),
    (["0", "5", "="], "5"), (["1", "+", "0", "7", "="], "8"),
    (["(", "2", "+", "3", ")", "fact", "="], "120"),
    (["(", "2", "+", "3", ")", "%", "="], "0.05"),
    (["9", "sqrt", "="], "3"), (["2", "7", "cbrt", "="], "3"),
    (["(", "4", "+", "5", ")", "sqrt", "="], "3"),
    (["2", "pow", "pow", "3", "="], "8"), (["2", "+", "pow", "3", "="], "8"),
])
def test_review_keys(keys, want):
    st = press(list(keys))
    assert st["error"] is None and st["value"] == want


def test_answer_stays_put_after_equals():
    kp = Keypad()
    for k in ["1", "÷", "3", "=", "×", "3"]:
        kp.press(k)
    st = kp.press("=")
    assert st["value"] == "1" and kp.state()["value"] == "1"
