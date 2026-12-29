"""What the calculators need from the app they run inside.

The calculator forms are shared by QuantiSheet and QuantiCalc. A few
things belong to the host app, not the calculators: its colour theme, the
open drawing's takeoff, roof-report import and the estimate that "Add to
Estimate" writes to. The host plugs those in with install(); with nothing
installed (QuantiCalc on its own) the forms use the defaults below - the
QuantiSheet colours, no drawing, and no estimate or roof-report buttons.

QuantiSheet installs its own Host from app/calc_host.py at start-up."""

# QuantiSheet's colour tokens (theme.py), so the standalone app looks the same
# (green inside the app; red is for the outside brand: icon, tiles, store art)
DARK = {
    "window": "#1b1c1f", "surface": "#232428", "surface2": "#2b2d32",
    "raised": "#33353b", "border": "#3a3c43", "border2": "#4a4d55",
    "text": "#e8e9ec", "muted": "#9a9da6", "faint": "#6b6e77",
    "accent": "#0e6a60", "accent2": "#1f746b", "on_accent": "#ffffff",
    "accent_text": "#3dbba9",
    "accent_soft": "#173430", "canvas": "#131416", "danger": "#f05252",
    "ok": "#3fb27f", "warn": "#e3a008", "tip": "#2b2d32",
}
LIGHT = {
    "window": "#f3f4f6", "surface": "#ffffff", "surface2": "#f5f6f8",
    "raised": "#eceef2", "border": "#e5e7eb", "border2": "#d1d5db",
    "text": "#16181d", "muted": "#5f6470", "faint": "#9aa0ab",
    "accent": "#0e6a60", "accent2": "#0b5a51", "on_accent": "#ffffff",
    "accent_text": "#0e6a60",
    "accent_soft": "#e2f1ee", "canvas": "#e4e7ec", "danger": "#d92d20",
    "ok": "#12865a", "warn": "#b54708", "tip": "#16181d",
}


class Host:
    """The standalone defaults. A host app subclasses this and overrides
    what it has."""
    name = "QuantiCalc"
    # opens drawings (the More menu's PDF calculators are offered)
    has_drawings = False

    def tokens(self):
        """The colour tokens to paint with (dark or light)."""
        try:
            from PySide6.QtCore import Qt
            from PySide6.QtGui import QGuiApplication
            dark = QGuiApplication.styleHints().colorScheme() == \
                Qt.ColorScheme.Dark
        except Exception:                                 # noqa: BLE001
            dark = False
        return DARK if dark else LIGHT

    def extra_css(self, t):
        """Qt style sheet added after the calculators' own (dialog_css), for
        a host's own look. None by default."""
        return ""

    def widgets_added(self, root):
        """New controls were added to an open window (a calculator built
        the first time it is shown, Dec 29); a host that names controls
        for screen readers names these too. Nothing by default."""

    def on_theme_changed(self, fn):
        """Call fn() when the app's theme changes."""
        try:
            from PySide6.QtGui import QGuiApplication
            QGuiApplication.styleHints().colorSchemeChanged.connect(
                lambda *_: fn())
        except Exception:                                 # noqa: BLE001
            pass

    def takeoff_items(self, doc):
        """The open drawing's takeoff totals: [{"type", "group", "unit",
        "value"}]. None open - nothing."""
        return []

    # a module with import_file(path), NAMES and RoofReportError, or None
    # (no Import Roof Report button)
    roof_report = None

    def can_add_to_estimate(self, doc):
        return False

    def add_to_estimate(self, doc, rows, note):
        """Put rows [(desc, qty, unit, code)] on doc's estimate; returns the
        new line ids."""
        return []


current = Host()


def install(host):
    """Make host the app the calculators run inside."""
    global current
    current = host
    return host
