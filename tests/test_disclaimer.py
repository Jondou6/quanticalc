"""The disclaimer shows wherever an answer does (Dec 24), in the wording
of the legal review chief passed along."""
import html
import sys
from pathlib import Path

from quanticalc.engine import disclaimer

ROOT = Path(__file__).resolve().parents[1]


def test_wording():
    assert disclaimer.SHORT.startswith("Estimates only")
    assert "use at your own risk" in disclaimer.SHORT
    full = disclaimer.full_text()
    for words in ("not engineering", "AS IS", "NOT LIABLE", "licensed",
                  "always govern", "ADA Standards", "egress", "ALLSTATE SERVICES LLC"):
        assert words in full
    assert disclaimer.FULL[3] == disclaimer.FULL[3].upper()     # conspicuous
    assert "QuantiCalc" not in full                            # shared engine
    assert "NOT FOR PERMIT OR CONSTRUCTION" in disclaimer.STAMP


def test_other_products_can_name_themselves():
    f = disclaimer.full("QuantiOps")
    assert f[0].startswith("Planning estimates only. QuantiOps is not")
    assert "RELIANCE ON QUANTIOPS" in f[3]


def test_copied_results_end_with_it():
    assert disclaimer.with_short("12 risers") == "12 risers\n\n" + disclaimer.SHORT
    assert disclaimer.with_short("") == ""


def test_web_app_shows_it():
    page = (ROOT / "apps" / "web" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "apps" / "web" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "apps" / "web" / "app.css").read_text(encoding="utf-8")
    assert page.count(html.escape(disclaimer.SHORT, quote=False)) == 2
    assert page.count(disclaimer.html()) == 2               # first use, About
    assert disclaimer.AGREE in page
    assert html.escape(disclaimer.STAMP, quote=False) in page and ".stamp" in css
    assert f'const TERMS = "{disclaimer.VERSION}"' in js
    assert '"cancel"' in js and "preventDefault" in js      # can't skip it
    assert disclaimer.SHORT in js and "withShort(state" in js


def test_desktop_shows_it(qapp):
    from quanticalc.ui.calculators_ui import CalculatorDialog
    d = CalculatorDialog(None, None)
    assert "Estimates only" in d.disclaimer.text()
    assert "Disclaimer" in d.disclaimer.text()
    assert d.copy().endswith(disclaimer.SHORT)


def test_desktop_first_use_agreement():
    sys.path.insert(0, str(ROOT / "apps" / "desktop"))
    import quanticalc_app as qa

    class Store(dict):
        def value(self, k):
            return self.get(k)

        def setValue(self, k, v):
            self[k] = v

    s = Store()
    asked = []
    assert not qa.agree_to_terms(s, lambda t: asked.append(t) or False)
    assert qa.TERMS_KEY not in s
    assert qa.agree_to_terms(s, lambda t: True)
    assert s[qa.TERMS_KEY] == disclaimer.VERSION
    assert qa.agree_to_terms(s, lambda t: 1 / 0)            # not asked again
    s[qa.TERMS_KEY] = "old"
    assert not qa.agree_to_terms(s, lambda t: False)        # new wording asks


def test_example_pages_carry_it():
    src = (ROOT / "tools" / "example_page.py").read_text(encoding="utf-8")
    assert "DISCLAIMER_SHORT" in src and "DISCLAIMER_FULL" in src
    site = (ROOT / "tools" / "site_calculators" / "build.py").read_text(encoding="utf-8")
    assert "disclaimer.SHORT" in site
