# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: main_window.py
# ==============================================================================
"""
The main window, in the "lecture" layout of CAE Fundamentals: three step blocks
on the left (Problem, Method, Results) with the numbered equations they compute;
in the centre the chapter's Core card, or the open case (the plot over the
book's table, the stepper between them), or the chapter's Compare view; on the
right the theory panel. The window only presents: everything is computed by
analysis.py, the same functions the tests and scripts use.
"""
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (QApplication, QComboBox, QFormLayout, QGridLayout, QHBoxLayout, QLabel, QMainWindow,
                               QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter,
                               QStackedWidget, QTabWidget, QToolBar, QVBoxLayout, QWidget)

from numerical_fundamentals import __version__
from numerical_fundamentals.analysis import METHOD_TITLES, NO_ARITHMETIC, compare_chapter, make_arithmetic, run_case
from numerical_fundamentals.cases import CASES_DIR, CHAPTERS, Case, load_cases
from numerical_fundamentals.figures import draw_case_view, draw_compare_view, step_count, views
from numerical_fundamentals.gui import style
from numerical_fundamentals.gui.core import CORE_CARDS
from numerical_fundamentals.gui.equations import equation_numbers, method_equations, problem_equations, result_equations
from numerical_fundamentals.gui.summaries import bound_lines, hypothesis_lines, result_digits, result_lines
from numerical_fundamentals.gui.theory import THEORIES
from numerical_fundamentals.gui.widgets import (BookTable, CaseBox, CoreView, EquationRow, NoteBadge, PlotCanvas, StepBlock,
                                                Stepper, TheoryPanel, ViewTitleBar, clear_layout, formula_label, repolish)

BUILT_CHAPTERS = (1, 2, 3, 4, 5, 6, 7)
STAGE_OF_CHAPTER = {5: 3, 6: 4, 4: 5, 7: 6}       # build order of the spec
DOUBLE_INDEX, DIGITS_INDEX, EXACT_INDEX = 0, 1, 2       # items of the arithmetic box
# Exact fractions only where their size stays bounded: a finite formula (chapter 1) or a fixed number of rational
# operations (chapter 3). An iteration such as x = 2 - x^2 doubles the digits at every step and would hang the window.
EXACT_METHODS = {"evaluate_stepwise", "gaussian_elimination", "lu_decomposition", "iterative_refinement", "inverse",
                 "gauss_seidel", "jacobi", "vandermonde", "lagrange",
                 "normal_equations"}
PAGE_CORE, PAGE_CASE, PAGE_COMPARE = 0, 1, 2
CHOOSE = "Choose a case..."
SIDE_PANEL_WIDTH = 400

class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None, cases_root: Path = CASES_DIR):
        super().__init__()
        self.settings = settings or QSettings("Cassio Murakami", "Numerical Fundamentals")
        self.cases_root = Path(cases_root)
        self.theme = style.THEMES.get(str(self.settings.value("theme", style.system_theme_name())), style.LIGHT)
        self.chapter, self.cases, self.case, self.result, self.step = 1, [], None, None, 0
        self.compare_cache: dict[int, tuple] = {}
        self.setWindowTitle(f"Numerical Fundamentals {__version__}")
        self.setWindowIcon(style.window_icon())
        self.build_toolbar()
        self.build_layout()
        self.build_status_bar()
        self.apply_theme()
        self.select_chapter(1)
        self.resize(1500, 900)

    # ------------------------------------------------------------------ layout
    def build_toolbar(self) -> None:
        bar = QToolBar("Chapters", objectName="ModeBar", movable=False)
        self.addToolBar(bar)
        group = QActionGroup(self)
        self.chapter_actions: dict[int, QAction] = {}
        for number, chapter in CHAPTERS.items():
            action = QAction(f"{number}  {chapter.title}", self, checkable=True)
            action.setEnabled(number in BUILT_CHAPTERS)
            action.setToolTip(chapter.title if number in BUILT_CHAPTERS else f"{chapter.title}: coming in stage {STAGE_OF_CHAPTER[number]}")
            action.triggered.connect(lambda _checked=False, n=number: self.select_chapter(n))
            group.addAction(action)
            bar.addAction(action)
            bar.widgetForAction(action).setObjectName("ChapterButton")
            self.chapter_actions[number] = action
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        bar.addWidget(spacer)
        self.core_action = QAction("Core", self)
        self.core_action.setToolTip("The principles of the chapter")
        self.core_action.triggered.connect(self.show_core)
        bar.addAction(self.core_action)
        self.compare_action = QAction("Compare", self, checkable=True)
        self.compare_action.setToolTip("The chapter's methods side by side: convergence, cost, robustness, rounding")
        self.compare_action.toggled.connect(self.set_compare)
        bar.addAction(self.compare_action)

    def build_layout(self) -> None:
        side = QWidget(objectName="SidePanel")
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(8, 8, 8, 8)
        side_layout.setSpacing(8)
        self.problem_block, self.method_block, self.results_block = (StepBlock("1. Problem"), StepBlock("2. Method"),
                                                                     StepBlock("3. Results"))
        self.case_box = CaseBox()
        self.case_box.activated.connect(self.on_case_activated)
        self.problem_info = QLabel("", objectName="Muted", wordWrap=True)
        self.problem_block.body.addWidget(self.case_box)
        self.problem_block.body.addWidget(self.problem_info)

        form = QFormLayout()
        self.method_label = QLabel("", objectName="Value")
        self.arithmetic_combo = QComboBox()
        self.arithmetic_combo.addItems(["IEEE double", "t digits (as in the book)", "Exact (fractions)"])
        self.arithmetic_combo.currentIndexChanged.connect(self.update_arithmetic_controls)
        self.digits_spin = QSpinBox(minimum=1, maximum=30, value=4)
        self.rounding_combo = QComboBox()
        self.rounding_combo.addItems(["round", "chop"])
        self.parameters_label = QLabel("", objectName="Muted", wordWrap=True)
        form.addRow("Method", self.method_label)
        form.addRow("Arithmetic", self.arithmetic_combo)
        form.addRow("Digits t", self.digits_spin)
        form.addRow("Rounding", self.rounding_combo)
        form.addRow("Parameters", self.parameters_label)
        self.method_block.body.addLayout(form)
        self.run_button = QPushButton("Run", objectName="Accent")
        self.run_button.clicked.connect(self.run)
        self.method_block.body.addWidget(self.run_button)

        self.results_widget = QWidget()
        self.results_grid = QGridLayout(self.results_widget)
        self.results_grid.setContentsMargins(0, 0, 0, 0)
        self.results_block.body.addWidget(self.results_widget)
        view_row = QHBoxLayout()
        view_row.addWidget(QLabel("Show", objectName="Muted"))
        self.view_combo = QComboBox()
        self.view_combo.currentIndexChanged.connect(lambda _index: self.redraw())
        view_row.addWidget(self.view_combo, 1)
        self.results_block.body.addLayout(view_row)

        for block in (self.problem_block, self.method_block, self.results_block):
            side_layout.addWidget(block)
        side_layout.addStretch(1)
        self.side_scroll = QScrollArea(objectName="SideScroll", widgetResizable=True)
        self.side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # widened instead (fit_side_panel)
        self.side_scroll.setWidget(side)
        self.side_scroll.setMinimumWidth(SIDE_PANEL_WIDTH)

        self.view_title = ViewTitleBar()
        self.stack = QStackedWidget()
        self.core_view = CoreView()
        self.core_view.case_requested.connect(self.open_case_by_name)
        case_page = QWidget()
        case_layout = QVBoxLayout(case_page)
        case_layout.setContentsMargins(0, 0, 0, 0)
        case_layout.setSpacing(0)
        self.plot = PlotCanvas()
        self.stepper = Stepper()
        self.stepper.step_changed.connect(self.on_step)
        self.table = BookTable()
        case_layout.addWidget(self.plot, 3)
        case_layout.addWidget(self.stepper)
        case_layout.addWidget(self.table, 2)
        self.compare_tabs = QTabWidget()
        for page in (self.core_view, case_page, self.compare_tabs):
            self.stack.addWidget(page)
        self.log_view = QPlainTextEdit(readOnly=True)
        self.log_view.setMaximumHeight(90)
        centre = QWidget()
        centre_layout = QVBoxLayout(centre)
        centre_layout.setContentsMargins(0, 0, 0, 0)
        centre_layout.setSpacing(0)
        centre_layout.addWidget(self.view_title)
        centre_layout.addWidget(self.stack, 1)
        centre_layout.addWidget(self.log_view)

        self.theory_panel = TheoryPanel()
        self.theory_panel.closed.connect(self.mark_open_theory)
        self.splitter = QSplitter(Qt.Horizontal)
        for widget in (self.side_scroll, centre, self.theory_panel):
            self.splitter.addWidget(widget)
        self.splitter.setStretchFactor(1, 1)
        self.setCentralWidget(self.splitter)

    def build_status_bar(self) -> None:
        bar = self.statusBar()
        bar.addWidget(QLabel("Steps: Left/Right arrows", objectName="Muted"))
        self.note_badge = NoteBadge()
        self.note_badge.clicked.connect(self.show_note)
        self.note_text = QLabel("", objectName="Muted")
        bar.addPermanentWidget(self.note_badge)
        bar.addPermanentWidget(self.note_text)
        self.dark_toggle = QPushButton("Dark", objectName="ThemeToggle", checkable=True)
        self.dark_toggle.setChecked(self.theme is style.DARK)
        self.dark_toggle.toggled.connect(self.set_theme)
        bar.addPermanentWidget(self.dark_toggle)
        log_toggle = QPushButton("Log", objectName="LogToggle", checkable=True, checked=True)
        log_toggle.toggled.connect(self.log_view.setVisible)
        bar.addPermanentWidget(log_toggle)

    # ----------------------------------------------------------------- actions
    def log(self, message: str, level: str = "info") -> None:
        self.log_view.appendPlainText(f"[{level}] {message}")

    def select_chapter(self, chapter: int) -> None:
        self.chapter = chapter
        self.chapter_actions[chapter].setChecked(True)
        errors: list = []
        self.cases = load_cases(chapter, self.cases_root, errors) if chapter in BUILT_CHAPTERS else []
        for _path, message in errors:
            self.log(message, "error")
        self.case_box.clear()
        self.case_box.addItem(CHOOSE)
        for case in self.cases:
            self.case_box.addItem(case.title)
        self.case, self.result = None, None
        self.problem_info.setText("")
        self.view_combo.blockSignals(True)
        self.view_combo.clear()
        self.view_combo.blockSignals(False)
        self.note_badge.set_note(None)
        self.note_text.setText("")
        self.theory_panel.hide()
        self.update_blocks()
        self.show_core()

    def show_core(self) -> None:
        self.compare_action.blockSignals(True)
        self.compare_action.setChecked(False)
        self.compare_action.blockSignals(False)
        card = CORE_CARDS.get(self.chapter)
        if card is not None:
            self.core_view.show_card(card, {c.name: c.title for c in self.cases}, self.theme.text)
        self.stack.setCurrentIndex(PAGE_CORE)
        self.view_title.set_text(f"Chapter {self.chapter}: {CHAPTERS[self.chapter].title}", "Core: the principles to remember")

    def on_case_activated(self, index: int) -> None:
        if index > 0:
            self.open_case(self.cases[index - 1])
        elif self.case is not None:              # "Choose a case..." again: back to the chapter's Core card
            self.case, self.result = None, None
            self.problem_info.setText("")
            self.note_badge.set_note(None)
            self.note_text.setText("")
            self.update_blocks()
            self.show_core()

    def open_case_by_name(self, name: str) -> None:
        for index, case in enumerate(self.cases, start=1):
            if case.name == name:
                self.case_box.setCurrentIndex(index)
                self.open_case(case)
                return

    def open_case(self, case: Case) -> None:
        self.case = case
        self.theory_panel.hide()                  # a note or theory of the previous case must not stay beside this one
        self.mark_open_theory(None)
        spec = case.arithmetic
        exact = bool(spec and spec.get("exact"))
        self.arithmetic_combo.setCurrentIndex(EXACT_INDEX if exact else (DIGITS_INDEX if spec else DOUBLE_INDEX))
        if spec and not exact:
            self.digits_spin.setValue(int(spec["digits"]))
            self.rounding_combo.setCurrentText(spec.get("rounding", "round") if spec.get("rounding") != "half_even" else "round")
        self.update_arithmetic_controls()
        self.method_label.setText(METHOD_TITLES[case.method])
        self.parameters_label.setText(", ".join(f"{k} = {v}" for k, v in case.parameters.items()) or "none")
        self.problem_info.setText(case.source or "")
        self.view_combo.blockSignals(True)
        self.view_combo.clear()
        self.view_combo.addItems(list(views(case)))
        self.view_combo.blockSignals(False)
        self.run()

    def update_arithmetic_controls(self) -> None:
        uses_arithmetic = self.case is None or self.case.method not in NO_ARITHMETIC
        self.arithmetic_combo.setEnabled(uses_arithmetic)
        exact_allowed = self.case is not None and self.case.method in EXACT_METHODS
        self.arithmetic_combo.model().item(EXACT_INDEX).setEnabled(exact_allowed)
        if not exact_allowed and self.arithmetic_combo.currentIndex() == EXACT_INDEX:
            self.arithmetic_combo.setCurrentIndex(DOUBLE_INDEX)
        digits = uses_arithmetic and self.arithmetic_combo.currentIndex() == DIGITS_INDEX
        self.digits_spin.setEnabled(digits)
        self.rounding_combo.setEnabled(digits)

    def current_arithmetic(self):
        if self.arithmetic_combo.currentIndex() == DOUBLE_INDEX:
            return make_arithmetic(None)
        if self.arithmetic_combo.currentIndex() == EXACT_INDEX:
            return make_arithmetic({"exact": True})
        # keeps the case's base and exponent range
        own = {k: v for k, v in (self.case.arithmetic or {}).items() if k != "exact"} if self.case is not None else {}
        return make_arithmetic({**own, "digits": self.digits_spin.value(), "rounding": self.rounding_combo.currentText()})

    def uses_case_arithmetic(self) -> bool:
        """True when the controls hold the arithmetic the case (and its note) was written for."""
        if self.case.method in NO_ARITHMETIC:
            return True
        spec = self.case.arithmetic
        if self.arithmetic_combo.currentIndex() == DOUBLE_INDEX:
            return spec is None
        if self.arithmetic_combo.currentIndex() == EXACT_INDEX:
            return spec == {"exact": True}
        return spec is not None and "digits" in spec and int(spec["digits"]) == self.digits_spin.value() \
            and spec.get("rounding", "round") == self.rounding_combo.currentText()

    def run(self) -> None:
        if self.case is None:
            return
        try:
            arithmetic = None if self.case.method in NO_ARITHMETIC else self.current_arithmetic()
            result = run_case(self.case, arithmetic=arithmetic)
        except Exception as error:          # a mistake in a case file must never close the window
            self.log(f"{self.case.name}: {error}", "error")
            QMessageBox.warning(self, "Run failed", str(error))
            return
        self.result = result
        self.stepper.set_range(step_count(result))
        self.step = self.stepper.step
        self.table.set_table(result.table)
        self.update_blocks()
        if self.uses_case_arithmetic():
            self.note_badge.set_note(self.case.note)
            self.note_text.setText({"verified": "Verified", "known_difference": "Known difference",
                                    "expected_failure": "Expected failure"}[self.case.note.kind])
        else:                                   # the note was written for the case's own arithmetic
            self.note_badge.set_note(None)
            self.note_text.setText("Note: only for the case's own arithmetic")
        self.compare_action.blockSignals(True)
        self.compare_action.setChecked(False)
        self.compare_action.blockSignals(False)
        self.stack.setCurrentIndex(PAGE_CASE)
        self.redraw()
        where = "" if arithmetic is None else f" ({arithmetic.description()})"
        self.log(f"{self.case.title}{where}: {result.stop_reason.text}")

    def on_step(self, step: int) -> None:
        self.step = step
        self.redraw()

    def redraw(self) -> None:
        if self.case is None or self.result is None or self.stack.currentIndex() != PAGE_CASE:
            return
        view = self.view_combo.currentText() or views(self.case)[0]
        draw_case_view(self.plot.figure, self.case, self.result, view, self.step, style.mpl_colors(self.theme))
        self.plot.redraw()
        self.table.highlight_row(self.step)
        self.view_title.set_text(self.case.title, f"{METHOD_TITLES[self.case.method]}, {view.lower()}, "
                                                  f"step {self.step + 1} of {step_count(self.result)}")

    def set_compare(self, on: bool) -> None:
        if not on:
            self.stack.setCurrentIndex(PAGE_CASE if self.result is not None else PAGE_CORE)
            self.redraw()
            return
        self.theory_panel.hide()                  # the open note or theory belongs to the case, not to Compare
        self.mark_open_theory(None)
        if self.chapter not in self.compare_cache:
            try:
                self.compare_cache[self.chapter] = compare_chapter(self.chapter, self.cases_root)
            except Exception as error:
                self.log(f"Compare, chapter {self.chapter}: {error}", "error")
                self.compare_cache[self.chapter] = ()
        self.fill_compare_tabs()
        self.stack.setCurrentIndex(PAGE_COMPARE)
        self.view_title.set_text(f"Compare: {CHAPTERS[self.chapter].title}", "the chapter's methods on the same problems")

    def fill_compare_tabs(self) -> None:
        self.compare_tabs.clear()
        for view in self.compare_cache.get(self.chapter, ()):
            page = QWidget()
            layout = QVBoxLayout(page)
            if view.kind != "table":                  # a table view has nothing to plot
                canvas = PlotCanvas()
                draw_compare_view(canvas.figure, view, style.mpl_colors(self.theme))
                canvas.redraw()
                layout.addWidget(canvas, 3)
            if view.table is not None:
                table = BookTable()
                table.set_table(view.table, headers=[c.key for c in view.table.columns])
                layout.addWidget(table, 2)
            layout.addWidget(QLabel(view.note, objectName="Muted", wordWrap=True))
            self.compare_tabs.addTab(page, view.axis.capitalize())

    # ------------------------------------------------------------ step blocks
    def equation_rows(self, equations) -> list[EquationRow]:
        numbers = equation_numbers(self.case)
        rows = []
        for equation in equations:
            row = EquationRow(equation, numbers[equation.key], self.theme.text)
            row.help_requested.connect(self.show_theory)
            rows.append(row)
        return rows

    def update_blocks(self) -> None:
        if self.case is None:
            for block in (self.problem_block, self.method_block, self.results_block):
                block.set_equations([])
            self.problem_block.set_state("current")
            self.method_block.set_state("locked")
            self.results_block.set_state("locked")
            clear_layout(self.results_grid)
            self.fit_side_panel()
            return
        self.problem_block.set_equations(self.equation_rows(problem_equations(self.case)))
        self.method_block.set_equations(self.equation_rows(method_equations(self.case.method)))
        self.results_block.set_equations(self.equation_rows(result_equations(self.case.method)))
        self.problem_block.set_state("done")
        self.method_block.set_state("done" if self.result is not None else "current")
        self.results_block.set_state("current" if self.result is not None else "locked")
        self.show_results()
        self.fit_side_panel()

    def fit_side_panel(self) -> None:
        """Widen the side panel so that its widest content (usually an equation) is never cut."""
        needed = (self.side_scroll.widget().minimumSizeHint().width() + self.side_scroll.verticalScrollBar().sizeHint().width()
                  + 2 * self.side_scroll.frameWidth())
        self.side_scroll.setMinimumWidth(max(SIDE_PANEL_WIDTH, needed))   # the splitter honours it
        # (no splitter.setSizes here: it would give the hidden theory panel a width of 0, kept when it opens)

    def show_results(self) -> None:
        clear_layout(self.results_grid)
        if self.result is None:
            return
        row = 0
        digits = result_digits(self.case, self.result, self.theme.text, self.theme.error)
        for label, text in result_lines(self.case, self.result):
            self.results_grid.addWidget(QLabel(label, objectName="Muted"), row, 0, Qt.AlignTop)
            if label == "Result" and digits is not None:     # the digits that agree with the truth, then the others
                value = QLabel(digits[0], objectName="Digits", wordWrap=True)
                value.setTextFormat(Qt.RichText)
                value.setToolTip(digits[1])
                self.results_grid.addWidget(value, row, 1)
                row += 1
                self.results_grid.addWidget(QLabel("Digits", objectName="Muted"), row, 0, Qt.AlignTop)
                self.results_grid.addWidget(QLabel(digits[1], objectName="Value", wordWrap=True), row, 1)
            else:
                self.results_grid.addWidget(QLabel(text, objectName="Value", wordWrap=True), row, 1)
            row += 1
        for mark, latex, description in hypothesis_lines(self.result) + [(m, l, d) for l, d, m in bound_lines(self.result)]:
            check = QLabel(mark, objectName="Check")
            check.setProperty("ok", mark == "✓")
            repolish(check)
            formula = formula_label(latex, self.theme.text, self.devicePixelRatioF())
            formula.setToolTip(description)
            self.results_grid.addWidget(check, row, 0, Qt.AlignTop)
            self.results_grid.addWidget(formula, row, 1)
            row += 1

    # ---------------------------------------------------------- theory, notes
    def show_theory(self, key: str) -> None:
        if self.case is None:
            return
        self.theory_panel.show_theory(THEORIES[key], equation_numbers(self.case)[key], self.theme.text)
        self.mark_open_theory(key)

    def mark_open_theory(self, key: str | None = None) -> None:
        for block in (self.problem_block, self.method_block, self.results_block):
            for row in block.rows:
                row.set_help_open(row.equation.key == key and not self.theory_panel.isHidden())

    def show_note(self) -> None:
        if self.case is not None:
            self.theory_panel.show_note(self.case.note, self.case.title, self.case.source)

    # ------------------------------------------------------------------ theme
    def set_theme(self, dark: bool) -> None:
        self.theme = style.DARK if dark else style.LIGHT
        self.settings.setValue("theme", self.theme.name)
        self.apply_theme()

    def apply_theme(self) -> None:
        style.apply_style(QApplication.instance(), self.theme)
        icons = (("model", self.problem_block), ("solution", self.method_block), ("results", self.results_block))
        for name, block in icons:
            block.set_icon(style.icon(name, self.theme.bar_text))
        self.theory_panel.set_icon(style.icon("theory", self.theme.muted))
        self.core_action.setIcon(style.icon("core", self.theme.text))
        self.compare_action.setIcon(style.icon("benchmark", self.theme.text, self.theme.bar_text))
        if hasattr(self, "chapter_actions") and self.cases is not None:
            self.update_blocks()                     # formulas are pixmaps in the old ink: draw them again
            if self.stack.currentIndex() == PAGE_CORE:
                self.show_core()
            elif self.stack.currentIndex() == PAGE_COMPARE:
                self.fill_compare_tabs()
            else:
                self.redraw()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Right:
            self.stepper.set_step(self.stepper.step + 1)
        elif event.key() == Qt.Key_Left:
            self.stepper.set_step(self.stepper.step - 1)
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        self.stepper.timer.stop()
        super().closeEvent(event)

def run_application() -> int:
    if sys.platform == "win32":       # own taskbar icon instead of Python's
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("CassioMurakami.NumericalFundamentals")
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("Numerical Fundamentals")
    window = MainWindow()
    window.show()
    return app.exec()
