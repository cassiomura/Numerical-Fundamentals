# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: style.py
# ==============================================================================
"""
Look of the main window: a style sheet built from the Theme, applied on the window
itself (the application keeps the product's base style, cae_fundamentals/shell/base_style.py).
Every colour is defined here once, including the colours of the Python code (CODE_COLORS;
the figures take theirs from palette.py). One dark look: the LAB's slate and cyan
(cae_fundamentals/theme.py), the hues of manim as discreet extra colours, thin
borders, generous spacing. Interface text and headings use the system face (Segoe
UI); long explanations a reading serif (Cambria); equations stay in Computer
Modern, the textbook face. Icons are SVG files in assets/, recolored by icon().
"""
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from cae_fundamentals import theme as lab
from cae_fundamentals.shell.base_style import apply_base_style
from numerical_fundamentals import palette as manim

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
APP_ICON_PATH = ASSETS_DIR / "app_icon.svg"         # a curve crossing the axis at its root
ICON_DIR = ASSETS_DIR / "icons"                     # 16x16 line icons drawn with currentColor
ICON_SIZES = (16, 32)                               # 32 px keeps them sharp on scaled screens (150%, 200%)

@dataclass(frozen=True)
class Theme:
    window: str              # the chapter bar and the chapter's column
    surface: str             # the pages and the code panel
    raised: str              # buttons, chips, a row of the column under the pointer
    border: str              # separators
    text: str                # text and equations
    prose: str               # paragraphs of explanation: a softer white for long reading
    muted: str               # labels, secondary text
    disabled: str
    heading: str             # titles
    accent: str              # where the window is, links, the main command of a laboratory
    accent_hover: str        # a link or a main command under the pointer
    on_accent: str           # text on the accent colour
    highlight: str           # the page chosen in the column, the lines of the part of the code under the mouse
    tooltip: str
    tooltip_text: str
    ok: str
    warning: str
    error: str
    radius: int              # blocks and panels
    button_radius: int
    card: str = manim.CARD   # a raised card: the laboratories, the fundamentals cards

THEME = Theme(                                         # the LAB's colours (cae_fundamentals/theme.py)
    window=lab.DEEP, surface=manim.BACKGROUND, raised=lab.RAISED, border=lab.BORDER,
    text=lab.TEXT, prose=lab.PROSE, muted=lab.SECONDARY, disabled=lab.DISABLED, heading=lab.TEXT,
    accent=lab.ACCENT, accent_hover=lab.ACCENT_HOVER, on_accent=lab.ON_ACCENT, highlight=lab.SELECTED,
    tooltip=lab.RAISED, tooltip_text=lab.TEXT, ok=manim.TEAL, warning=manim.GOLD, error=manim.RED, radius=8,
    button_radius=6)

CODE_COLORS = {"background": "#1E1E1E", "default": "#D4D4D4", "keyword": "#569CD6", "control": "#C586C0",
               "function": "#DCDCAA", "class": "#4EC9B0", "variable": "#9CDCFE", "number": "#B5CEA8",
               "string": "#CE9178", "comment": "#6A9955", "line": "#2a3a40"}   # VS Code's Dark+ (Pylance's semantic colours)

HEADING_FONT = "Segoe UI"             # the system face of Windows: headings by weight and size, not by another face
NUMBER_FONT = "Cambria"               # the digits of the results
PROSE_FONT = "Cambria"                # the explanations: a serif made for reading on screen, beside Computer Modern

def style_sheet(t: Theme) -> str:
    return f"""
QMainWindow {{ background: {t.window}; }}
QScrollArea#CodeScroll {{ border: none; }}
QListWidget#TopicList {{ background: {t.window}; border: none; border-right: 1px solid {t.border}; padding: 4px 0px; outline: 0; }}
QLabel#CodePart {{ color: {t.prose}; font-family: "{PROSE_FONT}"; font-size: 11pt; padding: 6px 6px;
                  border-left: 3px solid transparent; border-bottom: 1px solid {t.border}; }}
QLabel#CodePart:hover, QLabel#CodePart[current="true"] {{ background: {t.highlight}; border-left: 3px solid {t.accent}; }}
QLabel#Muted {{ color: {t.muted}; }}
QFrame#CodePanel, QWidget#CodeBody {{ background: {t.surface}; }}
QFrame#CodePanel {{ border-left: 1px solid {t.border}; }}
QLabel#CodeChip {{ color: {t.muted}; background: {t.raised}; border: 1px solid {t.border}; border-radius: 9px; padding: 1px 8px; font-size: 8pt; }}
QLabel#CodeTitle {{ color: {t.text}; font-family: "{HEADING_FONT}"; font-size: 12pt; font-weight: 600; }}
QLabel#PartsHeading {{ color: {t.text}; font-weight: 600; }}
QPlainTextEdit#CodeSource {{ background: {CODE_COLORS["background"]}; color: {CODE_COLORS["default"]}; border: 1px solid {t.border}; border-radius: {t.radius}px;
                             font-family: Consolas; font-size: 10pt; }}
QToolButton#CloseCode {{ border: none; color: {t.muted}; font-size: 11pt; }}
QToolButton#CloseCode:hover {{ color: {t.text}; }}
QPushButton {{ padding: 5px 12px; color: {t.text}; border: 1px solid {t.border}; border-radius: {t.button_radius}px; background: {t.raised}; }}
QPushButton:hover {{ background: {t.highlight}; }}
QPushButton:disabled {{ color: {t.disabled}; background: {t.window}; }}
QPlainTextEdit {{ background: {t.surface}; color: {t.text}; border: none; border-top: 1px solid {t.border}; font-family: Consolas; font-size: 9pt; }}
QToolTip {{ background: {t.tooltip}; color: {t.tooltip_text}; border: none; padding: 6px; }}
QSplitter::handle {{ background: {t.border}; }}
QToolBar#ModeBar {{ background: {t.window}; border: none; border-bottom: 1px solid {t.border}; spacing: 6px; padding: 4px 8px; }}
QToolBar#ModeBar QToolButton {{ color: {t.muted}; padding: 4px 10px 3px 10px; border: none; border-bottom: 2px solid transparent;
                                font-family: "{HEADING_FONT}"; font-size: 10pt; }}
QToolBar#ModeBar QToolButton:hover {{ color: {t.text}; background: {t.highlight}; }}
QToolBar#ModeBar QToolButton:checked {{ color: {t.accent}; border-bottom-color: {t.accent}; font-weight: 600; }}
""" + pages_sheet(t)

def pages_sheet(t: Theme) -> str:
    """The pages of a chapter (gui/page_views.py) and their laboratories (gui/lab_views.py)."""
    return f"""
QScrollArea#PageScroll, QWidget#PageBody {{ background: {t.surface}; border: none; }}
QLabel#PageOverline {{ color: {t.accent}; font-family: "{HEADING_FONT}"; font-size: 9pt; font-weight: 600; }}
QLabel#PageTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 26pt; font-weight: 700; }}
QLabel#PageLead {{ color: {t.muted}; font-family: "{HEADING_FONT}"; font-size: 12pt; }}
QLabel#PageProse {{ color: {t.prose}; font-family: "{PROSE_FONT}"; font-size: 12pt; }}
QLabel#SectionLabel {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 13pt; font-weight: 700; }}
QLabel#SectionStep {{ color: {t.accent}; font-family: "{HEADING_FONT}"; font-size: 8.5pt; font-weight: 600; }}
QLabel#SectionHeadline {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 16pt; font-weight: 700; }}
QFrame#LabCard {{ background: {t.card}; border: none; border-radius: 16px; }}
QFrame#LabCard QWidget#LabView, QFrame#LabCard QWidget#LabControl, QFrame#LabCard QLabel {{ background: transparent; border: none; }}
QLabel#LabTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 14pt; font-weight: 700; }}
QLabel#LabControlLabel {{ color: {t.muted}; font-size: 9.5pt; }}
QLabel#LabControlEnd {{ color: {t.muted}; font-size: 9pt; }}
QLabel#LabValue {{ color: {t.text}; font-family: "{NUMBER_FONT}"; font-size: 11pt; min-width: 48px; }}
QSlider#LabSlider {{ min-height: 20px; }}
QSlider#LabSlider::groove:horizontal {{ height: 4px; background: {t.border}; border: none; border-radius: 2px; }}
QSlider#LabSlider::sub-page:horizontal {{ height: 4px; background: {t.accent}; border-radius: 2px; }}
QSlider#LabSlider::add-page:horizontal {{ height: 4px; background: {t.border}; border-radius: 2px; }}
QSlider#LabSlider::handle:horizontal {{ background: {t.heading}; width: 14px; height: 14px; margin: -5px 0px; border-radius: 7px; }}
QSlider#LabSlider::handle:horizontal:hover {{ background: {t.accent}; }}
QSlider#LabScrub {{ min-height: 30px; }}
QSlider#LabScrub::groove:horizontal {{ height: 8px; background: {manim.TRACK}; border: none; border-radius: 4px; }}
QSlider#LabScrub::sub-page:horizontal {{ height: 8px; background: {t.accent}; border-radius: 4px; }}
QSlider#LabScrub::add-page:horizontal {{ height: 8px; background: {manim.TRACK}; border-radius: 4px; }}
QSlider#LabScrub::handle:horizontal {{ background: {t.heading}; width: 22px; height: 22px; margin: -8px 0px; border-radius: 11px;
                                       border: 2px solid {t.accent}; }}
QSlider#LabScrub::handle:horizontal:hover {{ background: {t.accent}; }}
QLabel#LabScrubLabel {{ color: {t.prose}; font-size: 11.5pt; font-weight: 600; }}
QSlider#LabSliderQuiet {{ min-height: 16px; }}
QSlider#LabSliderQuiet::groove:horizontal {{ height: 2px; background: {t.border}; border: none; border-radius: 1px; }}
QSlider#LabSliderQuiet::sub-page:horizontal {{ height: 2px; background: {t.muted}; border-radius: 1px; }}
QSlider#LabSliderQuiet::add-page:horizontal {{ height: 2px; background: {t.border}; border-radius: 1px; }}
QSlider#LabSliderQuiet::handle:horizontal {{ background: {t.muted}; width: 9px; height: 9px; margin: -4px 0px; border-radius: 4px; }}
QSlider#LabSliderQuiet::handle:horizontal:hover {{ background: {t.accent}; }}
QLabel#LabValueQuiet {{ color: {t.muted}; font-family: "{NUMBER_FONT}"; font-size: 9.5pt; min-width: 44px; }}
QWidget#Segmented {{ background: transparent; }}
QPushButton#Segment {{ padding: 4px 13px; color: {t.prose}; background: transparent; border: none; border-radius: 7px;
                       font-size: 9.5pt; }}
QPushButton#Segment:hover {{ color: {t.heading}; }}
QPushButton#Segment:pressed {{ background: {manim.PRESSED}; }}
QPushButton#Segment:checked {{ color: {t.heading}; }}
QPushButton#Segment:focus {{ color: {t.accent}; }}
QPushButton#Quiet:focus, QPushButton#PlotAction:focus, QPushButton#ToolChip:focus {{ border: 1px solid {t.accent}; }}
QPushButton#PrimaryAction {{ color: {t.on_accent}; background: {t.accent}; border: 1px solid {t.accent}; border-radius: 25px;
                             padding: 10px 38px; font-size: 14pt; font-weight: 700; }}
QPushButton#PrimaryAction:hover {{ background: {t.accent_hover}; border-color: {t.accent_hover}; }}
QPushButton#PrimaryAction:pressed {{ background: {t.muted}; border-color: {t.muted}; }}
QPushButton#PrimaryAction:disabled {{ color: {t.disabled}; background: {manim.TRACK}; border-color: {manim.TRACK}; }}
QPushButton#ToolChip {{ color: {t.prose}; background: {manim.TRACK}; border: 1px solid {manim.TRACK}; border-radius: 17px;
                        padding: 6px 18px; font-size: 10.5pt; }}
QPushButton#ToolChip:hover {{ color: {t.heading}; background: {manim.HOVER}; }}
QPushButton#ToolChip:pressed {{ background: {manim.PRESSED}; }}
QPushButton#ToolChip:checked {{ color: {t.on_accent}; background: {t.accent}; border-color: {t.accent}; font-weight: 600; }}
QPushButton#ToolChip:disabled {{ color: {t.disabled}; background: transparent; }}
QCheckBox#LabCheck {{ color: {t.text}; spacing: 7px; }}
QCheckBox#LabCheck::indicator {{ width: 14px; height: 14px; border: 1px solid {t.muted}; border-radius: 3px; background: transparent; }}
QCheckBox#LabCheck::indicator:checked {{ background: {t.accent}; border-color: {t.accent}; }}
QCheckBox#LabCheck:focus {{ color: {t.accent}; }}
QPushButton#Quiet {{ color: {t.muted}; background: transparent; border: 1px solid transparent; border-radius: 12px; padding: 5px 10px; }}
QPushButton#Quiet:hover {{ color: {t.text}; background: {manim.HOVER}; }}
QPushButton#Quiet:pressed {{ background: {manim.PRESSED}; }}
QPushButton#Quiet:checked {{ color: {t.accent}; }}
QLabel#LabAlert {{ color: {t.warning}; background: {manim.ALERT_TINT}; border: none; border-radius: 11px; padding: 4px 12px; font-size: 9pt; }}
QLabel#LabAlert[kind="info"] {{ color: {t.prose}; background: {manim.TRACK}; }}
QLabel#LabTitle {{ padding: 0px; }}
QPushButton#PlotAction {{ color: {t.prose}; background: {manim.TRACK}; border: 1px solid {manim.TRACK}; border-radius: 12px;
                          padding: 4px 14px; font-size: 9.5pt; }}
QPushButton#PlotAction:hover {{ color: {t.heading}; background: {manim.HOVER}; }}
QPushButton#PlotAction:pressed {{ background: {manim.PRESSED}; }}
QPushButton#PlotAction:checked {{ color: {t.on_accent}; background: {t.accent}; border-color: {t.accent}; font-weight: 600; }}
QPushButton#PlotAction:disabled {{ color: {t.disabled}; background: transparent; }}
QFrame#LabStrip {{ border: none; border-top: 1px solid {manim.TRACK}; }}
QFrame#StripRule {{ color: transparent; background: transparent; max-width: 1px; border: none; }}
QLabel#MetricTitle {{ color: {t.muted}; font-size: 9pt; }}
QLabel#MetricValue {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 14pt; font-weight: 600; }}
QLabel#MetricValue[kind="accent"] {{ color: {t.heading}; }}
QLabel#MetricValue[kind="error"] {{ color: {t.error}; font-size: 18pt; font-weight: 700; }}
QLabel#MetricValue[kind="ok"] {{ color: {t.ok}; }}
QLabel#MetricDetail {{ color: {t.muted}; font-size: 10pt; }}
QLabel#MetricDetail[kind="error"] {{ color: {t.error}; font-size: 11pt; font-weight: 600; }}
QLabel#MetricDetail[kind="ok"] {{ color: {t.ok}; font-size: 11pt; font-weight: 600; }}
QLabel#LabTable {{ color: {t.text}; font-family: "Consolas"; font-size: 9.5pt; padding: 6px 0px 0px 0px; }}
QLabel#LabLead {{ color: {t.prose}; font-size: 12.5pt; padding: 2px 0px 0px 2px; }}
QLabel#LabTableBeside {{ color: {t.text}; font-family: "Consolas"; font-size: 9pt; padding: 18px 0px 0px 0px; }}
QToolButton#LabNoteButton {{ background: transparent; border: 1px solid transparent; border-radius: 12px; padding: 5px; }}
QToolButton#LabNoteButton:hover {{ background: {manim.HOVER}; }}
QToolButton#LabNoteButton:pressed {{ background: {manim.PRESSED}; }}
QToolButton#LabNoteButton:focus {{ border: 1px solid {t.accent}; }}
QLabel#JourneyLabel {{ color: {t.muted}; font-size: 8.5pt; font-weight: 600; padding-top: 3px; }}
QLabel#JourneyLine {{ color: {t.muted}; font-family: "{HEADING_FONT}"; font-size: 10pt; }}
QLabel#LabCaption {{ color: {t.disabled}; font-size: 8.5pt; }}
QFrame#FundamentalCard {{ background: {t.card}; border: 2px solid {t.card}; border-radius: 14px; }}
QFrame#FundamentalCard:hover {{ background: {manim.LIFT}; border-color: {manim.LIFT}; }}
QFrame#FundamentalCard:focus {{ border-color: {t.accent}; }}
QFrame#FundamentalCard QLabel {{ background: transparent; border: none; }}
QLabel#CardNumber {{ color: {t.disabled}; font-family: "{NUMBER_FONT}"; font-size: 11pt; }}
QLabel#CardTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 11.5pt; font-weight: 600; }}
QLabel#CardArrow {{ color: {t.muted}; font-size: 14pt; }}
QPushButton#LabLink {{ color: {t.accent}; background: transparent; border: 1px solid transparent; border-radius: 12px;
                       padding: 5px 10px; font-size: 10pt; }}
QPushButton#LabLink:hover {{ color: {t.accent_hover}; background: {manim.HOVER}; }}
QPushButton#LabLink:pressed {{ color: {t.muted}; }}
QPushButton#LabLink:focus {{ border: 1px solid {t.accent}; }}
QPushButton#FeaLink, QPushButton#PageNavigation, QPushButton#CodeLink {{ color: {t.accent}; background: transparent; border: none;
                                                                       padding: 4px 2px; text-align: left; font-size: 10pt; }}
QPushButton#FeaLink:hover, QPushButton#PageNavigation:hover, QPushButton#CodeLink:hover {{ color: {t.accent_hover}; }}
QPushButton#FeaLink:pressed, QPushButton#PageNavigation:pressed, QPushButton#CodeLink:pressed {{ color: {t.muted}; }}
QPushButton#FeaLink:focus, QPushButton#PageNavigation:focus, QPushButton#CodeLink:focus {{ text-decoration: underline; }}
QPushButton#CodeLink {{ font-family: Consolas; }}
QFrame#ArrivalCard {{ background: {t.card}; border: none; border-left: 3px solid {t.accent}; border-radius: 14px; }}
QFrame#ArrivalCard QLabel {{ background: transparent; }}
QLabel#ArrivalCase {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 16pt; font-weight: 700; }}
QLabel#RuleText {{ color: {t.prose}; font-size: 11pt; }}
QLabel#StudyValue {{ color: {t.text}; font-family: "Consolas"; font-size: 10pt; padding: 1px 4px; }}
QLabel#StudyValue[used="true"] {{ color: {t.on_accent}; background: {t.accent}; font-weight: 600; }}
QLabel#RuleValue {{ color: {t.text}; font-family: "Consolas"; font-size: 10pt; }}
QPushButton#CaseRow {{ color: {t.accent}; background: transparent; border: 1px solid transparent; border-radius: 10px;
                       padding: 3px 8px; text-align: left; font-size: 10.5pt; }}
QPushButton#CaseRow:hover {{ color: {t.accent_hover}; background: {manim.HOVER}; }}
QPushButton#CaseRow:focus {{ border: 1px solid {t.accent}; }}
QPushButton#CaseRow[arrival="true"] {{ color: {t.on_accent}; background: {t.accent}; font-weight: 600; }}
QFrame#PageFooter {{ border: none; border-top: 1px solid {t.border}; }}
QToolButton#Expander {{ color: {t.accent}; background: transparent; border: none; padding: 4px 0px; font-family: "{HEADING_FONT}";
                        font-size: 11pt; font-weight: 600; }}
QToolButton#Expander:hover, QToolButton#Expander:focus {{ color: {t.accent_hover}; }}
QWidget#ExpandBody {{ border-left: none; }}
QFrame#Aside {{ background: {manim.FEA_TINT}; border: none; border-radius: 12px; }}
QFrame#Aside[kind="caution"] {{ background: {manim.CAUTION_TINT}; }}
QFrame#Aside[kind="bridge"] {{ background: {manim.BRIDGE_TINT}; }}
QFrame#Aside QLabel {{ background: transparent; border: none; }}
QLabel#AsideTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 11.5pt; font-weight: 600; }}
QLabel#Bullet {{ color: {t.accent}; font-size: 12pt; }}
QLabel#ChainStep {{ color: {t.text}; background: {manim.TRACK}; border: none; border-radius: 12px; padding: 10px 12px;
                    font-family: "{HEADING_FONT}"; font-size: 9.5pt; }}
QLabel#ChainArrow {{ color: {t.accent}; font-size: 13pt; }}
"""

@cache
def motion_allowed() -> bool:
    """False when the reader turned animations off ("Show animations in Windows"): the controls then change at once."""
    if sys.platform != "win32":
        return True
    try:
        import ctypes
        enabled = ctypes.c_int(1)
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(enabled), 0)   # SPI_GETCLIENTAREAANIMATION
        return bool(enabled.value)
    except (AttributeError, OSError):
        return True

def apply_style(app: QApplication, theme: Theme = THEME) -> None:
    """The application's look: the product's base style. This wing's own rules (style_sheet) go on its window, never
    on the application (MainWindow.apply_theme): the other wing in the same window would lose its look."""
    apply_base_style(app)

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

def icon_pixmap(name: str, color: str, size: int) -> QPixmap:
    renderer = svg_renderer(name, color)        # read before painting: an error raised while a QPainter is active crashes Qt
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    renderer.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap

@cache
def icon(name: str, color: str, on_color: str | None = None) -> QIcon:
    """A line icon of assets/icons in a colour of the theme, at 16 and 32 px. on_color: its colour when it is the
    entry chosen (the Overview in the chapter's column)."""
    result = QIcon()
    for size in ICON_SIZES:
        result.addPixmap(icon_pixmap(name, color, size), QIcon.Normal, QIcon.Off)
        if on_color is not None:
            result.addPixmap(icon_pixmap(name, on_color, size), QIcon.Normal, QIcon.On)
    return result

