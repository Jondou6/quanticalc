"""The iPhone and iPad app zoomed in after the Concrete Length field's
keyboard closed (0.3.0, 0.3.1): iOS zooms the page when a field under
16px gets focus. `font:16px inherit` is not valid CSS, so the 16px was
dropped and the fields fell back to the system's small control font."""
import os
import re

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "apps", "web")


def _css():
    with open(os.path.join(WEB, "app.css"), encoding="utf-8") as f:
        return f.read()


def test_no_invalid_font_shorthand():
    # `inherit` can't share a font shorthand with a size: the whole line is dropped
    assert not re.search(r"font:[^;}]*\S\s+inherit", _css())


def test_fields_are_16px_or_more():
    css = _css()
    for sel in (".rows input,.rows select,.rows textarea{", "#search{", ".rows textarea{"):
        rule = css[css.index(sel):].split("}", 1)[0]
        sizes = [int(n) for n in re.findall(r"font(?:-size)?:[^;]*?(\d+)px", rule)]
        assert sizes and min(sizes) >= 16, (sel, rule)


def test_ios_app_does_not_zoom():
    with open(os.path.join(WEB, "app.js"), encoding="utf-8") as f:
        js = f.read()
    assert "maximum-scale=1" in js and 'getPlatform() === "ios"' in js
