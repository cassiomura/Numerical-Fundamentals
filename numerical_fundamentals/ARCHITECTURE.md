# Numerical Fundamentals — architecture

The map of the Numerical Fundamentals wing: its chapters, its modules and the gotchas met while building it. Its rules are in
`CLAUDE.md` beside this file, which sends Claude Code here before it changes the code.

## The window at a glance
It opens on a **cover**, the map of the six chapters. Each chapter has a dominant interactive laboratory. "View code"
opens one small unit of the actual Python beside it (below in a narrow window); optional functions open on demand. It
is a curiosity, not a programming lesson or a theory course. A verified Humes topic in the code panel points to deeper
study. There are no theory pages, no FEA application pages and no column of pages: a chapter is its laboratory.

## Chapters (app order; internal keys and folders keep the book's numbers)
| App | Key | Subject | The Overview lab | Optional code units |
|---|---|---|---|---|
| 1 | 3 | `linear_systems` | understand (drag a line, matrix always visible), methods (elimination, PA = LU, Cholesky, reused factors, the conjugate gradient from a dragged x₀ with the gradient beside it; Cholesky opens the fill-in laboratory, the conjugate gradient the one with n large and Jacobi, in windows of their own), conditioning (A(ε), relative data/solution change and κ₂ visible in the figure) | elimination; LU; Cholesky; conjugate gradient; condition number; fill-in (in its window) |
| 2 | 2 | `roots` | permanent fixed-point/Newton comparison on x³ − 2x − 5 = 0; shared dragged x₀, final root error, iterations and stop reason; residual-based stopping | fixed-point iteration; Newton's update |
| 3 | 4 | `least_squares` | fit five points (symbolic residual squares), approximate x² on [0, 1] by a moved line, or automatically find the best approximation with 1/2/3 monomial or orthogonal functions | curve combination; normal equations; inner products; orthogonal coefficients |
| 4 | 5 | `interpolation` | Runge through n nodes: polynomial, lines, Hermite; interior nodes move along f, fixed endpoints, no crossing; custom distribution and keyboard selection | barycentric evaluation; linear pieces; Hermite pieces |
| 5 | 6 | `integration` | selected rule; complete signed Gauss contribution rectangles with widths equal to mapped weights; three errors visible inside the figure at the same m | trapezoids; Simpson; Gauss sum, optional points/weights |
| 6 | 7 | `ode` | Euler/RK4 on y′ = −λy, a curve/legend click selects a method, h/rate/error/stability; no step inspector | Euler step; RK4 step; optional march and factors |

Two laboratories open apart: fill-in (`explorers/linear_systems_fill.py`) and the conjugate gradient with n large
(`explorers/linear_systems_cg.py`). A command of the Cholesky or of the conjugate gradient case asks for one
(`Lab.link` returns `"fill_in"` or `"cg_convergence"`), the main window opens it in a window of its own (`LabWindow` in `gui/lab_window.py`, registered in
`lab_code.APART`; `MainWindow.show_apart`), which closes with it and comes back in the other language with its
state. The fill-in reading is in `lab_code.APART_READINGS`, outside the chapter's own readings; the conjugate gradient's is the chapter's own.

A chapter's files carry its subject: the core `<subject>.py`, the labs `explorers/<subject>*.py`, the Overview
`gui/pages_<subject>.py`, the cases `benchmarks/humes/ch<key>_<subject>/` (the lab keys, lab texts and lab tests of
chapter 1 say `linear`; a lab's texts start with its own short name, as `lab.quad.`). Comparisons live in laboratories.
Some methods of the book live in the cores, the validation and the code notes with no laboratory: the secant, Heun,
implicit Euler, divided differences, the curvature of the Hermite pieces.

## Architecture
Two halves, kept apart by tests (`tests/numerical/test_package.py`): **what the window shows** and **what checks the cores**.

```
numerical_fundamentals/
    roots.py linear_systems.py least_squares.py      the readable cores: the code the window shows
    interpolation.py integration.py ode.py
    chapters.py  palette.py  cover.py                 the six chapters, the colours, the cover's pictures (no Qt)
    explorers/                                        the laboratories, without Qt
    gui/                                              the window: the only place that imports Qt
    i18n/                                             the texts in English and Português (Brasil)
    validation/                                       the book's cases run and checked; never loaded by the window
benchmarks/humes/<chapter folder>/<CASE>/case.toml    the worked examples of the book, and chapter.toml
```

The web version (`web/`, outside this package; its map is `web/README.md`) is a second window over the same
laboratories: `web/bridge.py` does without Qt what `gui/` does (it imports the cores, `explorers/`, `cover.py`, and the
Qt-free data modules of `gui/`: `chapter_pages`, `pages_*`, `code_notes`, `lab_code`, `localize`, `prose`), and the
page in `web/shell/` draws what it answers. A module the bridge imports must stay free of Qt (`tests/test_web.py`,
`tests/test_web_build.py`). What only the web shows is computed in `web/` from a laboratory's state, never in this
package: the bench's question, formula, block and strip (`web/bench.py`) and the "How it works" scenes (`web/scenes/`,
built at build time from the cores); a change there changes nothing the window draws.

Dependencies go one way: `gui` → `explorers` → cores; `validation` → cores; the cores import only each other, `math`
and NumPy. Numerical core, interface state and rendering stay separate. Every module opens with a docstring that
describes it: read it before changing the module, and keep it true.

### The cores
`roots` (fixed point, Newton, secant, Newton for systems), `linear_systems` (one `triangularize` reused by
elimination, Newton for systems and interpolation; PA = LU; Cholesky, which also solves the normal system of least
squares; the singular values by one-sided Jacobi rotations, κ₂ = σ_max/σ_min with no inverse, the scaled residual),
`interpolation`, `integration` (`legendre_rule(n)` is meant to be reused by the CAE solver; it finds the Legendre
roots with `roots.newton`), `least_squares`, `ode` (one function per step, returning y_(n+1) and the stages it
evaluated; `march` repeats a step N times; `implicit_euler_step` solves its equation with `roots.newton`). Plain
functions on floats and NumPy arrays (NumPy only as a container, never `numpy.linalg`), returning what they computed;
no bookkeeping, no failure tests the book does not teach (a zero pivot of `lu_decomposition` or `cholesky` gives inf
or NaN, not an exception: their docstrings say so). A method may live in the cores and the validation only (the secant): not
every core has a public laboratory.

### The laboratories (`explorers/`, no Qt)
One module per chapter for the Overview's lab, and one for each of the two laboratories apart of chapter 1
(`linear_systems_fill.py`, `linear_systems_cg.py`). `explorers.LABS` maps "<subject>.<name>" to the class, `lab_for(key)`
makes one.
- `base.py`: `Control` (what the reader moves: values, buttons, a small slider after `shortcuts`, a check box),
  `style_axes`, `nearest`, the number formatters `sci` (rich text), `number`, `minus`.
- `lab.py`: `Lab`, the base of every laboratory. Only `state` and `draw` are obligatory; the other hooks, each with
  its docstring, cover the settings, the mouse and the keys, the commands (`Action`; `naming`, a command whose text
  names its next step; `link`, the contextual concept a command requests; `page_link()`, the code-panel access), the frames of a
  construction and what to read (`lead`, `metrics`, `note`, `caption`, `alert`, `notice`, `table`). Drawing helpers:
  `lab_axes`, `box` and `size` (margins in layout pixels), `legend` (`LEGEND_SIZE`), `segment` (a tangent along a true slope), `outside` / `mark_clipping`
  (clipping shown, never silent), `fitted`.
- Reusable pieces live in a chapter's module; look there before writing one: `linear_systems.Sheet` (an axes laid
  out in pixels), `Factors` (a factorization kept while its matrix stays the same); `ode.beyond` (values outside the
  window marked on the edge); `integration.drawn` (plain numbers for text on a figure), `integration.sub` and
  `SUPERSCRIPTS` (subscript and superscript digits).
- `numerical_fundamentals/cover.py`: the six pictures of the cover as marks (`Picture`, `Mark`), computed by the cores
  from the constants of the chapter's own lab.

### The window (`gui/`)
`chapter_pages.CHAPTER_DESIGNS` holds the Overview of each chapter, and `MainWindow.show_page` shows it.
`gui/lab_code.py` maps each active mode to `Reading` (primary function, related functions, title, note, verified
Humes reference). `CodePanel.show_reading` shows one source at a time; `LabView.changed` updates contextual code.
Narrow windows put code below the lab; chapter names shorten
to fit the toolbar, retaining full titles in tooltips.
- `chapter_pages.py`: the Overview of each chapter as data, `ChapterDesign(chapter, Overview)`, declared in the six
  `pages_<subject>.py`: the sentence above the laboratory, its key and optional titles, each text under the stable key
  `page.<key>.overview.<field>`. `page_views.py` shows it (`OverviewView`).
- `lab_views.py`: `LabView` shows any `Lab`; `snapshot()` is its state. The note is the tooltip of the lamp, "Measures"
  opens the caption, `show_alert` writes on the figure's corner. Frames are played with a QTimer (`pace` scales them;
  a test sets 0) and stop on any other change.
- `widgets.py`: `CodePanel`, `PlotCanvas`.
  `code_notes.py`: `TOPIC_CODE`, real function groups and their described parts, anchored to a piece of a line (a test
  checks every anchor). `prose.py` typesets the plain notation of the texts (x_n, h^(n+1), f').
- `cover.py`: `CoverView`, six `ChapterTile`s, the `AboutSheet` (the author and the reference book). A tile's sentence
  (`cover.role.<key>`) states the problem the chapter answers, never a promise the experiment does not keep; tiles have no theory topic list.
- `main_window.py`: `MainWindow` stacks the cover and the chapter (its page and the code panel); `lab_states` and
  `scroll_states` keep each chapter's lab and scroll between chapters and languages. No status bar: the log opens
  with Ctrl+Shift+L, and by itself when an error was not handled (`report_error`: a window started without a console
  must not fail in silence). No chapter page is built before one is chosen (`page_view` is None on the cover: window
  tests start with `select_chapter`).
- `style.py`: the `Theme` and the style sheets; `icon(name, color)` recolours the SVGs of `assets/icons` (drawn for
  this project). `localize.py`: `collect_keys(chapter)` lists what a translation needs.

### The texts (`i18n/`)
`get_text("key", default, **params)`; catalogs in `i18n/locales/<language>/*.json`. Long English prose stays in the
data modules as the default of a key (`pages_<subject>.py`, `code_notes.py`); the texts of the labs, the cover and the
window, which take parameters, live in JSON for both languages (parity tested).

### The validation (`validation/`, used by tests and scripts only)
Data flow of a case: `case.toml` → `cases.Case` → `problems.py` (`cases.build_problem`; `expressions.py` parses the
functions written as text, never `eval`) → a `records/` function (the core run, with the book's table, the stop
reason, hypotheses, bounds, evaluations) → `results.MethodResult` → `analysis.py` (`run_case`, `check_answer_key`,
`note_consistency`). `library.py` solves each case again with NumPy or SciPy (SAME: must agree to rounding;
REFERENCE: the difference is our method's own error). A failure is a stop reason in the result, never an exception.
`chapter.toml` (`[[topics]]`: a validation topic, its example case and its variants) ties every case to one topic.

## Gotchas
- An edit script with backslashes (LaTeX: `\frac`, `\neq`; `\n` in strings) or triple quotes is written to a file, never passed through a shell heredoc (Git Bash collapses `\\` and turns `\f`, `\v`, `\n` into control characters; `test_no_control_characters_in_the_sources` catches it). Run it with `PYTHONUTF8=1`; the console is cp1252, so print to a file and read it. A scratch script must not have the name of a standard module (one called "numbers" broke `import numpy`).
- The working copy is CRLF, the repository LF. An edit script that reads with `read_text` and writes the text back turns a file into LF (`sed -i` too): read the bytes, replace `\r\n` by `\n`, edit, and write back the line endings the file had. `git checkout <file>` to undo a bad edit also throws away every earlier uncommitted edit of that file.
- Windows PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM, which tomllib refuses: edit TOML files with Python or the editor tools.
- An environment under a long folder path fails to install PySide6 (Windows' limit of 260 characters; 6.12 has files 151 characters deep): a test environment goes in a short path. The Python of the Microsoft Store redirects such a folder into a long one of its own.
- Python 3.12 made `sum()` more accurate: the cores give other last bits than on 3.11. Never test what rounding decides (a factorization at κ beyond 1/ε_mach).
- Never `splitter.setSizes` with the hidden code panel: it keeps width 0 when it opens.
- matplotlib's mathtext has no `\big`, `\Big` or `\tfrac`: use `\left( \right)` and `\frac`. Computer Modern (`cmr10`) has no accented letters in plain text: give a fallback family. Labels drawn with subscripts use mathtext (`$y_{n+1}$`).
- In `gui/style.py` the module `palette` is imported as `manim` (its hues came from there): the function `palette(theme)` builds the QPalette.
- Caches keyed by text must include the language. `clear_layout` leaves widgets alive until the event loop runs: tests that read labels filter with `isVisibleTo(window)`.
- Qt `offscreen` has no fonts (tofu boxes in captures): capture with the real platform (`Qt.WA_DontShowOnScreen` keeps the window off the screen; `QT_ENABLE_HIGHDPI_SCALING=0` fixes the scale, which otherwise follows the screen).
- Every margin, wrap and phone's plan is measured in matplotlib's own settings: the window and the bridge call `lab.matplotlib_defaults` (`matplotlib.rcdefaults`) when they are built, and the wing's tests run under it, so a machine's `matplotlibrc` (another face, size or hinting) cannot make texts meet. Never call it on import: other code imports the cores.
- A figure's `dpi` follows the screen's scaling (125 %, 200 %) and its fonts grow with it: lay out margins, gaps and widths in layout pixels (`lab.size`, `box`), never with `figure.dpi`, or titles, tick labels and legends are cut on a denser screen (`tests/numerical/test_labs.py` draws every lab at 100, 125 and 200 dpi). Event coordinates and window extents are device pixels: divide by `figure.dpi / LAYOUT_DPI`.
- A phone draws a figure 320 to 430 px wide (the web version): below `lab.PHONE` (440 layout pixels; chapter 1 below `linear_systems.PHONE_WIDTH`, 400) a lab draws its phone plan (`lab.phone(figure)`: the legend above the plot, labels kept inside, `PHONE_HEIGHT`), measured with `lab.size`, never the dpi. Wider figures must stay identical: the window's narrowest figures are listed at the end of `explorers/lab.py`'s docstring, and `tests/numerical/test_labs_phone.py` draws every reachable state at 320 to 430 px and refuses a text that leaves the figure or overlaps another.
- Qt style sheets drop a rule with an invalid selector without a word (`QSlider:focus::handle` made the whole slider a filled bar): style one sub-control per rule. Never `.upper()` a text with Greek letters: σ becomes Σ.
- The labels of a lab (note, caption, metric, tip) are rich text: a `<` starts a tag and eats the rest (write "k below j" in words). Text drawn on a figure is plain: no `base.sci` (it writes `<sup>`), a subscript is a Unicode one (σₕ). A text with parameters goes through `str.format`: no literal braces in it.
- Before writing or changing a lab, read the end of the docstring of `explorers/lab.py`: where a lab with a panel at the right says its alert, the top margin a legend needs, the names a new hook must not take.
- A timer belongs to the widget it calls: `QTimer(widget, singleShot=True)`, never `QTimer.singleShot(ms, lambda: widget...)`, which fires after the widget is gone (a page replaced in the same turn of the event loop): the log would open for nothing. matplotlib's own `draw_idle` does exactly that; `widgets.forget_pending_draw` answers it.
- Window tests take `qt_app` and `discard` from `tests/numerical/conftest.py` (relative imports: the folder is a package, and a bare `conftest` would be the CAE's): a window is destroyed at the end of its test, not only closed (a closed window stays alive, every later window styles it again: the suite took 19 minutes instead of 1).
- New widgets of a page are not `isVisibleTo(window)` until the event loop runs: window tests call `processEvents()` first. A QTimer restarted in a loop (`setInterval`) never fires: wait for frames by time. `hasFocus()` needs the active window, which a test run in the background does not have: a test of keyboard navigation reads `focusWidget()` and sends a `QFocusEvent` itself (`tests/numerical/test_cover.py`).