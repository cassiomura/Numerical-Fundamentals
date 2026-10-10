# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: style.py
# ==============================================================================
"""
Look of the main window: Qt "Fusion" style, a palette and a style sheet built
from the Theme. Every colour is defined here once, including the colours of the
matplotlib figures (mpl_colors, from palette.py) and the Python code
(CODE_COLORS). One dark look (master directive, section 4): charcoal tones with a
cool tint, cyan the main accent, the hues of manim as discreet extra colours, thin
borders, generous spacing. Interface text and headings use the system face (Segoe
UI); long explanations a reading serif (Cambria); equations stay in Computer
Modern, the textbook face. Icons are SVG files in assets/, recolored by icon().
"""
import sys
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
              "theory", "solve", "image", "core", "overview", "fea", "reset", "idea", "values", "reliability", "slopes")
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
    card: str = manim.CARD   # a raised card: the laboratories, the fundamentals cards

THEME = Theme(                                         # charcoal and cyan
    name="charcoal", window="#14171A", surface=manim.BACKGROUND, raised="#24292E", border="#2D343A",
    text=manim.WHITE, prose="#D5DADE", muted="#949DA6", disabled="#5A6168", heading="#F5F7F9",
    accent=manim.BLUE, on_accent="#0E1418", highlight="#17323B",
    bar_current="#353C43", bar_done="#2A3036", bar_locked="#16191C", bar_text=manim.WHITE, bar_locked_text="#6E767E",
    primary=manim.BLUE, primary_hover="#7fd3e6", primary_text="#0E1418", primary_disabled="#2D343A",
    primary_disabled_text="#78808A", progress=manim.BLUE, tooltip="#262B30", tooltip_text=manim.WHITE,
    ok=manim.TEAL, warning=manim.GOLD, error=manim.RED, brand=manim.GOLD, toolbar="#14171A", radius=8,
    button_radius=6, failure=manim.MAROON)

CODE_COLORS = {"background": "#1E1E1E", "default": "#D4D4D4", "keyword": "#569CD6", "control": "#C586C0",
               "function": "#DCDCAA", "class": "#4EC9B0", "variable": "#9CDCFE", "number": "#B5CEA8",
               "string": "#CE9178", "comment": "#6A9955", "line": "#2a3a40"}   # VS Code's Dark+ (Pylance's semantic colours)

HEADING_FONT = "Segoe UI"             # the system face of Windows: headings by weight and size, not by another face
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
QLabel#CoreTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 20pt; font-weight: 600; }}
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
""" + redesign_sheet(t)

def redesign_sheet(t: Theme) -> str:
    """The pages of a redesigned chapter (gui/page_views.py) and their laboratories (gui/lab_views.py)."""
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
QLabel#LabQuestion {{ color: {t.muted}; font-family: "{HEADING_FONT}"; font-size: 10.5pt; }}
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
QPushButton#PrimaryAction:hover {{ background: {t.primary_hover}; border-color: {t.primary_hover}; }}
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
QLabel#LabTitle, QLabel#LabQuestion {{ padding: 0px; }}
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
QLabel#LabNote {{ color: {t.prose}; font-family: "{HEADING_FONT}"; font-size: 11pt; }}
QLabel#LabCaption {{ color: {t.disabled}; font-size: 8.5pt; }}
QFrame#FundamentalCard {{ background: {t.card}; border: 2px solid {t.card}; border-radius: 14px; }}
QFrame#FundamentalCard:hover {{ background: {manim.LIFT}; border-color: {manim.LIFT}; }}
QFrame#FundamentalCard:focus {{ border-color: {t.accent}; }}
QFrame#FundamentalCard QLabel {{ background: transparent; border: none; }}
QLabel#CardNumber {{ color: {t.disabled}; font-family: "{NUMBER_FONT}"; font-size: 11pt; }}
QLabel#CardTitle {{ color: {t.heading}; font-family: "{HEADING_FONT}"; font-size: 11.5pt; font-weight: 600; }}
QLabel#CardText {{ color: {t.muted}; font-size: 9.5pt; }}
QLabel#CardArrow {{ color: {t.muted}; font-size: 14pt; }}
QPushButton#FeaLink, QPushButton#PageNavigation, QPushButton#CodeLink {{ color: {t.accent}; background: transparent; border: none;
                                                                       padding: 4px 2px; text-align: left; font-size: 10pt; }}
QPushButton#FeaLink:hover, QPushButton#PageNavigation:hover, QPushButton#CodeLink:hover {{ color: {t.primary_hover}; }}
QPushButton#FeaLink:pressed, QPushButton#PageNavigation:pressed, QPushButton#CodeLink:pressed {{ color: {t.muted}; }}
QPushButton#FeaLink:focus, QPushButton#PageNavigation:focus, QPushButton#CodeLink:focus {{ text-decoration: underline; }}
QPushButton#CodeLink {{ font-family: Consolas; }}
QFrame#PageFooter {{ border: none; border-top: 1px solid {t.border}; }}
QToolButton#Expander {{ color: {t.accent}; background: transparent; border: none; padding: 4px 0px; font-family: "{HEADING_FONT}";
                        font-size: 11pt; font-weight: 600; }}
QToolButton#Expander:hover, QToolButton#Expander:focus {{ color: {t.primary_hover}; }}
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
