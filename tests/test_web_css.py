"""The web page's text boxes stay at 16px or more: iPhone zooms the page
in on a smaller one and leaves it zoomed (Dec 20, Concrete "blew up")."""
import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "apps/web/app.css").read_text()


def test_no_font_shorthand_with_inherit():
    # "font:16px inherit" is not valid CSS: the whole line is dropped
    bad = re.findall(r"font:\s*[^;}]*\binherit\b[^;}]*", CSS)
    assert [b for b in bad if b.strip() != "font:inherit"] == []


def test_text_boxes_are_16px_or_more():
    assert re.search(r"input,select,textarea\{font-size:max\(16px,1em\)\}", CSS)
    for size in re.findall(r"\.rows input[^{]*\{[^}]*font-size:(\d+)px", CSS):
        assert int(size) >= 16
    m = re.search(r"#search\{[^}]*font-size:(\d+)px", CSS)
    assert m and int(m.group(1)) >= 16
