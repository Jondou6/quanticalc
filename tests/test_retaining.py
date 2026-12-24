"""Retaining walls (Dec 24)."""
import pytest

from quanticalc.engine import retaining as rw


def refs(r):
    return {c[2] for c in r["checks"]}


def test_segmental_block_wall():
    r = rw.srw(50, 24, "standard")
    # 24" exposed + 8" buried (24/12 + 6 = 8 > one 6" course) = 32" = 6 courses
    assert r["buried"] == 8 and r["courses"] == 6 and r["per_course"] == 38
    assert r["blocks"] == 228 and r["blocks_with_waste"] == 240
    assert r["caps"] == 50 and r["grid_layers"] == 0
    assert r["base_width"] == 24 and r["pipe_lf"] == 50
    assert r["base"]["cf"] == pytest.approx(600 * 24 * 6 / 1728)
    assert "IBC 105.2 / IRC R105.2" in refs(r)
    assert next(c for c in r["checks"] if c[2] == "IBC 105.2 / IRC R105.2")[0]


def test_tall_block_wall_needs_geogrid_and_engineer():
    r = rw.srw(50, 48, "standard")
    assert r["grid_layers"] >= 2 and r["grid_len"] >= 48
    assert "Maker" in refs(r) and "IRC R312.1 / IBC 1015.2" in refs(r)
    assert next(c for c in r["checks"] if c[2] == "IBC 105.2 / IRC R105.2")[0] is None
    big = rw.srw(50, 60, "standard")
    assert "IRC R404.4 / IBC 1807.2.3" in refs(big)


def test_surcharge_lines():
    low = rw.srw(20, 20, "large", surcharge=True)
    assert next(c for c in low["checks"] if c[2] == "IBC 105.2 / IRC R105.2")[0] is None
    assert "IRC R404.4 / IBC 1807.2.3" not in refs(low)       # 20" is not over 24"
    assert "IRC R404.4 / IBC 1807.2.3" in refs(rw.srw(20, 30, "large", surcharge=True))


def test_cmu_wall():
    r = rw.cmu(40, 36, below_in=12, footing_w=36, footing_t=12)
    assert r["stem"] == 48 and r["total"] == 60 and not r["proportions"]
    assert r["masonry"]["net_sf"] == pytest.approx(160)
    assert r["masonry"]["grout"]["cf"] == pytest.approx(160 * 0.30)
    assert r["footing"]["cf"] == pytest.approx(480 * 36 * 12 / 1728)
    n, _l, bar, sp = r["steel"]["vert"]
    assert (n, bar, sp) == (31, 5, 16.0)


def test_concrete_wall_and_rule_of_thumb():
    r = rw.concrete(40, 48, stem_t=8, below_in=12, key=True)
    assert r["proportions"] and r["footing_w"] >= 0.6 * r["stem"]
    assert r["footing_t"] >= 10
    stem = 480 * 8 * 60 / 1728
    assert r["stem_concrete"]["cf"] == pytest.approx(stem)
    assert r["concrete"]["cf"] == pytest.approx(
        stem + 480 * r["footing_w"] * r["footing_t"] / 1728 + 480 * 64 / 1728)
    assert r["steel"]["lb"] > 0
    thick = rw.concrete(40, 48, stem_t=12)
    assert thick["steel"]["vert"][0] == 2 * r["steel"]["vert"][0]   # two faces


def test_section_drawings():
    for r in (rw.srw(30, 48), rw.cmu(30, 36), rw.concrete(30, 36)):
        svg = rw.section(r, lambda v: f"{v:g}")
        assert svg.startswith("<svg") and "drain stone" in svg


def test_bad_input():
    with pytest.raises(rw.RetainingError):
        rw.srw(0, 24)
