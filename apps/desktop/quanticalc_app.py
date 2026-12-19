"""QuantiCalc for Windows, Mac and Linux: QuantiSheet's construction
calculators in a window of their own.

The calculators are the shared quanticalc package, the same code
QuantiSheet runs, so the numbers match it exactly. This file is only the
window: the app's own settings (Imperial / Metric), Date and Time from
the More menu, and Copy Results. There is no drawing or estimate here, so
Add to Estimate and Import Roof Report are left out.

    python apps/desktop/quanticalc_app.py"""
import sys

from PySide6.QtCore import QSettings
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow

from quanticalc import __version__
from quanticalc.engine import calcunits
from quanticalc.ui import host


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
    store = QSettings()
    calcunits.use_store(lambda k: store.value(k), store.setValue)
    host.install(host.Host())
    w = Window()
    w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
