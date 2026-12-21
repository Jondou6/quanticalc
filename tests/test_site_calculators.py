"""The free calculator pages on quantisheet.com/tools/ run calc.js, a
JavaScript port of the engine. Build it and check it gives the engine's
answers (needs Node; skipped without it)."""
import json
import math
import os
import random
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "site_calculators"))

import build  # noqa: E402
from quanticalc.engine import calculators as calc  # noqa: E402
from quanticalc.engine import mepcalc, sitecalc, tradecalc  # noqa: E402

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(not NODE, reason="needs Node")


def run_js(tmp_path, cases):
    js = tmp_path / "calc.js"
    js.write_text(build.calc_js(), encoding="utf-8")
    runner = tmp_path / "run.js"
    runner.write_text(
        "const QC = require(process.argv[2]);\n"
        "const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
        "console.log(JSON.stringify(cases.map(([fn, args]) => {\n"
        "  try { return QC[fn](...args); } catch (e) { return {error: e.message}; }\n"
        "})));\n", encoding="utf-8")
    p = subprocess.run([NODE, str(runner), str(js)], input=json.dumps(cases),
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def same(js, py):
    for k, v in py.items():
        if isinstance(v, bool) or isinstance(v, str):
            assert js[k] == v, k
        elif isinstance(v, (int, float)):
            assert math.isclose(js[k], v, rel_tol=1e-9, abs_tol=1e-9), (k, js[k], v)


SHAPE_ARGS = {"slab": ("length", "width", "thick_in"), "footing": ("length", "width_in", "depth_in"),
              "wall": ("length", "height", "thick_in"), "column": ("dia_in", "height"),
              "pier": ("side_in", "height"), "steps": ("width", "rise_in", "run_in", "count")}


def test_concrete_and_bags_match_engine(tmp_path):
    rnd = random.Random(1)
    cases, want = [], []
    for _ in range(300):
        shape = rnd.choice(list(SHAPE_ARGS))
        d = {k: (rnd.randint(1, 8) if k == "count" else round(rnd.uniform(0.5, 60), 2))
             for k in SHAPE_ARGS[shape]}
        qty, waste = rnd.randint(1, 5), rnd.choice([0, 5, 7.5, 10])
        py = calc.concrete(shape, qty=qty, waste_pct=waste, **d)
        cases.append(["concrete", [shape, d, qty, waste]])
        want.append(py)
        bag = rnd.choice([80, 60, 40])
        cfw = py["cf"] * (1 + waste / 100)
        cases.append(["concreteBags", [cfw, bag]])
        want.append(tradecalc.concrete_bags(cfw, bag))
    # the quarter-yard edge: exactly 5.25 must not become 5.5
    cases.append(["concrete", ["slab", {"length": 27 * 5.25, "width": 1, "thick_in": 12}, 1, 0]])
    want.append(calc.concrete("slab", length=27 * 5.25, width=1, thick_in=12, waste_pct=0))
    for js, py in zip(run_js(tmp_path, cases), want):
        same(js, {k: v for k, v in py.items() if k != "bag"})


def test_drywall_matches_engine(tmp_path):
    rnd = random.Random(2)
    cases, want = [], []
    for _ in range(300):
        o = {"wall_sf": round(rnd.uniform(0, 5000), 1), "ceiling_sf": round(rnd.uniform(0, 2000), 1),
             "openings_sf": round(rnd.uniform(0, 400), 1), "board": rnd.choice(list(sitecalc.BOARD_SF)),
             "layers": rnd.choice([1, 2]), "waste_pct": rnd.choice([0, 10, 15])}
        cases.append(["drywall", [o]])
        want.append(sitecalc.drywall(**o))
    for js, py in zip(run_js(tmp_path, cases), want):
        same(js, py)


def test_conduit_fill_matches_engine(tmp_path):
    rnd = random.Random(3)
    cases, want = [], []
    for _ in range(300):
        kind = rnd.choice(list(mepcalc.CONDUIT_AREA))
        wires = [[rnd.choice(mepcalc.SIZES[:12]), rnd.randint(1, 9)] for _ in range(rnd.randint(1, 3))]
        trade = rnd.choice([None, None] + list(mepcalc.TRADE_SIZES))
        try:
            py = mepcalc.conduit_fill(kind, [tuple(w) for w in wires], trade)
        except ValueError as e:
            py = {"error": str(e)}
        cases.append(["conduitFill", [kind, wires, trade]])
        want.append(py)
    out = run_js(tmp_path, cases)
    for js, py in zip(out, want):
        assert ("error" in js) == ("error" in py), (js, py)
        if "error" not in py:
            same(js, py)
    assert sum("error" in p for p in want) < len(want) / 2


def test_markup_margin_and_scale(tmp_path):
    out = run_js(tmp_path, [
        ["markupMargin", [10000, "markup", 25]],
        ["markupMargin", [10000, "margin", 25]],
        ["markupMargin", [10000, "price", 12500]],
        ["markupMargin", [10000, "margin", 100]],
        ["marginToMarkup", [20]], ["markupToMargin", [20]],
        ["scaleCheck", [0.25, 10, 1.25]],
        ["scaleCheck", [0.25, 10, 2.5]],
        ["sheetFit", [24, 36, 11, 17]],
        ["sheetFit", [36, 24, 24, 36]],
        ["nearestScale", [0.125]], ["nearestScale", [0.107]],
        ["parseLength", ["1-1/4"]], ["parseLength", ["2 1/2\""]], ["parseLength", ["5/8"]],
        ["parseLength", ["3.75"]], ["parseLength", ["abc"]],
    ])
    mk, mg, pr, bad, m2k, k2m, half, full, fit, same_size, near, none, *lens = out
    assert math.isclose(mk["price"], 12500) and math.isclose(mk["margin_pct"], 20)
    assert math.isclose(mg["price"], 13333.333333333334) and math.isclose(mg["markup_pct"], 100 / 3)
    assert math.isclose(pr["markup_pct"], 25)
    assert "error" in bad
    assert math.isclose(m2k, 25) and math.isclose(k2m, 100 / 6)
    assert half["half_size"] and not half["at_scale"] and math.isclose(half["correction"], 2)
    assert full["at_scale"]
    assert math.isclose(fit["factor"], 11 / 24) and not fit["at_scale"]
    assert same_size["at_scale"]
    assert near["label"] == '1/8" = 1\'-0"' and none is None
    assert lens[:4] == [1.25, 2.5, 0.625, 3.75] and lens[4] is None  # NaN -> null


def test_build_writes_the_pages(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    foot = ('<footer class="site-foot">\n  <div class="wrap">\n'
            '    <nav class="foot-links" aria-label="Footer">\n      <a href="privacy.html">Privacy</a>\n    </nav>\n'
            '  </div>\n</footer>\n<script src="js/site.js"></script>\n</body>\n</html>\n')
    (site / "free-pdf-redaction-and-ocr.html").write_text(
        '<html><head><meta name="theme-color" content="#fff">\n<link rel="stylesheet" href="css/site.css">\n'
        '</head>\n<body>\n<a class="brand" href="index.html">QuantiSheet</a>\n<main id="content" class="page">x</main>\n'
        + foot, encoding="utf-8")
    (site / "sitemap.xml").write_text('<urlset>\n</urlset>\n', encoding="utf-8")
    out = tmp_path / "out"
    build.main(str(site), str(out))
    for slug, _, _ in build.TOOLS:
        page = (out / "tools" / slug / "index.html").read_text(encoding="utf-8")
        assert build.CTA_LINE in page and 'href="https://quantisheet.com/app/"' in page
        assert 'href="/css/site.css"' in page and 'href="/"' in page
        assert "style=" not in page and "onclick" not in page          # the site's CSP
        assert page.count("<script") == page.count('<script src="') + 1  # + the ld+json
        assert f"<loc>https://quantisheet.com/tools/{slug}/</loc>" in (out / "sitemap.xml").read_text()
    assert "/*TABLES*/" not in (out / "tools" / "calc.js").read_text()
    assert 'aria-label="Free calculators"' in (out / "free-pdf-redaction-and-ocr.html").read_text()
