"""The disclaimer shows wherever an answer does (Dec 24)."""
from pathlib import Path

from quanticalc.engine import disclaimer

ROOT = Path(__file__).resolve().parents[1]


def test_wording():
    assert "Estimates only" in disclaimer.SHORT
    full = disclaimer.full_text()
    for words in ("not engineering", "as is", "not liable", "licensed professional",
                  "local code"):
        assert words in full


def test_web_app_shows_it():
    page = (ROOT / "apps" / "web" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "apps" / "web" / "app.js").read_text(encoding="utf-8")
    assert page.count('class="disclaimer"') == 2          # answers and keypad
    assert 'id="terms"' in page and "I understand" in page
    assert f'const TERMS = "{disclaimer.VERSION}"' in js


def test_desktop_shows_it(qapp):
    from quanticalc.ui.calculators_ui import CalculatorDialog
    d = CalculatorDialog(None, None)
    assert "Estimates only" in d.disclaimer.text()
    assert "Disclaimer" in d.disclaimer.text()


def test_example_pages_carry_it():
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    src = (ROOT / "tools" / "example_page.py").read_text(encoding="utf-8")
    assert "DISCLAIMER_SHORT" in src and "DISCLAIMER_FULL" in src
    site = (ROOT / "tools" / "site_calculators" / "build.py").read_text(encoding="utf-8")
    assert "disclaimer.SHORT" in site
