"""The Dec 20 review fixes: construction math and the web forms."""
import subprocess
import sys
import textwrap

import pytest

from quanticalc.engine import calcunits as cu
from quanticalc.engine import calculators as calc
from quanticalc.engine import mepcalc as mep
from quanticalc.engine import sitecalc as site
from quanticalc.engine import structcalc as sc
from quanticalc.engine import tradecalc as tc


def test_metric_moment_is_newton_metres_not_a_length():
    t = cu.metric_beside("Largest moment <b>12,000 ft-lb</b> at 6 ft")
    assert "ft-lb [16,270 N·m]" in t and "6 ft [1.83 m]" in t
    assert "[3,657.60 m]" not in t


def test_drywall_second_layer_has_no_tape_or_mud():
    one = site.drywall(wall_sf=1000, layers=1)
    two = site.drywall(wall_sf=1000, layers=2)
    assert two["tape_lf"] == one["tape_lf"] == 370
    assert two["compound_lb"] == one["compound_lb"] == 140
    assert two["boards"] > one["boards"] and two["screws"] == 2000


def test_built_up_post_takes_kf_across_the_plies():
    # a 3-ply 2x6 (4-1/2 x 5-1/2), 8 ft: buckles across the plies
    solid = sc.wood_column(8, 4.5, 5.5, 1000, 580000)
    nailed = sc.wood_column(8, 1.5, 5.5, 1000, 580000, plies=3)
    bolted = sc.wood_column(8, 1.5, 5.5, 1000, 580000, plies=3,
                            fastening="bolted")
    assert nailed["Kf"] == 0.6 and bolted["Kf"] == 0.75
    assert nailed["P_allow_lb"] == pytest.approx(solid["P_allow_lb"] * 0.6)
    assert nailed["P_allow_lb"] < bolted["P_allow_lb"] < solid["P_allow_lb"]
    with pytest.raises(ValueError):
        sc.wood_column(8, 1.5, 5.5, 1000, 580000, plies=2, fastening="glued")


def test_one_ply_post_is_unchanged():
    w = sc.wood_column(8, 3.5, 3.5, 1150, 580000)
    assert w["Kf"] == 1.0 and abs(w["P_allow_lb"] - 1150 * w["Cp"] * 12.25) < 1e-9


def test_steel_column_says_which_method():
    assert sc.steel_column(10, 5.26, 1.23)["method"] == "ASD"
    assert sc.steel_column(10, 5.26, 1.23, method="LRFD")["method"] == "LRFD"


def test_wire_for_load_uses_60c_up_to_100a():
    assert mep.wire_for_load(60, 10, 240)["size"] == "4"            # 60 C
    assert mep.wire_for_load(60, 10, 240, terminals="75")["size"] == "6"
    r = mep.wire_for_load(60, 10, 240, continuous=True)              # 75 A
    assert r["design_amps"] == 75 and r["size"] == "3"
    assert mep.wire_for_load(200, 10, 240)["size"] == "3/0"          # 75 C
    assert mep.temp_column("1/0", 150) == 75 and mep.temp_column("1", 150) == 60
    assert mep.ampacity("6", "copper", 60) == 55
    assert mep.ampacity("12", "copper", 60) == 20


def test_voltage_drop_reports_its_column():
    assert mep.voltage_drop("6", "cu", 60, 10, 240)["ok_ampacity"] is False
    assert mep.voltage_drop("6", "cu", 60, 10, 240, terminals="75")["ok_ampacity"]
    # a 200 A circuit in two sets of 4/0 Al: 75 C (the circuit is over 100 A)
    t = mep.voltage_drop("4/0", "aluminum", 200, 300, 480, 3, sets=2)
    assert t["temp_c"] == 75 and t["ampacity"] == 360


def test_mortar_sand_defaults():
    assert calc.SAND_TONS_PER_1000 == {"brick": 1.0, "cmu": 5.0}
    r = calc.masonry(10, 10, "Modular brick", waste_pct=0)
    assert r["sand_tons"] == pytest.approx(r["units_with_waste"] / 1000, abs=0.01)


def test_dressed_sizes_for_boards_and_timbers():
    assert sc.dressed(1) == 0.75 and sc.dressed(1.25) == 1.0
    assert sc.dressed_pair(8, 8) == (7.5, 7.5)
    assert sc.dressed_pair(6, 8) == (5.5, 7.5)
    assert sc.dressed_pair(2, 8) == (1.5, 7.25)
    assert sc.dressed_pair(4, 10) == (3.5, 9.25)


def test_haul_and_earthwork_share_a_truck():
    assert site.TRUCK_CY == 14.0


def test_rebar_area_lap_count_rounds_after_dividing():
    r = sc.rebar_area(1000, 12, 4)
    lap = sc.lap_in(4) / 12
    assert r["laps"] == round((r["lf"] - 2000) / lap)


def test_wood_wall_opening_extras_match_metal_studs():
    a = tc.wood_wall(20, 8, openings=0)["studs"]
    b = tc.wood_wall(20, 8, openings=1, waste_pct=0)["studs"]
    assert b - tc.wood_wall(20, 8, openings=0, waste_pct=0)["studs"] == 4
    assert a


def test_round_duct_is_lighter_gauge():
    assert mep.duct(20, 0, 10, shape="round")["gauge"] == 24
    assert mep.duct(20, 20, 10)["gauge"] == 24
    assert mep.duct(14, 0, 10, shape="round")["gauge"] == 26
    assert mep.duct(14, 14, 10)["gauge"] == 24


WEB = textwrap.dedent('''
    from quanticalc.ui import webqt
    webqt.install(force=True)
    from quanticalc.ui import webcalc as w
    st = w.open(); names = st["tabs"]
    def row(st, label):
        return next(r for r in st["rows"] if r.get("label", "").startswith(label))
    st = w.tab(names.index("Column / Post"))
    st = w.set(row(st, "Member")["id"], 1)
    st = w.set(row(st, "Method")["id"], 1)
    assert "Design strength" in st["result"], st["result"]
    st = w.set(row(st, "Member")["id"], 0)
    st = w.set(row(st, "Plies")["id"], 3)
    st = w.set(row(st, "Width")["id"], 2)
    st = w.set(row(st, "Depth")["id"], 6)
    assert "Kf 0.6" in st["result"], st["result"]
    st = w.tab(names.index("Electrical"))
    st = w.set(row(st, "Work out")["id"], 1)
    st = w.set(row(st, "Load")["id"], 60)
    st = w.set(row(st, "Run length")["id"], 10)
    st = w.set(row(st, "Voltage")["id"], 2)
    assert st["result"].startswith("<b>4 copper"), st["result"]
    st = w.set(row(st, "Terminations")["id"], 1)
    assert st["result"].startswith("<b>6 copper"), st["result"]
    st = w.tab(names.index("Beam / Header")); st = w.units("metric")
    assert "N·m" in st["result"], st["result"]
    print("ok")
''')


def test_web_forms_refresh_on_a_choice():
    r = subprocess.run([sys.executable, "-c", WEB], capture_output=True,
                       text=True)
    assert r.stdout.strip().endswith("ok"), r.stdout + r.stderr
