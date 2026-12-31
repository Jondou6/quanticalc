"""Concrete drawings (Dec 31): every shape drawn in plan, side or section,
and 3D, each with QuantiCalc's mark."""
import pytest

from quanticalc.engine import concrete_draw as cd

CASES = {"slab": dict(length=20, width=20, thick_in=4),
         "footing": dict(length=100, width_in=20, depth_in=10),
         "wall": dict(length=40, height=8, thick_in=8),
         "column": dict(dia_in=12, height=10),
         "pier": dict(side_in=16, height=4),
         "steps": dict(width=4, rise_in=7, run_in=11, count=3)}
VIEWS = {"slab": ("Plan", "Section", "3D"), "footing": ("Plan", "Section", "3D"),
         "wall": ("Side", "Section", "3D"), "column": ("Side", "Plan", "3D"),
         "pier": ("Side", "Plan", "3D"), "steps": ("Side", "Plan", "3D")}


@pytest.mark.parametrize("shape", CASES)
def test_each_shape_three_views(shape):
    svg = cd.diagram(shape, CASES[shape], 2, "order 5.25 CY")
    assert svg.count("<svg") == 3 and svg.count("</svg>") == 3
    for v in VIEWS[shape]:
        assert f'aria-label="{v} view"' in svg
    assert svg.count("Made with QuantiCalc") == 3
    assert "order 5.25 CY" in svg and "× 2" in svg


def test_sizes_are_labelled():
    slab = cd.diagram("slab", CASES["slab"])
    assert "20'" in slab and '4" thick' in slab
    f = cd.diagram("footing", CASES["footing"])
    assert "100'" in f and "shortened to fit" in f and '10" deep' in f
    assert "Ø 1'" in cd.diagram("column", CASES["column"])
    st = cd.diagram("steps", CASES["steps"])
    assert ">UP<" in st and '3 × 7" = 1\' 9"' in st


def test_nothing_to_draw():
    assert cd.diagram("slab", dict(length=0, width=20, thick_in=4)) == ""
