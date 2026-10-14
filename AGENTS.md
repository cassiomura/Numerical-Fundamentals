# AGENTS.md

The instructions of this repository for any coding agent. `CLAUDE.md` only imports this file, so Claude Code, Codex and
the others read one text: change a rule here, never in a copy. Keep it under 31 500 bytes (Codex stops reading at
32 KiB; `tests/test_repository.py` checks it): detail belongs in the docstring of the module it describes.

Status (2026-10-13): version 0.1.0, a Windows beta under user review: a cover and six dominant laboratories,
bilingual (English / Português), with optional real-Python reading panels and session-only access to FEA pages. This file describes the result, not the way there (`CHANGELOG.md`
and the git history keep that).

## Private context (git-ignored: on the author's machine only)
Treat the repository as public. The files below are private: never commit them or quote them, and never cite the
directive, the guides or the audits in the code or the README (only this file does). Claude Code loads
`CLAUDE.local.md` by itself; **any other agent reads it at the start of a session, with the directive it imports**:
- `CLAUDE.local.md`: the user and how to work with them, the machine, the present state, the next steps.
- `docs/master_directive.md` (in Portuguese): the identity of the project, cited as "directive §n".
- `docs/chapter_guides/<n>_<subject>.md`: the design guide of each chapter (n is the app's chapter number). Read it
  before changing that chapter.
- `docs/audits/` (every decision in full; a new record goes there), `docs/knowledge_notes.md` (the reference book's
  worked examples with their numbers), `Knowledge/` (the sources), `prototypes/` (tools).

In a clone they are absent: this file is then enough to work on the code, since its rules summarize them.

## Governing documents (in this order of authority)
1. **The chapter design guide** of the chapter being worked on. It complements the master directive and prevails over
   it in a conflict.
2. **The master directive**: the identity of the project. Its §14 (the museum identity, the lab as the core of the
   chapter, how a subpage opens, contextual access, references) is later than the six guides: on those subjects it
   prevails over a guide written before it.
3. **This file**: the codebase, its rules and gotchas. Where a rule here conflicts with 1 or 2, 1 and 2 win; fix the
   rule here in the same change. The exception is the section "Content rules decided by the user": those are the
   user's later decisions (2026-10-08 to 2026-10-13) and prevail over a guide or over §0 to §13 of the directive.

## What this project is
A desktop application (Python, PySide6): a virtual, interactive museum of the main concepts and methods of an
undergraduate numerical methods course, for graduated professionals who work with simulation (structural FEA, e.g.
Ansys) and want to revisit the methods and reconnect them to finite element practice. Not a complete course, not an
exercise platform, no obligatory path. The chapter order tells the mathematical journey that makes a finite element
solver possible: linear systems → roots (Newton) → least squares → interpolation → numerical integration → ODEs;
floating point and splines are not in the app. Series: this app → an app on Quarteroni → CAE Fundamentals
(github.com/cassiomura/CAE-Fundamentals).

The window opens on a **cover**, the map of the six chapters. Each chapter has a dominant interactive laboratory.
"View code" opens one small unit of the actual Python beside it (below in a narrow window); optional functions
open on demand. It is a curiosity, not a programming lesson or a theory course. Theory subpages, their cards and
the "In the journey" footer are removed from the public navigation. A verified Humes topic in the code panel
points to deeper study. The preserved **"FEA application"** pages become accessible only with "Show FEA applications",
off at launch, shared across chapters for this session only. Everything runs in IEEE double.

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984.

## Chapters (app order; internal keys and folders keep the book's numbers)
| App | Key | Subject | The Overview lab | Optional code units | Optional FEA page |
|---|---|---|---|---|---|
| 1 | 3 | `linear_systems` | understand (drag a line, matrix always visible), methods (elimination, PA = LU, Cholesky, reused factors), conditioning (A(ε), relative data/solution change and κ₂ visible in the figure) | elimination; LU; Cholesky; condition number | K u = F of a bar: supports, load cases, a weak spring |
| 2 | 2 | `roots` | permanent fixed-point/Newton comparison on x³ − 2x − 5 = 0; shared dragged x₀, final root error, iterations and stop reason; residual-based stopping | fixed-point iteration; Newton's update | a two-bar truss, updated or frozen tangent |
| 3 | 4 | `least_squares` | fit five points (symbolic residual squares), approximate x² on [0, 1] by a moved line, or automatically find the best approximation with 1/2/3 monomial or orthogonal functions | curve combination; normal equations; inner products; orthogonal coefficients | element stresses of a bar fitted by a nodal field |
| 4 | 5 | `interpolation` | Runge through n nodes: polynomial, lines, Hermite; interior nodes move along f, fixed endpoints, no crossing; custom distribution and keyboard selection | barycentric evaluation; linear pieces; Hermite pieces | a tapered bar and a cantilever beam from shape functions |
| 5 | 6 | `integration` | selected rule; complete signed Gauss contribution rectangles with widths equal to mapped weights; three errors visible inside the figure at the same m | trapezoids; Simpson; Gauss sum, optional points/weights | a Q4 element, full and reduced integration |
| 6 | 7 | `ode` | Euler/RK4 on y′ = −λy, a curve/legend click selects a method, h/rate/error/stability; no step inspector | Euler step; RK4 step; optional march and factors | one mode under Euler, RK4, central difference and trapezoidal rule |

A chapter's files carry its subject: the core `<subject>.py`, the labs `explorers/<subject>*.py`, the pages
`gui/pages_<subject>.py`, the cases `cases/ch<key>_<subject>/` (the lab keys, lab texts and lab tests of chapter 1 say
`linear`; a lab's texts start with its own short name, as `lab.quad.`). Comparisons live in laboratories. Heun and implicit Euler remain internal numerical/validation examples, without a theory-page route.
Chapter 6's FEA page was written from a structural dynamics book (Alves Filho: items 4.12.4 to 4.12.6 and chapter 3
were read; Houbolt, Newmark and Wilson are only named there): cite only what was read.

## Commands
Always `python -m ...` (on the author's machine the Scripts folder is not on PATH). Ask before installing packages or
changing a Python environment.
- `python -m pytest -p no:faulthandler` (all tests, 2 to 5 minutes; the option hides the harmless "Windows fatal
  exception" lines of the Qt tests; `-m "not gui"` skips the window tests, which CI skips anyway: no display there).
  Run the related tests while working, the whole suite once before each commit.
- One test: `python -m pytest tests/test_analysis.py -k Newton_bad_start -p no:faulthandler` (case tests are
  parametrized by the case's folder name)
- `python -m pip install -e ".[dev]"` (editable install with pytest, ruff, scipy; ask first). CI
  (`.github/workflows/tests.yml`) runs ruff then pytest on Windows, Python 3.11, with the newest packages
- `python -m ruff check .` (never `ruff format`: hand-aligned tables are part of the style)
- `python -m numerical_fundamentals` (the window). `run_app.py` and "Abrir Numerical Fundamentals.bat" open it without
  a terminal, from a private environment they prepare on the first run; the requirements are read from
  `pyproject.toml`, the one list of dependencies, each with the range that was tested.
- Windows only for now: the faces (Segoe UI, Cambria, Consolas) and the launcher assume it.

## Architecture
Two halves, kept apart by tests (`tests/test_package.py`): **what the window shows** and **what checks the cores**.

```
numerical_fundamentals/
    roots.py linear_systems.py least_squares.py      the readable cores: the code the window shows
    interpolation.py integration.py ode.py
    chapters.py  palette.py  cover.py                 the six chapters, the colours, the cover's pictures (no Qt)
    explorers/                                        the laboratories, without Qt
    gui/                                              the window: the only place that imports Qt
    i18n/                                             the texts in English and Português (Brasil)
    validation/                                       the book's cases run and checked; never loaded by the window
cases/<chapter folder>/<CASE>/case.toml               the worked examples of the book, and chapter.toml
```

Dependencies go one way: `gui` → `explorers` → cores; `validation` → cores; the cores import only each other, `math`
and NumPy. Numerical core, interface state and rendering stay separate. Every module opens with a docstring that
describes it: read it before changing the module, and keep it true.

### The cores
`roots` (fixed point, Newton, secant, Newton for systems), `linear_systems` (one `triangularize` reused by
elimination, Newton for systems and interpolation; PA = LU; Cholesky, which also solves the normal system of least
squares; the singular values by one-sided Jacobi rotations, κ₂ = σ_max/σ_min with no inverse, the scaled residual),
`interpolation`, `integration` (`legendre_rule(n)` is meant to be reused by the CAE solver; it finds the Legendre
roots with `roots.newton`), `least_squares`, `ode` (one function per step, returning y_(n+1) and the stages it
evaluated; `march` repeats a step N times; `implicit_euler_step` solves its equation with `roots.newton`;
`central_difference` and `trapezoidal` for M ü + C u̇ + K u = f). Plain functions on floats and NumPy arrays (NumPy
only as a container, never `numpy.linalg`), returning what they computed; no bookkeeping, no failure tests the book
does not teach. A method may live in the cores and the validation only (the secant): not every core has a public laboratory.

### The laboratories (`explorers/`, no Qt)
One module per chapter for the Overview's lab, `<subject>_pages.py` for the labs of its pages, `<subject>_fea.py` for
its FEA lab; `<subject>_pages.py` also retains internal experiments from the removed theory pages. `explorers.LABS` maps "<subject>.<name>" to the class, `lab_for(key)` makes one.
- `base.py`: `Control` (what the reader moves: values, buttons, a small slider after `shortcuts`, a check box),
  `style_axes`, `nearest`, the number formatters `sci` (rich text), `number`, `minus`.
- `lab.py`: `Lab`, the base of every laboratory. Only `state` and `draw` are obligatory; the other hooks, each with
  its docstring, cover the settings, the mouse and the keys, the commands (`Action`; `naming`, a command whose text
  names its next step; `link`, the contextual concept a command requests; `page_link()`, the code-panel access), the frames of a
  construction and what to read (`lead`, `metrics`, `note`, `caption`, `alert`, `notice`, `table`). Drawing helpers:
  `lab_axes`, `box`, `legend` (`LEGEND_SIZE`), `segment` (a tangent along a true slope), `outside` / `mark_clipping`
  (clipping shown, never silent), `fitted`.
- Reusable pieces live in a chapter's module; look there before writing one: `linear_systems.Sheet` (an axes laid
  out in pixels), `Factors` (a factorization kept while its matrix stays the same); `ode.draw_step`, `beyond`
  (values outside the window marked on the edge); `integration.drawn` (plain numbers for text on a figure).
- `numerical_fundamentals/cover.py`: the six pictures of the cover as marks (`Picture`, `Mark`), computed by the cores
  from the constants of the chapter's own lab.

### The window (`gui/`)
`chapter_pages._design_registry` registers only FEA documents; `MainWindow.show_page` gates every route.
`gui/lab_code.py` maps each active mode to `Reading` (primary function, related functions, title, note, verified
Humes reference). `CodePanel.show_reading` shows one source at a time; `LabView.changed` updates contextual code.
The left column is hidden until FEA is enabled. Narrow windows put code below the lab; chapter names shorten
to fit the toolbar, retaining full titles in tooltips.
- `chapter_pages.py`: documents as data. `ChapterDesign(chapter, Overview, pages)`; a registered `Page` is the
  FEA header and `Section`s of blocks `Prose`, `Bullets`,
  `Formula`, `Lab`, `Code`, `Chain`, `Expandable`, `Aside`. Every text has a stable key
  `page.<key>.<page>.<section>.<block id>` (ids are words, never positions); `CHAPTER_DESIGNS` registers the six
  `pages_<subject>.py`. `page_views.py` shows them (`OverviewView`, `DocumentView`).
- `lab_views.py`: `LabView` shows any `Lab`; `snapshot()` is its state. The note is the tooltip of the lamp, "Measures"
  opens the caption, `show_alert` writes on the figure's corner. Frames are played with a QTimer (`pace` scales them;
  a test sets 0) and stop on any other change.
- `widgets.py`: `TopicList` (Overview and enabled FEA), `CodePanel`, `PlotCanvas`.
  `code_notes.py`: `TOPIC_CODE`, real function groups and their described parts, anchored to a piece of a line (a test
  checks every anchor). `prose.py` typesets the plain notation of the texts (x_n, h^(n+1), f').
- `cover.py`: `CoverView`, six `ChapterTile`s, the `AboutSheet` (the author and the reference book). A tile's sentence
  (`cover.role.<key>`) states the problem the chapter answers, never a promise the experiment does not keep; tiles have no theory topic list.
- `main_window.py`: `MainWindow` stacks the cover and the chapter (column, page, code panel); `lab_states` and
  `scroll_states` keep each page's labs and scroll between pages, chapters and languages. No status bar: the log opens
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

## Rules
- No black boxes: each method is implemented explicitly, with the book's names and symbols, citing its section in the docstring (never an invented section or reference). NumPy/SciPy routines appear only in `tests/` and in `validation/library.py`; SciPy is optional. Never form an explicit inverse to solve a system.
- The cores are the main part of the project: faithful to the book's idea, easy to read for someone who knows a little Python (pseudocode-like, self-explanatory, no comments; not the shortest, not the most efficient). The code panel shows them without docstrings; their parts are described in `gui/code_notes.py`. Ruff's B007/B905 are off for the core modules.
- Algorithms stay general and reusable (e.g. Gauss-Legendre points for any n, computed, not tabulated). Concrete FEA content (stiffness matrices, shape functions, Bᵀ D B, M ü + C u̇ + K u = f) belongs on the chapter's FEA page, computed by the app, not hard-coded from pictures.
- Every number shown is computed: define each measure (error, residual, evaluations, steps, factorizations); a sampled maximum is called a sampled maximum; operation counts are never presented as measured times; check the example for symmetries or special exactness that change its reading. Keep apart: error and residual; absolute and relative, local and global error; conditioning of the problem and stability of the algorithm; stability and accuracy; degree of interpolation and of exactness. Never claim that nodal values are exact, stresses continuous between elements, every stiffness matrix fit for Cholesky, a factorization reusable after any change, reduced integration always good, every implicit method unconditionally stable, or a small residual a small error.
- Graphics represent the computation implemented: no smoothing that invents values, no areas that are not the rule, reference / approximation / samples / auxiliary constructions distinguished, clippings and scale changes indicated. No animation of computed curves (intermediate frames would be curves nobody computed); frames that reveal the stages of one computed construction are fine.
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with a short neutral reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference. Tolerance 0 means every printed digit agrees (`analysis._matches`). Three note kinds: `verified`, `known_difference`, `expected_failure`; `tests/test_analysis.py` checks every case against its note. At most five cases per chapter.
- Every main lab mode has a real code reading (`gui/lab_code.py`), and every validation case remains the example or a variant of exactly one validation topic (`tests/test_labs.py`, `tests/test_gui_data.py`, `tests/test_cases.py`). When a change alters these requirements, change the tests deliberately with it, never delete a check silently.
- Adding a method: the core in its chapter module, a record in `validation/records/`, `cases.METHOD_PROBLEMS`, `METHOD_PARAMETERS`, `METHOD_REQUIRES` (+ `PROBLEM_KEYS` and `build_problem` for a new problem kind), `analysis.METHODS`, `library.CHECKS`, a case folder, and a validation topic or variant in `chapter.toml`; a method exposed in a main lab has its reading in `gui/lab_code.py` and its notes in `code_notes.TOPIC_CODE`.
- Look: dark charcoal theme, cyan the main accent, discreet extra colours to tell methods apart, surfaces told apart by tone and not by borders, generous spacing, large plots, no decoration; keyboard navigation and contrast. Colours live in `palette.py` and `gui/style.py`: one meaning per colour across a chapter's plots. Computer Modern for formulas, VS Code's Dark+ for the code panel; legends as large as the controls, the reference curve light and wide under the method's colour.
- Two languages for what the reader reads, English and Português (Brasil) (a box at the right end of the chapter bar; remembered in QSettings; English the default, `i18n.DEFAULT_LANGUAGE`); code, identifiers, comments, commit messages and the log stay English, and Portuguese letters appear in no `.py` file of the package but the name of the language (`tests/test_i18n.py`). The decimal point stays a point in both. No interface text in a widget. Every new or changed text comes with its Portuguese, in the book's vocabulary (condensação pivotal, termos independentes, mal condicionado, "cota" for a bound): the procedure and the vocabulary are in `.claude/skills/translate-topic/SKILL.md` (a skill for Claude Code, a file to read for any other agent).
- Notation follows the international literature, consistent between formulas, plots and code. Symbols fixed (one meaning per symbol): `ε_mach` = 2⁻⁵² (`sys.float_info.epsilon`); `x*` a reference solution, `x̂` a computed one, `x̃` the solution of a perturbed system; `E` Young's modulus only (chapter 3's integrated squared error is `‖f − g‖²`, chapter 6's largest error `e_max`); `r` the root of chapter 2. Kept on purpose, the usual symbol of each field: `R` (force residual in chapter 2, amplification factor in chapter 6), σ, κ, h, q, k, P, L.
- Conventions (as CAE Fundamentals): snake_case modules and functions, PascalCase classes, the file header banner (copy it from any module), type hints with `np.ndarray`, files opened with an explicit `encoding` (TOML in binary mode), `CHANGELOG.md` in Keep a Changelog format, version only in `numerical_fundamentals/__init__.py`.
- What is published: nothing personal, private or secret in a tracked file or a commit message; no file of another author without its licence (the icons are the project's own; no font is bundled). The window never reaches the network (its one link, the author's profile on the About sheet, opens in the browser) and writes nothing but its settings (`tests/test_repository.py`).
- Ask the user about every relevant mathematical or numerical choice instead of deciding it silently. Software architecture is decided, explained briefly and listed for veto. Other questions only when indispensable information is missing; routine reversible decisions are taken and reported. Report at the end: what was implemented, how it was validated, which concrete limitations remain.

## Content rules decided by the user (they refine the guides)
- **Laboratory first** (2026-10-13): the chapter is an interactive installation. Controls change real mathematics.
  The book carries theory; enough explanation of data, measures and limitations stays to read the experiment.
- **Code as curiosity**: "View code" opens a panel alongside the same lab, with one actual method/function first,
  a short explanation and interactive line notes; related real functions open on demand. Small means a small reading
  unit, never a shortened or illustrative algorithm different from the computation. No rendering/control plumbing.
  Opening code preserves state; an active method/mode change updates it; the language changes with the window.
- **No theory navigation**: no fundamentals subpages or cards, no topics on cover tiles, no "In the journey" text.
  The old page declarations and their standalone labs remain internal reference data, with no public route.
  `CHAPTER_DESIGNS` registers Overview and only the optional FEA document. Validation topics/cases stay independent.
- **Temporary MEF access**: "Show FEA applications" defaults off and reveals the six preserved FEA pages together.
  It is session-only, never QSettings. Turning it off while on FEA returns to the preserved main lab. The future
  CAE connection is a separate task. Ctrl+Shift+F also toggles access.
- **Concise**: the laboratory is complete without opening code or the book. One purpose sentence above it; the note
  is a lamp tooltip (click/Enter also shows it), "Measures" is closed initially, no unnecessary visible paragraph.
  Measures central to an experiment are prominent in its figure, not duplicated in the strip. No questionnaires.
- **Few controls**: values worth visiting first as buttons, other values on small sliders. Direct manipulation and
  a keyboard alternative. "Fit to the curve" indicates a following scale, otherwise clipping is visible.
- **Specific experiments**: epsilon is the matrix parameter, not machine epsilon; delta is relative change of b.
  The sensitive perturbation direction is stated. Roots compare both methods, display true root error against the
  known reference and retain residual stopping. Basis exploration always computes the optimum; changing basis of
  the same space preserves the best curve/error to rounding. Nodes move only in the interior, along f; an attempted
  crossing/coincidence is rejected, without inventing a numerical separation threshold. Gauss rectangles have
  signed areas W_i f(x_i), may extend beyond the interval, and are identified as contributions, not a partition.
  EDO Overview has no "Examine a step" inspector.
- **Graphics**: fit-point squares share one display scale so areas are proportional to r_i²; horizontal widths
  encode residuals, not intervals in x. Function approximation has no such squares. Computational plots otherwise
  keep their actual values and coordinates, clipping and scales declared. No animation of solution curves.
- **References**: cover About lists Humes; each reading points to a verified Humes chapter/topic/page. Do not invent
  a section or imply the book covers an extension such as Cholesky or the cubic Hermite lab. No additional books or
  courses without the user's choice. Alves Filho is not named in the window (core docstrings retain attribution).

## Working on the project
- Work on a branch, never directly on `main`; commit only when the user asks, push only `main`. If two chats run at the same time, each uses its own git worktree.
- A change to a chapter stays in that chapter: `cases/<folder>/`, its core, its `validation/records/` module, its `explorers/` modules, its pages (`gui/pages_<subject>.py`), its entries in `gui/code_notes.py` and `validation/library.py`, and its locale files (`content_<subject>.json`, `explorer_*.json`). A shared piece (`explorers/lab.py`, `gui/lab_views.py`, `gui/page_views.py`, the theme) is changed for all six chapters and tested on all six.
- A change that must not alter the window is proved by portraits: `prototypes/portraits.py` (private) saves every page in both languages, rendered off screen at a fixed scale, and compares two sets pixel by pixel.
- Before a version is shared: `prototypes/clean_copy.sh` (private) takes what a commit would publish, builds a fresh environment with the newest packages and runs ruff and the whole suite there (a library removes names between versions, and the development environment does not show it).
- What must outlive a session is written here (a rule, a gotcha) or in `CLAUDE.local.md` (the user, the state), never only in a tool's own memory: another agent would not see it.
- At the end: update "Chapters" above if the content changed, `CHANGELOG.md`, and the State in `CLAUDE.local.md`.

## Findings that shape the design
- The book computes in decimal floating point with t significant digits (t = 2 to 4; 8 in book chapter 6). In double most of its printed tables still agree digit by digit; where its arithmetic changed a printed digit the case is a known difference.
- Book misprints found so far (kept as known differences or documented in tests): book ch. 3 Table 1.1 M₈; book ch. 4 Ex. 3.1 takes cos 4.5 as positive; book ch. 6 Simpson bound 2.792528e-6 for 2.7925314e-6.

## Gotchas
- An edit script with backslashes (LaTeX: `\frac`, `\neq`; `\n` in strings) or triple quotes is written to a file, never passed through a shell heredoc (Git Bash collapses `\\` and turns `\f`, `\v`, `\n` into control characters; `test_no_control_characters_in_the_sources` catches it). Run it with `PYTHONUTF8=1`; the console is cp1252, so print to a file and read it. A scratch script must not have the name of a standard module (one called "numbers" broke `import numpy`).
- The working copy is CRLF, the repository LF. An edit script that reads with `read_text` and writes the text back turns a file into LF (`sed -i` too): read the bytes, replace `\r\n` by `\n`, edit, and write back the line endings the file had. `git checkout <file>` to undo a bad edit also throws away every earlier uncommitted edit of that file.
- Windows PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM, which tomllib refuses: edit TOML files with Python or the editor tools.
- An environment under a long folder path fails to install PySide6 (Windows' limit of 260 characters; 6.12 has files 151 characters deep): the launcher uses `%LOCALAPPDATA%/NumericalFundamentals`, a test environment a short path too. The Python of the Microsoft Store redirects that folder into a long one of its own: `run_app.py` refuses it.
- Python 3.12 made `sum()` more accurate: the cores give other last bits than on 3.11. Never test what rounding decides (a factorization at κ beyond 1/ε_mach).
- Never `splitter.setSizes` with the hidden code panel: it keeps width 0 when it opens.
- matplotlib's mathtext has no `\big`, `\Big` or `\tfrac`: use `\left( \right)` and `\frac`. Computer Modern (`cmr10`) has no accented letters in plain text: give a fallback family. Labels drawn with subscripts use mathtext (`$y_{n+1}$`).
- In `gui/style.py` the module `palette` is imported as `manim` (its hues came from there): the function `palette(theme)` builds the QPalette.
- Caches keyed by text must include the language. `clear_layout` leaves widgets alive until the event loop runs: tests that read labels filter with `isVisibleTo(window)`.
- Qt `offscreen` has no fonts (tofu boxes in captures): capture with the real platform (`Qt.WA_DontShowOnScreen` keeps the window off the screen; `QT_ENABLE_HIGHDPI_SCALING=0` fixes the scale, which otherwise follows the screen).
- Qt style sheets drop a rule with an invalid selector without a word (`QSlider:focus::handle` made the whole slider a filled bar): style one sub-control per rule. Never `.upper()` a text with Greek letters: σ becomes Σ.
- The labels of a lab (note, caption, metric, tip) are rich text: a `<` starts a tag and eats the rest (write "k below j" in words). Text drawn on a figure is plain: no `base.sci` (it writes `<sup>`), a subscript is a Unicode one (σₕ). A text with parameters goes through `str.format`: no literal braces in it.
- Before writing or changing a lab, read the end of the docstring of `explorers/lab.py`: where a lab with a panel at the right says its alert, the top margin a legend needs, the names a new hook must not take.
- A timer belongs to the widget it calls: `QTimer(widget, singleShot=True)`, never `QTimer.singleShot(ms, lambda: widget...)`, which fires after the widget is gone (a page replaced in the same turn of the event loop): the log would open for nothing. matplotlib's own `draw_idle` does exactly that; `widgets.forget_pending_draw` answers it.
- Window tests take `qt_app` and `discard` from `tests/conftest.py`: a window is destroyed at the end of its test, not only closed (a closed window stays alive, every later window styles it again: the suite took 19 minutes instead of 1).
- New widgets of a page are not `isVisibleTo(window)` until the event loop runs: window tests call `processEvents()` first. A QTimer restarted in a loop (`setInterval`) never fires: wait for frames by time. `hasFocus()` needs the active window, which a test run in the background does not have: a test of keyboard navigation reads `focusWidget()` and sends a `QFocusEvent` itself (`tests/test_cover.py`).