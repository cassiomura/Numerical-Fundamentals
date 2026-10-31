# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: fill_in_window.py
# ==============================================================================
"""
The fill-in laboratory in a window of its own (explorers/linear_systems_fill.FillInLab), opened from the Cholesky case
of chapter 1. A laboratory, not a theory page: no route among the chapter's pages, no text beyond its title, and its
own "View code" beside it, as in the main window. It belongs to the main window (it closes with it, takes its style,
and comes back in the other language with its state when the language changes).
"""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QSplitter, QVBoxLayout, QWidget

from numerical_fundamentals.explorers import lab_for
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.lab_code import READINGS
from numerical_fundamentals.gui.lab_views import LabView
from numerical_fundamentals.gui.page_views import overline_label
from numerical_fundamentals.gui.widgets import CodePanel
from numerical_fundamentals.i18n import get_text

LAB = "linear.fill_in"

class FillInWindow(QWidget):
    """The fill-in laboratory, its title above it and its code beside it on demand."""

    def __init__(self, parent: QWidget | None = None, snapshot: dict | None = None):
        super().__init__(parent, Qt.Window)
        self.setObjectName("FillInWindow")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setWindowTitle(get_text("lab.fill.window.title"))
        self.setWindowIcon(style.window_icon())
        body = QWidget(objectName="PageBody")
        column = QVBoxLayout(body)
        column.setContentsMargins(28, 18, 28, 18)
        column.setSpacing(6)
        column.addWidget(overline_label(get_text("lab.fill.window.overline")))
        column.addWidget(QLabel(get_text("lab.fill.window.heading"), objectName="PageTitle"))
        card = QFrame(objectName="LabCard")
        inside = QVBoxLayout(card)
        inside.setContentsMargins(20, 14, 20, 12)
        self.view = LabView(lab_for(LAB), snapshot)
        self.view.page_requested.connect(lambda _topic: self.show_code())
        inside.addWidget(self.view)
        column.addWidget(card, 1)
        scroll = QScrollArea(objectName="PageScroll", widgetResizable=True)     # a short window scrolls, never squeezes
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        self.code_panel = CodePanel()
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(scroll)
        self.splitter.addWidget(self.code_panel)
        self.splitter.setStretchFactor(0, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.splitter)
        self.resize(1440, 860)

    def snapshot(self) -> dict:
        return self.view.snapshot()

    def show_code(self) -> None:
        """The real functions behind the experiment, beside it; the laboratory keeps its state."""
        self.code_panel.show_reading(READINGS["fill_in"], style.CODE_COLORS["line"])
        self.splitter.setSizes([max(self.width() - 520, 400), 520])
