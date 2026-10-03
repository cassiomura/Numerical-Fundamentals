# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: style.py
# ==============================================================================
"""
Look of the main window: Qt "Fusion" style, a palette and a style sheet built
from the Theme. Every colour is defined here once, including the colours of the
matplotlib figures (mpl_colors, from palette.py) and the Python code
(CODE_COLORS). One dark look only, after 3Blue1Brown's videos and the colours of
manim, its animation library: a near-black screen, blue for the function or the
main object, yellow for what is being computed now, teal for the solution, red
for an error, gold for a step. Headings use Bahnschrift; equations stay in
Computer Modern, the textbook face. Sections are marked by a heading over a
rule, not by filled bars. Icons are SVG files in assets/, recolored by icon().
"""
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from numerical_fundamentals import palette as manim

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
    prose: str               # paragraphs of explanation: a softer white for long reading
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

THEME = Theme(                                         # the 3Blue1Brown screen
    name="manim", window="#161616", surface=manim.BACKGROUND, raised="#262626", border="#333333",
    text=manim.WHITE, prose="#dcdcdc", muted="#9a9a9a", disabled="#5e5e5e", heading="#ffffff",
    accent=manim.BLUE, on_accent="#111111", highlight="#21343a",
    bar_current="#3a3a3a", bar_done="#2e2e2e", bar_locked="#1a1a1a", bar_text=manim.WHITE, bar_locked_text="#717171",
    primary=manim.BLUE, primary_hover="#7fd3e6", primary_text="#111111", primary_disabled="#333333",
    primary_disabled_text="#7a7a7a", progress=manim.BLUE, tooltip="#2a2a2a", tooltip_text=manim.WHITE,
    ok=manim.TEAL, warning=manim.GOLD, error=manim.RED, brand=manim.GOLD, toolbar="#161616", radius=6,
    button_radius=6, failure=manim.MAROON)

CODE_COLORS = {"background": "#1E1E1E", "default": "#D4D4D4", "keyword": "#569CD6", "control": "#C586C0",
               "function": "#DCDCAA", "class": "#4EC9B0", "variable": "#9CDCFE", "number": "#B5CEA8",
               "string": "#CE9178", "comment": "#6A9955", "line": "#2a3a40"}   # VS Code's Dark+ (Pylance's semantic colours)

HEADING_FONT = "Bahnschrift"          # DIN 1451 technical lettering (Windows 10 and later); Qt falls back if missing
NUMBER_FONT = "Cambria"               # the digits of results and book tables
PROSE_FONT = "Cambria"                # the explanations: a serif made for reading on screen, beside Computer Modern

def style_sheet(t: Theme) -> str:
    return f"""
QMainWindow, QStatusBar {{ background: {t.window}; }}
QScrollArea#TheoryScroll, QScrollArea#TopicScroll, QScrollArea#ResultScroll {{ border: none; }}
QListWidget#TopicList {{ background: {t.window}; border: none; border-right: 1px solid {t.border}; padding: 6px 0px;
                         font-size: 10pt; outline: 0; }}
QListWidget#TopicList::item {{ color: {t.text}; padding: 5px 12px; border-left: 3px solid transparent; }}
QListWidget#TopicList::item:hover {{ background: {t.highlight}; }}
QListWidget#TopicList::item:selected {{ background: {t.highlight}; color: {t.accent}; border-left: 3px solid {t.accent}; }}
QListWidget#TopicList::item:disabled {{ color: {t.muted}; }}
QWidget#TopicBody, QScrollArea#TopicScroll, QWidget#ResultBody, QScrollArea#ResultScroll {{ background: {t.surface}; }}
QWidget#SectionHeading {{ background: transparent; border-bottom: 2px solid {t.bar_current}; }}
QLabel#SectionTitle {{ color: {t.bar_text}; font-family: "{HEADING_FONT}"; font-size: 12pt; font-weight: 600; }}
QLabel#TopicPrinciple, QLabel#CoreText, QLabel#Prose, QLabel#TheorySummary, QLabel#CodePart {{ color: {t.prose}; font-family: "{PROSE_FONT}"; font-size: 12pt; }}
QLabel#Planned {{ color: {t.warning}; }}
QLabel#Placeholder {{ color: {t.muted}; font-size: 10pt; }}
QToolButton#CodeButton {{ color: {t.accent}; background: {t.raised}; border: 1px solid {t.border}; border-radius: {t.button_radius}px;
                          padding: 2px 10px; font-family: Consolas; }}
QToolButton#CodeButton:hover, QToolButton#CodeButton[open="true"] {{ color: {t.on_accent}; background: {t.accent}; border-color: {t.accent}; }}
QLabel#CodePart {{ font-size: 11pt; padding: 6px 6px; border-left: 3px solid transparent; border-bottom: 1px solid {t.border}; }}
QLabel#CodePart:hover, QLabel#CodePart[current="true"] {{ background: {t.highlight}; border-left: 3px solid {t.accent}; }}
QLabel#Digits {{ font-family: "{NUMBER_FONT}"; font-size: 13pt; }}
QWidget#EquationRow {{ border-left: 3px solid transparent; border-radius: 3px; }}
QWidget#EquationRow[highlighted="true"] {{ background: {t.highlight}; border-left: 3px solid {t.accent}; }}
QLabel#EquationNumber {{ color: {t.muted}; font-family: "{PROSE_FONT}"; font-size: 11pt; }}
QToolButton#HelpMark {{ color: {t.muted}; background: {t.raised}; border: 1px solid {t.border}; border-radius: 8px;
                        font-size: 7pt; font-weight: 700; min-width: 16px; max-width: 16px; min-height: 16px; max-height: 16px; }}
QToolButton#HelpMark:hover {{ color: {t.accent}; border-color: {t.accent}; }}
QToolButton#HelpMark[open="true"] {{ color: {t.on_accent}; background: {t.accent}; border-color: {t.accent}; }}
QLabel#Value {{ color: {t.text}; }}
QLabel#Muted {{ color: {t.muted}; }}
QLabel#TableHeader {{ color: {t.muted}; font-weight: 600; border-bottom: 1px solid {t.border}; }}
QWidget#ViewTitleBar {{ background: {t.window}; border-bottom: 1px solid {t.border}; }}
QLabel#ViewTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 12pt; font-weight: 600; }}
QLabel#ViewSubtitle {{ color: {t.muted}; }}
QFrame#TheoryPanel, QWidget#TheoryBody {{ background: {t.surface}; }}
QFrame#TheoryPanel {{ border-left: 1px solid {t.border}; }}
QLabel#TheoryChip {{ color: {t.muted}; background: {t.raised}; border: 1px solid {t.border}; border-radius: 9px; padding: 1px 8px; font-size: 8pt; }}
QLabel#TheoryTitle {{ color: {t.text}; font-family: "{HEADING_FONT}"; font-size: 12pt; font-weight: 600; }}
QLabel#StepNumber {{ color: {t.accent}; font-weight: 700; }}
QLabel#StepHeading {{ color: {t.text}; font-weight: 600; }}
QLabel#CodeName {{ color: {t.accent}; font-family: Consolas; }}
QPlainTextEdit#CodeSource {{ background: {CODE_COLORS["background"]}; color: {CODE_COLORS["default"]}; border: 1px solid {t.border}; border-radius: {t.radius}px;
                             font-family: Consolas; font-size: 10pt; }}
QToolButton#CloseTheory {{ border: none; color: {t.muted}; font-size: 11pt; }}
QToolButton#CloseTheory:hover {{ color: {t.text}; }}
QPushButton {{ padding: 5px 12px; color: {t.text}; border: 1px solid {t.border}; border-radius: {t.button_radius}px; background: {t.raised}; }}
QPushButton:hover {{ background: {t.highlight}; }}
QPushButton:disabled {{ color: {t.disabled}; background: {t.window}; }}
QPushButton#Accent {{ background: {t.primary}; color: {t.primary_text}; border: none; font-weight: 600; padding: 7px 12px; }}
QPushButton#Accent:hover {{ background: {t.primary_hover}; }}
QPushButton#Accent:disabled {{ background: {t.primary_disabled}; color: {t.primary_disabled_text}; }}
QPushButton#LogToggle {{ border: none; background: transparent; color: {t.muted}; padding: 1px 10px; }}
QPushButton#LogToggle:checked {{ color: {t.accent}; font-weight: 600; }}
QProgressBar {{ border: none; border-radius: 2px; background: {t.border}; max-height: 4px; }}
QProgressBar::chunk {{ background: {t.progress}; border-radius: 2px; }}
QPlainTextEdit {{ background: {t.surface}; color: {t.text}; border: none; border-top: 1px solid {t.border}; font-family: Consolas; font-size: 9pt; }}
QToolTip {{ background: {t.tooltip}; color: {t.tooltip_text}; border: none; padding: 6px; }}
QSplitter::handle {{ background: {t.border}; }}
QToolBar#ModeBar {{ background: {t.toolbar}; border: none; border-bottom: 1px solid {t.border}; spacing: 6px; padding: 4px 8px; }}
QToolBar#ModeBar QToolButton {{ color: {t.muted}; padding: 4px 10px 3px 10px; border: none; border-bottom: 2px solid transparent;
                                font-family: "{HEADING_FONT}"; font-size: 10pt; }}
QToolBar#ModeBar QToolButton:hover {{ color: {t.text}; background: {t.highlight}; }}
QToolBar#ModeBar QToolButton:checked {{ color: {t.accent}; border-bottom-color: {t.accent}; font-weight: 600; }}
QToolBar#ModeBar QToolButton#ExperimentalSwitch:checked {{ background: {t.brand}; color: #ffffff; border-color: {t.brand}; }}
QToolButton#NoteBadge {{ border: none; border-radius: 10px; min-width: 20px; max-width: 20px; min-height: 20px; max-height: 20px; }}
QToolButton#NoteBadge[kind="verified"] {{ background: {t.ok}; }}
QToolButton#NoteBadge[kind="known_difference"] {{ background: {t.brand}; }}
QToolButton#NoteBadge[kind="expected_failure"] {{ background: {t.failure}; }}
QLabel#Warning {{ color: {t.warning}; }}
QToolBar#ModeBar QToolButton#ChapterButton:disabled {{ color: {t.disabled}; }}
QTableWidget#BookTable {{ background: {t.surface}; color: {t.text}; border: none; border-top: 1px solid {t.border};
                          gridline-color: {t.border}; font-family: "{NUMBER_FONT}", "Times New Roman"; font-size: 10pt; }}
QTableWidget#BookTable::item:selected {{ background: {t.highlight}; color: {t.text}; }}
QHeaderView::section {{ background: {t.surface}; color: {t.muted}; border: none; border-bottom: 1px solid {t.text}; padding: 2px 6px; }}
QWidget#Stepper {{ background: {t.window}; border-top: 1px solid {t.border}; }}
QToolButton#StepperButton {{ color: {t.text}; background: {t.raised}; border: 1px solid {t.border}; border-radius: {t.button_radius}px; padding: 1px 8px; }}
QToolButton#StepperButton:disabled {{ color: {t.disabled}; }}
QLabel#StepperPosition {{ color: {t.muted}; }}
QWidget#CoreView, QWidget#CoreBody {{ background: {t.surface}; }}
QLabel#CoreTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 20pt; font-weight: 300; }}
QLabel#CoreItemTitle {{ color: {t.text}; font-family: "{HEADING_FONT}"; font-size: 12pt; font-weight: 600; }}
QLabel#CoreOverline {{ color: {t.accent}; font-family: "{HEADING_FONT}"; font-size: 10pt; }}
QLabel#CoreGoal {{ color: {t.heading}; font-family: "{PROSE_FONT}"; font-size: 12pt; font-style: italic; }}
QLabel#CoreHeadline {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 15pt; font-weight: 600; }}
QFrame#CoreRule {{ color: {t.border}; background: {t.border}; max-height: 1px; border: none; }}
QFrame#CoreAside {{ border: none; border-left: 3px solid {t.accent}; }}
QFrame#CoreAside[kind="bridge"] {{ border-left-color: {t.warning}; }}
QFrame#CoreAside[kind="note"] {{ border-left-color: {t.text}; }}
QLabel#CaseLink {{ color: {t.accent}; }}
QWidget#Explorer {{ background: {t.surface}; }}
QWidget#ExplorerSide {{ background: {t.surface}; border-left: 1px solid {t.border}; }}
QLabel#ReadoutTitle {{ color: {t.muted}; font-family: "{HEADING_FONT}"; font-size: 10pt; padding-top: 8px; }}
QLabel#ReadoutValue {{ font-family: "{NUMBER_FONT}"; font-size: 19pt; }}
QLabel#ReadoutValue[kind="exact"] {{ color: {t.heading}; }}
QLabel#ReadoutValue[kind="rule"] {{ color: {manim.TEAL}; }}
QLabel#ReadoutValue[kind="error"] {{ color: {manim.RED}; font-size: 15pt; }}
QLabel#ReadoutValue[kind="plain"] {{ color: {t.text}; font-size: 13pt; }}
QLabel#ReadoutValue[kind="chosen"] {{ color: {manim.YELLOW}; }}
QPushButton#ExplorerChoice {{ border: 1px solid {t.border}; border-radius: 4px; background: transparent; color: {t.muted}; padding: 3px 10px; }}
QPushButton#ExplorerChoice:checked {{ color: {manim.YELLOW}; border-color: {manim.YELLOW}; }}
QPushButton#ExplorerChoice:hover {{ color: {t.text}; }}
QScrollArea#ExplorerScroll, QScrollArea#ExplorerScroll > QWidget > QWidget {{ background: {t.surface}; border: none; }}
QLabel#ReadoutNote {{ color: {t.prose}; font-family: "{PROSE_FONT}"; font-size: 11pt; }}
QLabel#ExplorerCount {{ color: {t.text}; font-family: "{NUMBER_FONT}"; font-size: 13pt; min-width: 150px; }}
QSlider#ExplorerSlider::groove:horizontal {{ height: 4px; background: {t.border}; border-radius: 2px; }}
QSlider#ExplorerSlider::sub-page:horizontal {{ background: {manim.TEAL}; border-radius: 2px; }}
QSlider#ExplorerSlider::handle:horizontal {{ background: {manim.WHITE}; width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; }}
QSlider#ExplorerSlider::handle:horizontal:hover {{ background: {manim.YELLOW}; }}
QLabel#Check[ok="true"] {{ color: {t.ok}; font-weight: 700; }}
QLabel#Check[ok="false"] {{ color: {t.error}; font-weight: 700; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {t.border}; }}
QTabBar::tab {{ color: {t.muted}; background: transparent; padding: 4px 12px; border: none; border-bottom: 2px solid transparent;
                font-family: "{HEADING_FONT}"; font-size: 10pt; }}
QTabBar::tab:selected {{ color: {t.accent}; border-bottom-color: {t.accent}; font-weight: 600; }}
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

def apply_style(app: QApplication, theme: Theme = THEME) -> None:
    app.setStyle("Fusion")
    app.setPalette(palette(theme))
    app.setFont(QFont("Segoe UI", 9))
    app.setStyleSheet(style_sheet(theme))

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

def mpl_colors(t: Theme = THEME) -> dict:
    """Colours of the matplotlib figures (keys of figures.DEFAULT_COLORS): manim's, on its screen."""
    series = (manim.BLUE, manim.YELLOW, manim.TEAL, manim.GOLD, manim.PURPLE, manim.RED)
    return {"background": t.surface, "ink": t.text, "muted": manim.GREY, "grid": manim.GRID, "grid_minor": manim.GRID,
            "curve": manim.BLUE, "accent": manim.TEAL, "highlight": manim.YELLOW, "past": "#6A6A6A",
            "series": series, "heading_font": "cmr10"}
