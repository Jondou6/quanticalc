"""The calculator pages on quantisheet.com/tools/ show worked examples; the
calculators themselves are in QuantiSheet. Build the pages and check that
nothing on them calculates and that the answers shown are right."""
import html
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "site_calculators"))

import build  # noqa: E402

OLD_ROW = ('    <nav class="foot-links" aria-label="Free calculators">\n'
           '      <a href="/tools/">Free calculators</a>\n    </nav>\n')


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("site")
    site = tmp / "site"
    site.mkdir()
    (site / "free-pdf-redaction-and-ocr.html").write_text(
        '<html><head><meta name="theme-color" content="#fff">\n<link rel="stylesheet" href="css/site.css">\n'
        '</head>\n<body>\n<a class="brand" href="index.html">QuantiSheet</a>\n<main id="content" class="page">x</main>\n'
        '<footer class="site-foot">\n  <div class="wrap">\n'
        '    <nav class="foot-links" aria-label="Footer">\n      <a href="privacy.html">Privacy</a>\n    </nav>\n'
        + OLD_ROW + '  </div>\n</footer>\n<script src="js/site.js"></script>\n</body>\n</html>\n', encoding="utf-8")
    (site / "js").mkdir()
    (site / "js" / "all-cta.js").write_text("(function () {\n" + build.CTA_JS_WAS + "})();\n")
    (site / "sitemap.xml").write_text(
        "<urlset>\n  <url>\n    <loc>https://quantisheet.com/app/</loc>\n  </url>\n</urlset>\n", encoding="utf-8")
    build.main(str(site), str(tmp / "out"))
    return tmp / "out"


def page(out, slug):
    return (out / "tools" / slug / "index.html").read_text(encoding="utf-8")


def text(out, slug):
    return html.unescape(re.sub(r"<[^>]+>", " ", page(out, slug)))


@pytest.mark.parametrize("slug", [""] + [s for s, _, _ in build.TOOLS])
def test_pages_only_show_examples(out, slug):
    p = page(out, slug)
    assert not re.search(r"<(form|select|textarea|button)\b", p)
    assert set(re.findall(r'<input[^>]*type="(\w+)"', p)) <= {"radio"}
    assert re.findall(r'<script src="([^"]+)"', p) == ["/js/site.js"]
    assert "style=" not in p and "onclick" not in p              # the site's CSP
    assert "calc.quantisheet.com" not in p and "/app/" not in p  # no way round it
    assert not re.search(r"\bfree\b|no sign-up", re.sub(r'href="[^"]*"', "", p), re.I)
    assert 'href="/#platforms">Get QuantiSheet</a>' in p
    assert 'href="/css/site.css"' in p
    url = f"https://quantisheet.com/tools/{slug + '/' if slug else ''}"
    assert f'<link rel="canonical" href="{url}">' in p
    assert f"<loc>{url}</loc>" in (out / "sitemap.xml").read_text()


@pytest.mark.parametrize("slug", [s for s, _, _ in build.TOOLS])
def test_every_example_can_be_picked(out, slug):
    p = page(out, slug)
    n = len(re.findall(r'type="radio"', p))
    assert 3 <= n <= 5 and p.count(" checked>") == 1
    for i in range(1, n + 1):
        assert f'id="ex-{i}"' in p and f'<label for="ex-{i}">' in p and f'ex-panel-{i}"' in p


def test_no_calculator_files_are_shipped(out):
    assert sorted(p.name for p in (out / "tools").iterdir() if p.is_file()) == ["index.html", "tools.css"]


@pytest.mark.parametrize("slug,answers", [
    # worked by hand
    ("concrete-yardage", ["5.25", "4.94 yd³", "133.3 ft³", "4.75", "120 ft³"]),
    ("drywall-sheets", ["533 ft²", "19", "1,500 ft²", "35", "1,152 ft²", "40"]),
    ("conduit-fill", ["1/2″ EMT", "3/4″ EMT", "0.0532 in²", "Over the NEC limit"]),
    ("markup-margin", ["$12,500.00", "20.00%", "$13,333.33", "33.33%", "$12,000.00"]),
    ("pdf-scale-checker", ["50.0%", '1/8" = 1\'-0"', "100.0%", "93.8%", "45.8%", "× 2.0000"]),
    ("feet-inches", ["17' 3-7/8\"", "8' 1-1/4\"", "128.13 sq ft", "133.33 cu ft", "4.94 cu yd", "15"]),
    ("fence", ["21", "posts, 10 ft long", "57 (3 per section)", "335 with 5% waste", "41 bags of 80 lb"]),
    ("deck", ["29", "13 at 12'", "676", "15%"]),
    ("retaining-wall", ["320", "8 courses × 38", "2 layers, 4' long", "53", "permit and an engineered design"]),
    ("ada-ramp", ["2 × 24'", "1 landing between", "63'", "Not needed (6 in or less)", "only for a total rise up to 6"]),
    ("stairs", ["14", "of 7-5/8\"", "10' 10\"", "of 7-1/4\"", "21", "Risers are over 7.75"]),
])
def test_answers(out, slug, answers):
    t = text(out, slug)
    for a in answers:
        assert a in t, a


def test_footer_row_is_replaced_not_doubled(out):
    p = (out / "free-pdf-redaction-and-ocr.html").read_text()
    assert p.count('aria-label="Calculators"') == 1 and "Free calculators" not in p


def test_sitemap_keeps_the_urls_it_had(out):
    assert "<loc>https://quantisheet.com/app/</loc>" in (out / "sitemap.xml").read_text()


def test_download_buttons_know_the_home_page(out):
    js = (out / "js" / "all-cta.js").read_text()
    assert build.CTA_JS_WAS not in js
    home = re.compile(re.search(r"home = /(.+)/i\.test", js).group(1).replace("\\/", "/"), re.I)
    assert all(home.match(p) for p in ("/", "/index.html", "/index"))
    assert not any(home.match(p) for p in ("/tools/", "/tools/conduit-fill/", "/terms.html"))
