"""tools/guardrails.py catches what it should (Dec 24)."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("guardrails", ROOT / "tools" / "guardrails.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def test_secret_patterns(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "ROOT", tmp_path)
    (tmp_path / "a.py").write_text(
        'KEY = "AKIA' + "ABCDEFGHIJKLMNOP" + '"\npassword = "hunter2hunter2"\n'
        "-----BEGIN " + "PRIVATE KEY-----\n", encoding="utf-8")
    (tmp_path / "b.py").write_text("x = 1  # no secrets here\n", encoding="utf-8")
    hits = g.check_secrets(["a.py", "b.py"])
    assert len(hits) == 3 and all(h.startswith("a.py:") for h in hits)


def test_blocked_names(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "ROOT", tmp_path)
    (tmp_path / "seed.sql").write_text("insert into clients values ('Acme Widgets');",
                                       encoding="utf-8")
    (tmp_path / "ok.md").write_text("Acmeville is a town.", encoding="utf-8")
    hits = g.check_names(["seed.sql", "ok.md"], ["acme widgets", "acme"])
    assert hits == ["seed.sql: a blocked company name (#1)",
                    "seed.sql: a blocked company name (#2)"]


def test_public_page_pattern():
    assert not g.FORM.search('<input type="radio" name="ex" id="ex-1" checked>')
    assert g.FORM.search('<input type="number" id="len">')
    assert g.FORM.search("<select id=units>")
    assert g.FORM.search('<script src="pyodide.js">')


def test_the_repo_passes():
    assert g.check_secrets(g.tracked()) == []
    assert g.check_brand() == []


def test_red_only():
    """Dec 29: no blue, teal or green anywhere in the apps."""
    from tools import guardrails as g
    assert g.off_brand("0e6a60") and g.off_brand("2f9e44") and g.off_brand("1c7ed6")
    assert not g.off_brand("c4302b") and not g.off_brand("1b1c1f") and not g.off_brand("fff")
    assert not g.off_brand("f59f00") and not g.off_brand("8d6e63")
    assert g.check_colors() == []
