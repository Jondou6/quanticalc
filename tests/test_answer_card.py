"""Dec 20: the answer card hugs its text - no empty band above the answer
(seen in a Windows 1.1.70 capture of the Calculators)."""
import pytest

pytest.importorskip("PySide6")


def _pe(app):
    for _ in range(6):
        app.processEvents()


@pytest.mark.parametrize("width", [480, 620, 1000])
def test_every_answer_starts_at_the_top_and_fits(qapp, width):
    from PySide6.QtCore import Qt
    from quanticalc.ui.calculators_ui import CalculatorDialog
    d = CalculatorDialog(None, None)
    d.resize(width, 800)
    d.show()
    _pe(qapp)
    try:
        for i in range(d.tabs.count()):
            d.open_card({"tab": i})
            _pe(qapp)
            out = getattr(d._tab_at(i), "out", None)
            if out is None:
                continue
            name = d.tabs.tabText(i)
            assert out.alignment() & Qt.AlignTop, name
            need = out.heightForWidth(out.width())
            assert out.height() - need <= 4, (name, out.height(), need)
            # the hint no longer asks for the narrow-width height
            assert out.sizeHint().height() == need, name
    finally:
        d.close()


def test_date_calculator_answer_starts_at_the_top(qapp):
    from PySide6.QtCore import Qt
    from quanticalc.ui import datecalc_ui
    tabs = [c for c in vars(datecalc_ui).values()
            if isinstance(c, type) and issubclass(c, datecalc_ui._Tab)
            and c is not datecalc_ui._Tab]
    assert tabs
    src = open(datecalc_ui.__file__, encoding="utf-8").read()
    assert "fit_answer(self.out)" in src
    from quanticalc.ui.calculators_ui import fit_answer
    from PySide6.QtWidgets import QLabel
    lab = QLabel("x")
    fit_answer(lab)
    assert lab.alignment() & Qt.AlignTop


def test_quanticalc_home_more_card_says_date_and_time(qapp):
    """Dec 20: the desktop card home showed 'sheathing, traced grades' on
    QuantiCalc's More card though those need a PDF (the web was right)."""
    from quanticalc.ui import host
    from quanticalc.ui.calculators_ui import CalculatorDialog
    assert not host.current.has_drawings          # standalone defaults
    d = CalculatorDialog(None, None)
    more = [c for c in d.home.cards if c["key"] == "more"][0]
    assert more["subtitle"] == "Date and time"
    assert d.home.cards is d.cards


def test_spin_boxes_get_visible_step_arrows(qapp):
    """Dec 20: the dark theme drew the spin boxes' step buttons as dark
    squares with no arrows."""
    import os
    import re
    from quanticalc.ui import host
    from quanticalc.ui.calculators_ui import dialog_css
    for tokens in (host.DARK, host.LIGHT):
        css = dialog_css(tokens)
        imgs = re.findall(r"::(?:up|down)-arrow\{image:url\(([^)]+)\)", css)
        assert len(imgs) == 4
        assert all(os.path.exists(p) for p in imgs)
