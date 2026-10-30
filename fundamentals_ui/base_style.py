# ==============================================================================
#                        CASSIO MURAKAMI - FEM SOLVER
#                          Project: Fundamentals UI
#                            Title: base_style.py
# ==============================================================================
"""
The look shared by the whole application, applied once on the QApplication: Qt's "Fusion" style, a palette, the
font and a base style sheet (tooltips, menus, scroll bars, the product bar). Each wing applies its own rules to
itself only (QWidget.setStyleSheet), so that no wing erases the other's: a style sheet set on the application is
one for everybody, and the last wing built would win.
"""
from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

from fundamentals_ui import theme as t

FONT = "Segoe UI"            # the system face of Windows

BASE_SHEET = f"""
QToolTip {{ background: {t.RAISED}; color: {t.TEXT}; border: 1px solid {t.FIELD_BORDER}; padding: 6px; }}
QMenu {{ background: {t.RAISED}; color: {t.TEXT}; border: 1px solid {t.BORDER}; }}
QMenu::item:selected {{ background: {t.SELECTED}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0px; }}
QScrollBar::handle {{ background: {t.BORDER}; border-radius: 4px; min-height: 24px; min-width: 24px; }}
QScrollBar::handle:hover {{ background: {t.FIELD_BORDER}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0px; height: 0px; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QFrame#ProductBar {{ background: {t.DEEP}; border: none; border-bottom: 1px solid {t.BORDER}; }}
QFrame#ProductBar QLabel {{ background: transparent; }}
QLabel#ProductName {{ color: {t.TEXT}; font-family: "{FONT}"; font-size: 10.5pt; font-weight: 600; padding-right: 14px; }}
QToolButton#WingTab {{ color: {t.SECONDARY}; background: transparent; border: none; border-bottom: 2px solid transparent;
                       padding: 11px 14px 9px 14px; font-family: "{FONT}"; font-size: 10pt; }}
QToolButton#WingTab:hover {{ color: {t.TEXT}; }}
QToolButton#WingTab:checked {{ color: {t.TEXT}; border-bottom: 2px solid {t.ACCENT}; }}
QToolButton#WingTab:focus {{ color: {t.TEXT}; background: {t.RAISED}; }}
QComboBox#ProductLanguage {{ background: transparent; color: {t.SECONDARY}; border: none; padding: 3px 6px; font-size: 9pt; }}
QComboBox#ProductLanguage:hover {{ color: {t.TEXT}; background: {t.RAISED}; }}
QComboBox#ProductLanguage:focus {{ border: 1px solid {t.ACCENT}; }}
QComboBox#ProductLanguage QAbstractItemView {{ background: {t.RAISED}; color: {t.TEXT}; selection-background-color: {t.SELECTED}; }}
QToolButton#About {{ color: {t.SECONDARY}; background: transparent; border: 1px solid {t.FIELD_BORDER}; border-radius: 9px;
                     min-width: 18px; max-width: 18px; min-height: 18px; max-height: 18px; font-size: 8pt; font-weight: 700; }}
QToolButton#About:hover, QToolButton#About:focus {{ color: {t.ACCENT}; border-color: {t.ACCENT}; }}
QToolButton#SoundToggle {{ background: transparent; border: 1px solid transparent; border-radius: 5px; }}
QToolButton#SoundToggle:hover, QToolButton#SoundToggle:focus {{ background: {t.RAISED}; border-color: {t.ACCENT}; }}
QToolButton#SoundToggle:checked {{ background: {t.SELECTED}; }}
"""

def base_palette() -> QPalette:
    """Explicit colours for every role, so Windows' own light/dark mode never mixes in."""
    result = QPalette()
    colours = {
        QPalette.Window: t.SURFACE, QPalette.WindowText: t.TEXT,
        QPalette.Base: t.RAISED, QPalette.AlternateBase: t.SELECTED, QPalette.Text: t.TEXT,
        QPalette.Button: t.RAISED, QPalette.ButtonText: t.TEXT,
        QPalette.ToolTipBase: t.RAISED, QPalette.ToolTipText: t.TEXT, QPalette.PlaceholderText: t.SECONDARY,
        QPalette.Highlight: t.ACCENT, QPalette.HighlightedText: t.ON_ACCENT, QPalette.Link: t.ACCENT,
    }
    for role, colour in colours.items():
        result.setColor(role, QColor(colour))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        result.setColor(QPalette.Disabled, role, QColor(t.DISABLED))
    return result

def apply_base_style(app: QApplication) -> None:
    """The look of the application as a whole. Every wing calls it, so that it also runs alone; once the base is on,
    a second call changes nothing (setting a style again would restyle every widget of every wing)."""
    if app.styleSheet() == BASE_SHEET:
        return
    app.setStyle("Fusion")
    app.setPalette(base_palette())
    app.setFont(QFont(FONT, 9))
    app.setStyleSheet(BASE_SHEET)
