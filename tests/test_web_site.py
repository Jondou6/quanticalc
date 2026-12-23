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
    assert files == ["_headers", "app.css", "icon-192.png", "index.html", "site.css", "sw.js"]
    page = (out / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<(input|select|textarea|form|button)\b|pyodide|quanticalc\.zip", page, re.I)
    assert "/releases/" not in page        # the apps need a sign-up
    keys = re.findall(r'<a class="card" href="#(\w+)">', page)
    assert len(keys) == 21 and {"calc", "concrete", "more"} <= set(keys)
    for key in keys:
        part = page.split(f'<section class="one" id="{key}">')[1].split("</section>")[0]
        assert 'href="https://quantisheet.com/#platforms"' in part
        assert 'href="https://quantiops.com/app/?signup#calculators"' in part
        assert re.search(r"Answer</h3>.*\d", part, re.S), key


def test_phone_apps_use_the_app_build():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert ci.count("build_web.py --app www") == 2 and "build_web.py www" not in ci
    assert "build_web.py --app www" in (ROOT / "apps/mobile/package.json").read_text(encoding="utf-8")


def test_site_build_refuses_the_phone_folder():
    r = subprocess.run([sys.executable, str(BUILD), "www"], cwd=ROOT / "apps/mobile", capture_output=True, text=True)
    assert r.returncode and "--app" in r.stderr
    assert not (ROOT / "apps/mobile/www/index.html").exists() or "pyodide" in (ROOT / "apps/mobile/www/app.js").read_text()
