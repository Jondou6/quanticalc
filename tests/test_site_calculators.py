"""The calculator example pages on quantisheet.com/tools/ (Jon, Dec 21:
examples only, the working calculators are in QuantiSheet). Their numbers
come from the engine at build time; check a few against the engine and that
the pages carry no calculator code."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "site_calculators"))

import build  # noqa: E402
from quanticalc.engine import calculators as calc  # noqa: E402
from quanticalc.engine import mepcalc, sitecalc  # noqa: E402


def site(tmp_path):
    s = tmp_path / "site"
    s.mkdir()
    foot = ('<footer class="site-foot">\n  <div class="wrap">\n'
            '    <nav class="foot-links" aria-label="Footer">\n      <a href="privacy.html">Privacy</a>\n    </nav>\n'
            '    <nav class="foot-links" aria-label="Free calculators">\n      <a href="/tools/">Free calculators</a>\n    </nav>\n'
            '  </div>\n</footer>\n<script src="js/site.js"></script>\n</body>\n</html>\n')
    (s / "free-pdf-redaction-and-ocr.html").write_text(
        '<html><head><meta name="theme-color" content="#fff">\n<link rel="stylesheet" href="css/site.css">\n'
        '</head>\n<body>\n<a class="brand" href="index.html">QuantiSheet</a>\n<main id="content" class="page">x</main>\n'
        + foot, encoding="utf-8")
    (s / "sitemap.xml").write_text("<urlset>\n  <url>\n    <loc>https://quantisheet.com/</loc>\n  </url>\n</urlset>\n",
                                   encoding="utf-8")
    out = tmp_path / "out"
    build.main(str(s), str(out))
    return out


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_pages_are_examples_without_calculators(tmp_path):
    out = site(tmp_path)
    assert sorted(os.listdir(out / "tools")) == sorted(
        ["index.html", "tools.css"] + [s for s, _, _ in build.TOOLS])
    for slug, _, _ in build.TOOLS:
        page = (out / "tools" / slug / "index.html").read_text(encoding="utf-8")
        assert '<details class="example" open>' in page and page.count('class="example"') >= 4
        assert "<form" not in page and "<input" not in page and "calc.js" not in page and "ui.js" not in page
        assert 'id="get-quantisheet"' in page and build.GET_LABEL in page
        low = page.lower()
        assert "no sign-up" not in low and "no login" not in low and "nothing you type" not in low
        assert "free calculator" not in low
        assert "style=" not in page and "onclick" not in page          # the site's CSP
        assert 'href="/css/site.css"' in page
    xml = (out / "sitemap.xml").read_text()
    assert "<loc>https://quantisheet.com/</loc>" in xml and xml.count("/tools/") == 6
    foot = (out / "free-pdf-redaction-and-ocr.html").read_text()
    assert "Free calculators" not in foot and foot.count('aria-label="Calculator examples"') == 1


def test_example_numbers_come_from_the_engine(tmp_path):
    out = site(tmp_path)
    concrete = text((out / "tools/concrete-yardage/index.html").read_text(encoding="utf-8"))
    r = calc.concrete("slab", length=20, width=20, thick_in=4)
    assert f"Order {r['order_cy']:g} cubic yards" in concrete
    footing = calc.concrete("footing", length=100, width_in=24, depth_in=12)
    assert f"Order {footing['order_cy']:g} cubic yards" in concrete
    drywall = text((out / "tools/drywall-sheets/index.html").read_text(encoding="utf-8"))
    d = sitecalc.drywall(wall_sf=416, ceiling_sf=168, openings_sf=51)
    assert f"Sheets {d['boards']} of 4 × 8" in drywall
    conduit = text((out / "tools/conduit-fill/index.html").read_text(encoding="utf-8"))
    c = mepcalc.conduit_fill("EMT", [("10", 9)])
    assert f"Conduit {c['trade_size']}″ EMT Fill {c['pct']:.1f}%" in conduit
    assert "Over the limit" in conduit
    margin = text((out / "tools/markup-margin/index.html").read_text(encoding="utf-8"))
    assert "Selling price $13,333.33" in margin and "Margin on price 20.00%" in margin
    scale = text((out / "tools/pdf-scale-checker/index.html").read_text(encoding="utf-8"))
    assert "Printed at 50.0%" in scale and "Printed at 95.0%" in scale


def test_markup_margin_and_scale_math():
    r = build.markup_margin(10000, "margin", 25)
    assert round(r["price"], 2) == 13333.33 and round(r["markup"], 4) == 33.3333
    assert round(build.markup_margin(40000, "price", 48500)["margin"], 2) == 17.53
    s = build.scale_check(0.25, 10, 1.25)
    assert s["ratio"] == 0.5 and not s["at_scale"]
    assert build.scale_check(0.25, 20, 5)["at_scale"]
