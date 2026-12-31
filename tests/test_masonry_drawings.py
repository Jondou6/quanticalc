"""Brick & CMU drawings (Dec 31): elevation with the bond, section, a plan
of one course (CMU cells, grouted ones filled) and 3D."""
from quanticalc.engine import calculators as calc
from quanticalc.engine import masonry_draw as md


def draw(unit, L=40, H=8, wythes=1, grout="none"):
    return md.diagram(unit, calc.UNITS[unit], L, H, wythes, 0.375, grout, 0,
                      "100 units")


def test_four_views_marked():
    for unit in ("Modular brick", "8x8x16 CMU"):
        svg = draw(unit)
        assert svg.count("<svg") == 4
        for v in ("Elevation", "Section", "Plan", "3D"):
            assert f'aria-label="{v} view"' in svg
        assert svg.count("Made with QuantiCalc") == 4 and "100 units" in svg


def test_courses_and_grout():
    assert '36 courses at 2-5/8"' in draw("Modular brick")
    assert '12 courses at 8"' in draw("8x8x16 CMU")
    # grout at 16" o.c.: every other 8" cell is filled in the plan's 3 blocks
    plan = [p for p in draw("8x8x16 CMU", grout=16).split("</svg>") if "Plan view" in p][0]
    assert plan.count(f'fill="{md.GROUT}"') == 3
    solid = [p for p in draw("8x8x16 CMU", grout="solid").split("</svg>") if "Plan view" in p][0]
    assert solid.count(f'fill="{md.GROUT}"') == 6


def test_big_wall_skips_the_joints():
    svg = draw("Modular brick", L=400, H=30)
    assert "bond not drawn" in svg and len(svg) < 400_000


def test_nothing_to_draw():
    assert draw("Modular brick", L=0) == ""
