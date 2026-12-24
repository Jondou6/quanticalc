"""Ramps (ADA) and Egress (Dec 24)."""
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import access as ac


def fails(r):
    return [c for c in r["checks"] if c[0] is False]


def test_one_run_ramp():
    r = ac.ramp(24)
    assert r["runs"] == 1 and r["run_len"] == 288 and r["mid_landings"] == 0
    assert r["total_len"] == 288 + 120 and r["handrails"] and r["ok"]
    assert r["percent"] == pytest.approx(8.333, abs=1e-3)


def test_landing_every_30_inches_of_rise():
    r = ac.ramp(48)
    assert r["runs"] == 2 and r["run_rise"] == 24 and r["mid_landings"] == 1
    assert r["length"] == 2 * 288 + 60
    u = ac.ramp(48, layout="U")
    assert u["depth"] == 72 and u["length"] == 288 + 60
    big = ac.ramp(75)
    assert big["runs"] == 3 and big["run_rise"] == 25


def test_steeper_slopes_only_for_small_rises():
    assert ac.ramp(5, "1:10")["ok"] and not ac.ramp(5, "1:10")["handrails"]
    bad = ac.ramp(8, "1:10")
    assert not bad["ok"] and fails(bad)[0][2] == "ADA 405.2"
    assert not ac.ramp(4, "1:8")["ok"]


def test_ramp_width_landing_and_space():
    r = ac.ramp(24, width=32, landing=48, space=250)
    refs = {c[2] for c in fails(r)}
    assert refs == {"ADA 405.5 / IBC 1012.5.1", "ADA 405.7 / IBC 1012.6", "Space"}


def test_ramp_drawing():
    svg = ac.ramp_diagram(ac.ramp(48), lambda v: f"{v:g}")
    assert svg.startswith("<svg") and "per run" in svg


def test_egress_office_with_a_restaurant():
    e = ac.egress([("business", 12000), ("assembly_tables", 1500)],
                  sprinklered=True, length_ft=150, width_ft=80)
    assert [s["load"] for s in e["spaces"]] == [80, 100] and e["load"] == 180
    assert e["stair_width"] == pytest.approx(54) and e["other_width"] == pytest.approx(36)
    assert e["exits"] == 2 and e["corridor_need"] == 44
    assert e["separation"] == pytest.approx(170 / 3) and e["travel"] == 250


def test_egress_counts_and_factors():
    assert [ac.exits_needed(n) for n in (10, 500, 501, 1000, 1001)] == [2, 2, 3, 3, 4]
    e = ac.egress([("assembly_standing", 5000)], sprinklered=True, voice_alarm=True)
    assert e["load"] == 1000 and e["stair_factor"] == 0.2 and e["exits"] == 3
    small = ac.egress([("business", 3000)])
    assert small["load"] == 20 and small["single_exit_maybe"]
    assert small["min_stair"] == 36 and small["travel"] == 200
    with pytest.raises(ac.AccessError):
        ac.egress([("business", 0)])


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    names = w.open(units="imperial")["tabs"]
    st = w.tab(names.index("Ramp (ADA)"))
    assert "1 run of 30'" in st["result"] and st["svg"].startswith("<svg"), st["result"]
    st = w.tab(names.index("Egress"))
    assert "180 occupants, 2 exits" in st["result"], st["result"]
    print("ok")
''')


def test_forms_on_the_web():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True, text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
