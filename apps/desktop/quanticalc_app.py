"""QuantiCalc for Windows, Mac and Linux: QuantiSheet's construction
calculators in a window of their own.

The calculators are the shared quanticalc package, the same code
QuantiSheet runs, so the numbers match it exactly. This file is only the
window: the app's own settings (Imperial / Metric), Date and Time from
the More menu, and Copy Results. There is no drawing or estimate here, so
Add to Estimate and Import Roof Report are left out.

    python apps/desktop/quanticalc_app.py"""
import sys

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow

from quanticalc import __version__
from quanticalc.engine import calcunits
from quanticalc.ui import host


class QuantiCalcHost(host.Host):
    """QuantiCalc's look: QuantiSheet's dark theme, with bold, filled red
    buttons (the Quanti red stays in the icon)."""

    def tokens(self):
        return host.DARK

    def on_theme_changed(self, fn):
        pass                       # always dark

    def extra_css(self, t):
        d = "QDialog#calcDialog "
        accent = (f"background:{t['accent']};color:{t['on_accent']};border:none;"
                 "border-radius:8px;font-weight:700;padding:8px 18px;"
                 "min-height:24px;")
        return (f"{d}QDialogButtonBox QPushButton{{{accent}}}"
                f"{d}QDialogButtonBox QPushButton:hover{{background:{t['accent2']}}}"
                f"{d}QPushButton#calcAdd{{{accent}}}"
                f"{d}QPushButton#calcCopy{{{accent}}}"
                f"{d}QPushButton#calcBack{{background:{t['surface2']};"
                f"color:{t['text']};border:1px solid {t['border2']};"
                "border-radius:8px;font-weight:600;padding:8px 14px}"
                f"{d}QPushButton#calcChip{{background:{t['surface2']};"
                f"color:{t['text']};border:1px solid {t['border2']};"
                "border-radius:14px;font-weight:600;padding:6px 14px}"
                f"{d}QPushButton#calcChip:checked{{{accent}border-radius:14px}}")


def dark_palette(app, t):
    """Every plain Qt widget (spin boxes, labels, menus) in the dark tokens."""
    from PySide6.QtGui import QColor, QPalette
    app.setStyle("Fusion")
    p = QPalette()
    for role, key in ((QPalette.Window, "window"), (QPalette.Base, "surface2"),
                      (QPalette.AlternateBase, "surface"),
                      (QPalette.Button, "surface2"), (QPalette.Text, "text"),
                      (QPalette.WindowText, "text"),
                      (QPalette.ButtonText, "text"),
                      (QPalette.ToolTipBase, "surface"),
                      (QPalette.ToolTipText, "text"),
                      (QPalette.Highlight, "accent"),
                      (QPalette.HighlightedText, "on_accent"),
                      (QPalette.PlaceholderText, "faint")):
        p.setColor(role, QColor(t[key]))
    app.setPalette(p)


class Window(QMainWindow):
    """The main window: the Calculators dialog's contents fill it."""

    def __init__(self):
        super().__init__()
        from quanticalc.ui.calculators_ui import CalculatorDialog
        self.setWindowTitle(f"QuantiCalc {__version__}")
        self.calc = CalculatorDialog(self, None)
        self.calc.setWindowFlags(self.calc.windowFlags() & ~0x1)  # child
        self.setCentralWidget(self.calc)
        self.calc.rejected.connect(self.close)       # its Close button
        self.resize(self.calc.size())

    # the More menu's entries a window without a drawing can open
    def date_calculators(self):
        from quanticalc.ui.datecalc_ui import DateCalcDialog
        d = DateCalcDialog(self)
        d.show()
        return d


TERMS_KEY = "legal/terms_agreed"


def agree_to_terms(store, ask=None):
    """The first time (and whenever the wording changes) the full
    disclaimer must be agreed to before the calculators open (legal review,
    Dec 24). ask(text) returns True for I Understand and Agree; the default
    is a dialog with that button and Quit. Returns True if agreed."""
    from quanticalc.engine import disclaimer
    if store.value(TERMS_KEY) == disclaimer.VERSION:
        return True
    if ask is None:
        def ask(_text):
            from PySide6.QtWidgets import QMessageBox
            box = QMessageBox()
            box.setWindowTitle("Before you start")
            box.setIcon(QMessageBox.Information)
            box.setTextFormat(Qt.RichText)
            box.setText(disclaimer.html())
            ok = box.addButton(disclaimer.AGREE, QMessageBox.AcceptRole)
            box.addButton("Quit", QMessageBox.RejectRole)
            box.exec()
            return box.clickedButton() is ok
    if not ask(disclaimer.full_text()):
        return False
    store.setValue(TERMS_KEY, disclaimer.VERSION)
    return True


def press_agree():
    """--check: press I Understand and Agree in the terms dialog, as a person
    would. Tries again until the dialog is up."""
    from quanticalc.engine import disclaimer
    box = QApplication.activeModalWidget()
    for b in box.buttons() if box else ():
        if b.text().replace("&", "") == disclaimer.AGREE:
            return b.click()
    QTimer.singleShot(100, press_agree)


def check(w, store):
    """Work out every calculator once, and see that the terms aren't asked
    again. Part of `QuantiCalc --check`."""
    def asked_again(_text):
        raise RuntimeError("the terms are asked again after agreeing")
    agree_to_terms(store, asked_again)
    tabs = w.calc.tabs
    for i in range(tabs.count()):
        tabs.setCurrentIndex(i)
        QApplication.processEvents()
        if not w.calc.copy() and tabs.tabText(i) != "Calculator":
            raise RuntimeError(f"no answer from {tabs.tabText(i)}")
    w.date_calculators().close()
    return 0


def main(argv=None):
    app = QApplication(sys.argv if argv is None else argv)
    app.setOrganizationName("Allstate Services LLC")
    app.setApplicationName("QuantiCalc")
    app.setApplicationVersion(__version__)
    import os
    import quanticalc.ui
    icon = os.path.join(os.path.dirname(quanticalc.ui.__file__), "icon.png")
    if os.path.isfile(icon):
        app.setWindowIcon(QIcon(icon))
    # --check: a first launch from start to finish, the terms included, then
    # every calculator, then quit. CI runs it on each packaged app. It takes
    # the same path as a person's launch, only with empty settings of its own.
    checking = "--check" in app.arguments()
    if checking:
        import tempfile
        folder = tempfile.TemporaryDirectory()
        store = QSettings(os.path.join(folder.name, "check.ini"), QSettings.IniFormat)
        QTimer.singleShot(0, press_agree)
    else:
        store = QSettings()
    if not agree_to_terms(store):
        return 1 if checking else 0
    calcunits.use_store(lambda k: store.value(k), store.setValue)
    host.install(QuantiCalcHost())
    dark_palette(app, host.DARK)
    w = Window()
    w.show()
    return check(w, store) if checking else app.exec()


if __name__ == "__main__":
    sys.exit(main())
