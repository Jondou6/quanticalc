"""calc.quantisheet.com shows examples only; the phone apps keep the
working calculators (Dec 21)."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "tools" / "build_web.py"


def test_site_has_examples_and_no_calculator(tmp_path):
    out = tmp_path / "web"
    subprocess.run([sys.executable, str(BUILD), str(out)], check=True)
    files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
    assert files == ["_headers", "app.css", "icon-192.png", "index.html", "robots.txt", "site.css", "sitemap.xml", "sw.js"]
    page = (out / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<(input|select|textarea|form|button)\b|pyodide|quanticalc\.zip", page, re.I)
    assert "/releases/" not in page        # the apps need a sign-up
    keys = re.findall(r'<a class="card" href="#(\w+)">', page)
    assert len(keys) == 27 and {"calc", "concrete", "more"} <= set(keys)
    for key in keys:
        part = page.split(f'<section class="one" id="{key}">')[1].split("</section>")[0]
        assert 'href="https://quantisheet.com/#platforms"' in part
        assert 'href="https://quantiops.com/app/?signup#calculators"' in part
        assert re.search(r"Answer</h3>.*\d", part, re.S), key


def test_phone_apps_use_the_app_build():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    # Android, iOS and the Mac App Store build (Mac Catalyst, Dec 29)
    assert ci.count("build_web.py --app www") == 3 and "build_web.py www" not in ci
    assert "build_web.py --app www" in (ROOT / "apps/mobile/package.json").read_text(encoding="utf-8")


def test_site_build_refuses_the_phone_folder():
    r = subprocess.run([sys.executable, str(BUILD), "www"], cwd=ROOT / "apps/mobile", capture_output=True, text=True)
    assert r.returncode and "--app" in r.stderr
    assert not (ROOT / "apps/mobile/www/index.html").exists() or "pyodide" in (ROOT / "apps/mobile/www/app.js").read_text()


def test_search_engines_find_the_page(tmp_path):
    """Dec 29 (chief's SEO notes, approved by Jon): canonical, share tags,
    structured data, robots.txt and a sitemap."""
    import json
    import re
    import subprocess
    import sys
    out = tmp_path / "web"
    subprocess.run([sys.executable, "tools/build_web.py", str(out)], check=True,
                   capture_output=True, cwd=ROOT)
    page = (out / "index.html").read_text(encoding="utf-8")
    assert '<link rel="canonical" href="https://calc.quantisheet.com/">' in page
    for tag in ('property="og:title"', 'property="og:url" content="https://calc.quantisheet.com/"',
                'property="og:image"', 'name="twitter:card" content="summary_large_image"'):
        assert tag in page, tag
    ld = json.loads(re.search(r'<script type="application/ld\+json">\s*(.*?)\s*</script>', page, re.S).group(1))
    assert ld["@type"] == "SoftwareApplication" and ld["url"] == "https://calc.quantisheet.com/"
    robots = (out / "robots.txt").read_text()
    assert "Sitemap: https://calc.quantisheet.com/sitemap.xml" in robots and "Allow: /" in robots
    sm = (out / "sitemap.xml").read_text()
    assert sm.startswith("<?xml") and sm.count("<loc>") == 1 and "<loc>https://calc.quantisheet.com/</loc>" in sm
    headers = (out / "_headers").read_text()
    assert "/robots.txt\n  Content-Type: text/plain" in headers
    assert "/sitemap.xml\n  Content-Type: application/xml" in headers
