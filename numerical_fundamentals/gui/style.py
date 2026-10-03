# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: style.py
# ==============================================================================
"""
Look of the main window: Qt "Fusion" style, a palette and a style sheet built
from a Theme (LIGHT, the academic lecture look; DARK). Every colour is defined
here once, including the colours of the matplotlib figures (mpl_colors). Two
themes: LIGHT has slate title bars, as in LaTeX lecture slides; DARK is modern
and near-black, with rounded surfaces and one blue accent. Icons are SVG files in
assets/ (the application icon and 16x16 line icons), recolored for each theme
by icon().
"""
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
APP_ICON_PATH = ASSETS_DIR / "app_icon.svg"         # a curve crossing the axis at its root
ICON_DIR = ASSETS_DIR / "icons"                     # 16x16 line icons drawn with currentColor (+ badge.svg, a dot)
ICON_NAMES = ("model", "solution", "results", "benchmark", "experimental", "verified", "known_difference", "expected_failure",
              "theory", "solve", "image", "core")
ICON_SIZES = (16, 32)                               # 32 px keeps them sharp on scaled screens (150%, 200%)

@dataclass(frozen=True)
class Theme:
    name: str
    window: str              # side panel, status bar, menus
    surface: str             # step bodies, theory panel
    raised: str              # inputs, chips, code box
    border: str              # separators, input borders
    text: str                # text and equations
    muted: str               # labels, secondary text
    disabled: str
    heading: str             # view title, welcome title
    accent: str              # equation numbers, highlight bar, open "?", links
    on_accent: str           # text on the accent color
    highlight: str           # row of the equation behind the result on screen
    bar_current: str         # title bar of the current step
    bar_done: str            # title bar of a finished step
    bar_locked: str          # title bar of a step not available yet
    bar_text: str
    bar_locked_text: str
    primary: str             # Solve button
    primary_hover: str
    primary_text: str
    primary_disabled: str
    primary_disabled_text: str
    progress: str
    tooltip: str
    tooltip_text: str
    ok: str
    warning: str
    error: str
    brand: str               # the orange of the application icon: Experimental on, Known difference
    failure: str             # expected failure badge
    toolbar: str             # background of the mode toolbar
    radius: int              # blocks and panels
    button_radius: int

LIGHT = Theme(
    name="light", window="#eef1f4", surface="#ffffff", raised="#ffffff", border="#d5dae0",
    text="#1f2328", muted="#5f6874", disabled="#9aa5b1", heading="#3d4f72",
    accent="#3d4f72", on_accent="#ffffff", highlight="#f1f4f9",
    bar_current="#3d4f72", bar_done="#5c6b87", bar_locked="#aab3c2", bar_text="#ffffff", bar_locked_text="#ffffff",
    primary="#3d4f72", primary_hover="#2f3e5b", primary_text="#ffffff", primary_disabled="#aab3c2",
    primary_disabled_text="#ffffff", progress="#3d4f72", tooltip="#1f2328", tooltip_text="#ffffff",
    ok="#2e7d32", warning="#b26a00", error="#c62828", brand="#e08a1e", toolbar="#ffffff", radius=5, button_radius=4,
    failure="#8e3b46")

DARK = Theme(
    name="dark", window="#0f0f0f", surface="#212121", raised="#272727", border="#3f3f3f",
    text="#f1f1f1", muted="#aaaaaa", disabled="#6b6b6b", heading="#f1f1f1",
    accent="#3ea6ff", on_accent="#0f0f0f", highlight="#1b2a3d",
    bar_current="#263850", bar_done="#2e2e2e", bar_locked="#1a1a1a", bar_text="#f1f1f1", bar_locked_text="#717171",
    primary="#f1f1f1", primary_hover="#d9d9d9", primary_text="#0f0f0f", primary_disabled="#3f3f3f",
    primary_disabled_text="#8a8a8a", progress="#ff0033", tooltip="#3a3a3a", tooltip_text="#f1f1f1",
    ok="#5fd38d", warning="#f0b429", error="#ff6b6b", brand="#f29a2e", toolbar="#0f0f0f", radius=12, button_radius=16,
    failure="#e57373")

THEMES = {theme.name: theme for theme in (LIGHT, DARK)}

def style_sheet(t: Theme) -> str:
    return f"""
QMainWindow, QWidget#SidePanel, QScrollArea#SideScroll, QStatusBar {{ background: {t.window}; }}
QScrollArea#SideScroll, QScrollArea#TheoryScroll {{ border: none; }}
QFrame#StepBlock {{ background: {t.surface}; border: 1px solid {t.border}; border-radius: {t.radius}px; }}
QWidget#StepTitleBar {{ background: {t.bar_locked}; border-top-left-radius: {t.radius - 1}px; border-top-right-radius: {t.radius - 1}px; }}
QWidget#StepTitleBar[state="current"] {{ background: {t.bar_current}; }}
QWidget#StepTitleBar[state="done"] {{ background: {t.bar_done}; }}
QWidget#StepTitleBar QLabel {{ color: {t.bar_text}; }}
QWidget#StepTitleBar[state="locked"] QLabel {{ color: {t.bar_locked_text}; }}
QLabel#StepTitle {{ font-size: 10pt; font-weight: 600; }}
QWidget#EquationRow {{ border-left: 3px solid transparent; border-radius: 3px; }}
QWidget#EquationRow[highlighted="true"] {{ background: {t.highlight}; border-left: 3px solid {t.accent}; }}
QLabel#EquationNumber {{ color: {t.accent}; }}
QToolButton#HelpMark {{ color: {t.muted}; background: {t.raised}; border: 1px solid {t.border}; border-radius: 8px;
                        font-size: 7pt; font-weight: 700; min-width: 16px; max-width: 16px; min-height: 16px; max-height: 16px; }}
QToolButton#HelpMark:hover {{ color: {t.accent}; border-color: {t.accent}; }}
QToolButton#HelpMark[open="true"] {{ color: {t.on_accent}; background: {t.accent}; border-color: {t.accent}; }}
QLabel#Value {{ color: {t.text}; }}
QLabel#Muted, QLabel#TheorySummary {{ color: {t.muted}; }}
QLabel#TableHeader {{ color: {t.muted}; font-weight: 600; border-bottom: 1px solid {t.border}; }}
QWidget#ViewTitleBar {{ background: {t.surface if t is LIGHT else t.window}; border-bottom: 1px solid {t.border}; }}
QLabel#ViewTitle {{ color: {t.heading}; font-size: 11pt; font-weight: 600; }}
QLabel#ViewSubtitle {{ color: {t.muted}; }}
QFrame#TheoryPanel, QWidget#TheoryBody {{ background: {t.surface}; }}
QFrame#TheoryPanel {{ border-left: 1px solid {t.border}; }}
QLabel#TheoryChip {{ color: {t.muted}; background: {t.raised}; border: 1px solid {t.border}; border-radius: 9px; padding: 1px 8px; font-size: 8pt; }}
QLabel#TheoryTitle {{ color: {t.text}; font-size: 11pt; font-weight: 600; }}
QLabel#StepNumber {{ color: {t.accent}; font-weight: 700; }}
QLabel#StepHeading {{ color: {t.text}; font-weight: 600; }}
QLabel#CodeName {{ color: {t.accent}; font-family: Consolas; }}
QPlainTextEdit#CodeSource {{ background: {t.raised}; color: {t.text}; border: 1px solid {t.border}; border-radius: {t.radius}px;
                             font-family: Consolas; font-size: 8.5pt; }}
QToolButton#CloseTheory {{ border: none; color: {t.muted}; font-size: 11pt; }}
QToolButton#CloseTheory:hover {{ color: {t.text}; }}
QPushButton {{ padding: 5px 12px; color: {t.text}; border: 1px solid {t.border}; border-radius: {t.button_radius}px; background: {t.raised}; }}
QPushButton:hover {{ background: {t.highlight}; }}
QPushButton:disabled {{ color: {t.disabled}; background: {t.window}; }}
QPushButton#Accent {{ background: {t.primary}; color: {t.primary_text}; border: none; font-weight: 600; padding: 7px 12px; }}
QPushButton#Accent:hover {{ background: {t.primary_hover}; }}
QPushButton#Accent:disabled {{ background: {t.primary_disabled}; color: {t.primary_disabled_text}; }}
QPushButton#LogToggle, QPushButton#ThemeToggle {{ border: none; background: transparent; color: {t.muted}; padding: 1px 10px; }}
QPushButton#LogToggle:checked, QPushButton#ThemeToggle:checked {{ color: {t.accent}; font-weight: 600; }}
QProgressBar {{ border: none; border-radius: 2px; background: {t.border}; max-height: 4px; }}
QProgressBar::chunk {{ background: {t.progress}; border-radius: 2px; }}
QPlainTextEdit {{ background: {t.surface}; color: {t.text}; border: none; border-top: 1px solid {t.border}; font-family: Consolas; font-size: 9pt; }}
QToolTip {{ background: {t.tooltip}; color: {t.tooltip_text}; border: none; padding: 6px; }}
QSplitter::handle {{ background: {t.border}; }}
QToolBar#ModeBar {{ background: {t.toolbar}; border: none; border-bottom: 1px solid {t.border}; spacing: 6px; padding: 4px 8px; }}
QToolBar#ModeBar QToolButton {{ color: {t.text}; padding: 3px 10px; border: 1px solid {t.border}; border-radius: {t.button_radius}px; }}
QToolBar#ModeBar QToolButton:hover {{ background: {t.highlight}; }}
QToolBar#ModeBar QToolButton:checked {{ background: {t.bar_current}; color: {t.bar_text}; border-color: {t.bar_current}; font-weight: 600; }}
QToolBar#ModeBar QToolButton#ExperimentalSwitch:checked {{ background: {t.brand}; color: #ffffff; border-color: {t.brand}; }}
QToolButton#NoteBadge {{ border: none; border-radius: 10px; min-width: 20px; max-width: 20px; min-height: 20px; max-height: 20px; }}
QToolButton#NoteBadge[kind="verified"] {{ background: {t.ok}; }}
QToolButton#NoteBadge[kind="known_difference"] {{ background: {t.brand}; }}
QToolButton#NoteBadge[kind="expected_failure"] {{ background: {t.failure}; }}
QLabel#Warning {{ color: {t.warning}; }}
QToolBar#ModeBar QToolButton#ChapterButton:disabled {{ color: {t.disabled}; border-color: {t.border}; }}
QTableWidget#BookTable {{ background: {t.surface}; color: {t.text}; border: none; border-top: 1px solid {t.border};
                          gridline-color: {t.border}; font-family: "Cambria Math", "Times New Roman"; font-size: 10pt; }}
QTableWidget#BookTable::item:selected {{ background: {t.highlight}; color: {t.text}; }}
QHeaderView::section {{ background: {t.surface}; color: {t.muted}; border: none; border-bottom: 1px solid {t.text}; padding: 2px 6px; }}
QWidget#Stepper {{ background: {t.window}; border-top: 1px solid {t.border}; }}
QToolButton#StepperButton {{ color: {t.text}; background: {t.raised}; border: 1px solid {t.border}; border-radius: {t.button_radius}px; padding: 1px 8px; }}
QToolButton#StepperButton:disabled {{ color: {t.disabled}; }}
QLabel#StepperPosition {{ color: {t.muted}; }}
QWidget#CoreView, QWidget#CoreBody {{ background: {t.surface}; }}
QLabel#CoreTitle {{ color: {t.heading}; font-size: 14pt; font-weight: 600; }}
QLabel#CoreItemTitle {{ color: {t.text}; font-size: 10.5pt; font-weight: 600; }}
QLabel#CoreBridge {{ color: {t.muted}; font-style: italic; }}
QLabel#CaseLink {{ color: {t.accent}; }}
QLabel#Check[ok="true"] {{ color: {t.ok}; font-weight: 700; }}
QLabel#Check[ok="false"] {{ color: {t.error}; font-weight: 700; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {t.border}; }}
QTabBar::tab {{ color: {t.muted}; background: {t.window}; padding: 4px 12px; border: 1px solid {t.border}; border-bottom: none; }}
QTabBar::tab:selected {{ color: {t.text}; background: {t.surface}; font-weight: 600; }}
"""

def palette(t: Theme) -> QPalette:
    """Explicit colors for every role, so Windows' own light/dark mode never mixes in."""
    result = QPalette()
    colors = {
        QPalette.Window: t.window, QPalette.WindowText: t.text,
        QPalette.Base: t.raised, QPalette.AlternateBase: t.highlight, QPalette.Text: t.text,
        QPalette.Button: t.raised, QPalette.ButtonText: t.text,
        QPalette.ToolTipBase: t.tooltip, QPalette.ToolTipText: t.tooltip_text, QPalette.PlaceholderText: t.muted,
        QPalette.Highlight: t.accent, QPalette.HighlightedText: t.on_accent, QPalette.Link: t.accent,
    }
    for role, color in colors.items():
        result.setColor(role, QColor(color))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        result.setColor(QPalette.Disabled, role, QColor(t.disabled))
    return result

def apply_style(app: QApplication, theme: Theme = LIGHT) -> None:
    app.setStyle("Fusion")
    app.setPalette(palette(theme))
    app.setFont(QFont("Segoe UI", 9))
    app.setStyleSheet(style_sheet(theme))

def system_theme_name() -> str:
    """ "dark" when Windows is in dark mode (used on the first run), otherwise "light"."""
    hints = QGuiApplication.styleHints()
    return "dark" if hints is not None and hints.colorScheme() == Qt.ColorScheme.Dark else "light"

def window_icon() -> QIcon:
    """The application icon: a curve crossing the axis at its root, marked in the brand orange."""
    return QIcon(str(APP_ICON_PATH))

def svg_renderer(name: str, color: str) -> QSvgRenderer:
    path = ICON_DIR / f"{name}.svg"
    svg = path.read_text(encoding="utf-8").replace("currentColor", color)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not renderer.isValid():
        raise ValueError(f"{path.name} is not a valid SVG.")
    return renderer

def icon_pixmap(name: str, color: str, size: int, badge: str | None = None, badge_color: str | None = None) -> QPixmap:
    # SVGs read before painting: an error raised while a QPainter is active on the pixmap crashes Qt
    renderer = svg_renderer(name, color)
    badge_renderer = svg_renderer(badge, badge_color or color) if badge is not None else None
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size, size))
    if badge_renderer is not None:  # a small second icon at the lower right (the dot of an experimental mode)
        badge_renderer.render(painter, QRectF(0.45 * size, 0.45 * size, 0.55 * size, 0.55 * size))
    painter.end()
    return pixmap

@cache
def icon(name: str, color: str, on_color: str | None = None, badge: str | None = None, badge_color: str | None = None) -> QIcon:
    """A line icon of assets/icons in a color of the theme, at 16 and 32 px. on_color: its color when checked
    (a mode button on the slate background); badge: a small second icon at the lower right, in badge_color."""
    result = QIcon()
    for size in ICON_SIZES:
        result.addPixmap(icon_pixmap(name, color, size, badge, badge_color), QIcon.Normal, QIcon.Off)
        if on_color is not None:
            result.addPixmap(icon_pixmap(name, on_color, size, badge, badge_color), QIcon.Normal, QIcon.On)
    return result

def mpl_colors(t: Theme) -> dict:
    """Colours of the matplotlib figures in this theme (keys of figures.DEFAULT_COLORS)."""
    series = ("#1f5fbf", "#c0392b", "#2e7d4f", "#e08a1e", "#7b4fa0", "#5f6874") if t is LIGHT else              ("#3ea6ff", "#ff6b6b", "#5fd38d", "#f29a2e", "#c39bd3", "#aaaaaa")
    return {"background": t.surface, "ink": t.text, "muted": t.muted, "grid": t.border, "curve": series[0],
            "accent": t.accent, "highlight": series[1], "past": t.disabled, "series": series}
