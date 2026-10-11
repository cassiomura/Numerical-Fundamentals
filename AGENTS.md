# AGENTS.md

The instructions of this repository for any coding agent. `CLAUDE.md` only imports this file, so Claude Code, Codex and
the others read one text: change a rule here, never in a copy. Keep it under 31 500 bytes (Codex stops reading at
32 KiB; `tests/test_repository.py` checks it): detail belongs in the docstring of the module it describes.

Status (2026-10-11): the application is finished, version 0.1.0, about to be shared as a first beta (Windows): a cover
and six chapters, bilingual (English / Português). This file describes the result, not the way there (`CHANGELOG.md`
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
   user's later decisions (2026-10-08 to 2026-10-11) and prevail over a guide or over §0 to §13 of the directive.

## What this project is
A desktop application (Python, PySide6): a virtual, interactive museum of the main concepts and methods of an
undergraduate numerical methods course, for graduated professionals who work with simulation (structural FEA, e.g.
Ansys) and want to revisit the methods and reconnect them to finite element practice. Not a complete course, not an
exercise platform, no obligatory path. The chapter order tells the mathematical journey that makes a finite element
solver possible: linear systems → roots (Newton) → least squares → interpolation → numerical integration → ODEs;
floating point and splines are not in the app. Series: this app → an app on Quarteroni → CAE Fundamentals
(github.com/cassiomura/CAE-Fundamentals).

The window opens on a **cover**, the map of the six chapters. A chapter has an **Overview** with a dominant
interactive lab, two or three **fundamentals** pages (each opens from the lab's experiment, then operation,
formulation, hypotheses, error/cost/stability, limitations: theory lives here), and its own **"FEA application"**
page (the chain field → numerical operation → element contribution → global system → interpreted result; no
product-specific claim without a verifiable reference). Everything runs in IEEE double.

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984.

## Chapters (app order; internal keys and folders keep the book's numbers)
| App | Key | Subject | The Overview lab | Fundamentals pages | FEA page |
|---|---|---|---|---|---|
| 1 | 3 | `linear_systems` | a 2 × 2 system in three stages: understand (drag a line), methods (elimination frame by frame, PA = LU, Cholesky, factors reused), assess (the family A(ε), κ₂, the scaled residual) | LU with pivoting; Cholesky; Conditioning (Hilbert as an expandable) | K u = F of a bar: supports, load cases, a weak spring |
| 2 | 2 | `roots` | x³ − 2x − 5 = 0, one method at a time (Newton first), x₀ dragged, a slider walks the run stage by stage, Animate; Compare methods on demand | Fixed point; Newton (Newton for systems inside it) | a two-bar truss, updated or frozen tangent |
| 3 | 4 | `least_squares` | x² on [0, 1] against a line moved by sliders, handles or keys; three free modes sharing the line: fit five points, approximate on the interval, explore the basis | Fitting points; Approximating functions; Orthogonal bases (Gram, QR and conditioning inside it) | element stresses of a bar fitted by a nodal field |
| 4 | 5 | `interpolation` | Runge's function through n nodes: one polynomial (equally spaced or Chebyshev nodes), lines, Hermite pieces; "Fit to the curve" | Polynomial interpolation; Error and reliability; Hermite | a tapered bar and a cantilever beam from shape functions |
| 5 | 6 | `integration` | one plot, the rule chosen; the three errors at the same m in the strip | Trapezoids and Simpson; Gauss-Legendre (Legendre inside it) | a Q4 element, full and reduced integration |
| 6 | 7 | `ode` | y′ = −λy on [0, 4], Euler and RK4 on one plot; a click on a curve or its legend name examines one method; Examine a step on demand | Euler; Runge-Kutta (Heun inside it); Accuracy and stability (stiffness and implicit Euler inside it) | M ü + C u̇ + K u = f in time: one mode under Euler, RK4, the central difference method and the trapezoidal rule |

A chapter's files carry its subject: the core `<subject>.py`, the labs `explorers/<subject>*.py`, the pages
`gui/pages_<subject>.py`, the cases `cases/ch<key>_<subject>/` (the lab keys, lab texts and lab tests of chapter 1 say
`linear`; a lab's texts start with its own short name, as `lab.quad.`). No chapter has a "Compare" entry: each
comparison lives in a laboratory. Only on pages, declared there as extra examples: Heun and the implicit Euler method.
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
does not teach. A method may live in the cores and the validation only (the secant): not every core has a page.

### The laboratories (`explorers/`, no Qt)
One module per chapter for the Overview's lab, `<subject>_pages.py` for the labs of its pages, `<subject>_fea.py` for
its FEA lab; `explorers.LABS` maps "<subject>.<name>" to the class, `lab_for(key)` makes one.
- `base.py`: `Control` (what the reader moves: values, buttons, a small slider after `shortcuts`, a check box),
  `style_axes`, `nearest`, the number formatters `sci` (rich text), `number`, `minus`.
- `lab.py`: `Lab`, the base of every laboratory. Only `state` and `draw` are obligatory; the other hooks, each with
  its docstring, cover the settings, the mouse and the keys, the commands (`Action`; `naming`, a command whose text
  names its next step; `link`, the page a command opens; `page_link()`, the contextual link), the frames of a
  construction and what to read (`lead`, `metrics`, `note`, `caption`, `alert`, `notice`, `table`). Drawing helpers:
  `lab_axes`, `box`, `legend` (`LEGEND_SIZE`), `segment` (a tangent along a true slope), `outside` / `mark_clipping`
  (clipping shown, never silent), `fitted`.
- Reusable pieces live in a chapter's module; look there before writing one: `linear_systems.Sheet` (an axes laid
  out in pixels), `Factors` (a factorization kept while its matrix stays the same); `ode.draw_step`, `beyond`
  (values outside the window marked on the edge); `integration.drawn` (plain numbers for text on a figure).
- `numerical_fundamentals/cover.py`: the six pictures of the cover as marks (`Picture`, `Mark`), computed by the cores
  from the constants of the chapter's own lab.

### The window (`gui/`)
- `chapter_pages.py`: pages as data. `ChapterDesign(chapter, Overview, pages)`; a `Page` is a header and `Section`s
  (observe / experiment / explain on a fundamentals page, none on the FEA page) of blocks `Prose`, `Bullets`,
  `Formula`, `Lab`, `Code`, `Chain`, `Expandable`, `Aside`. Every text has a stable key
  `page.<key>.<page>.<section>.<block id>` (ids are words, never positions); `CHAPTER_DESIGNS` registers the six
  `pages_<subject>.py`. `page_views.py` shows them (`OverviewView`, `DocumentView`).
- `lab_views.py`: `LabView` shows any `Lab`; `snapshot()` is its state. The note is the tooltip of the lamp, "Measures"
  opens the caption, `show_alert` writes on the figure's corner. Frames are played with a QTimer (`pace` scales them;
  a test sets 0) and stop on any other change.
- `widgets.py`: `TopicList` (an item's own text stays "01   Title" for tests), `CodePanel`, `PlotCanvas`.
  `code_notes.py`: `TOPIC_CODE`, each page's cores and their described parts, anchored to a piece of a line (a test
  checks every anchor). `prose.py` typesets the plain notation of the texts (x_n, h^(n+1), f').
- `cover.py`: `CoverView`, six `ChapterTile`s, the `AboutSheet` (the author and the reference book). A tile's sentence
  (`cover.role.<key>`) states the problem the chapter answers, never a promise the pages do not keep; the
  fundamentals on a tile are the titles of its pages.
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
`chapter.toml` (`[[topics]]`: a page's name, its example case and its variants) ties every case to one page.

## Rules
- No black boxes: each method is implemented explicitly, with the book's names and symbols, citing its section in the docstring (never an invented section or reference). NumPy/SciPy routines appear only in `tests/` and in `validation/library.py`; SciPy is optional. Never form an explicit inverse to solve a system.
- The cores are the main part of the project: faithful to the book's idea, easy to read for someone who knows a little Python (pseudocode-like, self-explanatory, no comments; not the shortest, not the most efficient). The code panel shows them without docstrings; their parts are described in `gui/code_notes.py`. Ruff's B007/B905 are off for the core modules.
- Algorithms stay general and reusable (e.g. Gauss-Legendre points for any n, computed, not tabulated). Concrete FEA content (stiffness matrices, shape functions, Bᵀ D B, M ü + C u̇ + K u = f) belongs on the chapter's FEA page, computed by the app, not hard-coded from pictures.
- Every number shown is computed: define each measure (error, residual, evaluations, steps, factorizations); a sampled maximum is called a sampled maximum; operation counts are never presented as measured times; check the example for symmetries or special exactness that change its reading. Keep apart: error and residual; absolute and relative, local and global error; conditioning of the problem and stability of the algorithm; stability and accuracy; degree of interpolation and of exactness. Never claim that nodal values are exact, stresses continuous between elements, every stiffness matrix fit for Cholesky, a factorization reusable after any change, reduced integration always good, every implicit method unconditionally stable, or a small residual a small error.
- Graphics represent the computation implemented: no smoothing that invents values, no areas that are not the rule, reference / approximation / samples / auxiliary constructions distinguished, clippings and scale changes indicated. No animation of computed curves (intermediate frames would be curves nobody computed); frames that reveal the stages of one computed construction are fine.
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with a short neutral reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference. Tolerance 0 means every printed digit agrees (`analysis._matches`). Three note kinds: `verified`, `known_difference`, `expected_failure`; `tests/test_analysis.py` checks every case against its note. At most five cases per chapter.
- Every page of the fundamentals has its labs and its code (`TOPIC_CODE`), and every case is the example or a variant of exactly one page (`tests/test_labs.py`, `tests/test_gui_data.py`, `tests/test_cases.py`). When a change alters these requirements, change the tests deliberately with it, never delete a check silently.
- Adding a method: the core in its chapter module, a record in `validation/records/`, `cases.METHOD_PROBLEMS`, `METHOD_PARAMETERS`, `METHOD_REQUIRES` (+ `PROBLEM_KEYS` and `build_problem` for a new problem kind), `analysis.METHODS`, `library.CHECKS`, a case folder, and a topic or a variant in the chapter's `chapter.toml` (a new topic needs its page; a variant does not); the page that shows the idea has its entry in `code_notes.TOPIC_CODE`.
- Look: dark charcoal theme, cyan the main accent, discreet extra colours to tell methods apart, surfaces told apart by tone and not by borders, generous spacing, large plots, no decoration; keyboard navigation and contrast. Colours live in `palette.py` and `gui/style.py`: one meaning per colour across a chapter's plots. Computer Modern for formulas, VS Code's Dark+ for the code panel; legends as large as the controls, the reference curve light and wide under the method's colour.
- Two languages for what the reader reads, English and Português (Brasil) (a box at the right end of the chapter bar; remembered in QSettings; English the default, `i18n.DEFAULT_LANGUAGE`); code, identifiers, comments, commit messages and the log stay English, and Portuguese letters appear in no `.py` file of the package but the name of the language (`tests/test_i18n.py`). The decimal point stays a point in both. No interface text in a widget. Every new or changed text comes with its Portuguese, in the book's vocabulary (condensação pivotal, termos independentes, mal condicionado, "cota" for a bound): the procedure and the vocabulary are in `.claude/skills/translate-topic/SKILL.md` (a skill for Claude Code, a file to read for any other agent).
- Notation follows the international literature, consistent between formulas, plots and code. Symbols fixed (one meaning per symbol): `ε_mach` = 2⁻⁵² (`sys.float_info.epsilon`); `x*` a reference solution, `x̂` a computed one, `x̃` the solution of a perturbed system; `E` Young's modulus only (chapter 3's integrated squared error is `‖f − g‖²`, chapter 6's largest error `e_max`); `r` the root of chapter 2. Kept on purpose, the usual symbol of each field: `R` (force residual in chapter 2, amplification factor in chapter 6), σ, κ, h, q, k, P, L.
- Conventions (as CAE Fundamentals): snake_case modules and functions, PascalCase classes, the file header banner (copy it from any module), type hints with `np.ndarray`, files opened with an explicit `encoding` (TOML in binary mode), `CHANGELOG.md` in Keep a Changelog format, version only in `numerical_fundamentals/__init__.py`.
- What is published: nothing personal, private or secret in a tracked file or a commit message; no file of another author without its licence (the icons are the project's own; no font is bundled). The window never reaches the network (its one link, the author's profile on the About sheet, opens in the browser) and writes nothing but its settings (`tests/test_repository.py`).
- Ask the user about every relevant mathematical or numerical choice instead of deciding it silently. Software architecture is decided, explained briefly and listed for veto. Other questions only when indispensable information is missing; routine reversible decisions are taken and reported. Report at the end: what was implemented, how it was validated, which concrete limitations remain.

## Content rules decided by the user (they refine the guides)
- **A museum, not a course** (directive §14): a chapter is an installation; the visitor handles an experiment, watches the mathematics behave and chooses how deep to go. The Overview lab is the didactic core: every fundamentals topic is seen at work in it (a mode or a selector is enough) and its page opens from that experiment; a topic the lab does not show is connected to it or is not a topic. Before adding: a subtopic, "which behaviour of the main lab does it explain?"; a control, "which mathematical discovery does it allow?"; more theory, "does it help to read the experiment, or does it belong to a reference?". These guide the work and never appear in the interface.
- **Concise**: a whole chapter reads in 5 to 10 minutes for an FEA professional (`tests/test_labs.py` counts the words of its pages: at most about 2300, expandable details included). Concise is not superficial: what stays is what explains something the visitor could observe.
- **A fundamentals page** reads observe → experiment → explain, with no "apply" step: every application to finite elements goes on the chapter's "FEA application" page. It opens with a `Prose("lab", ...)`: "In the laboratory, [what was done], [what was seen, with the numbers of the lab's opening state]. [The question of the page]", 2 or 3 sentences, about 60 words (a test checks that every fundamentals page has it). No page refers to another by position ("page 3") or supposes it was read.
- **No book examples on the pages.** A page's lab keeps, when possible, the example, notation, colours and names of the Overview lab; another example enters only to show a hypothesis or a limitation, and the page says so (`Prose("context", ...)`). The book's cases are the validation of the cores and are not shown in the window.
- **Little visible text around a lab.** ONE sentence above it (`Overview.lead`: the problem of the chapter). The lab's note is the tooltip of the lamp (a click or Enter shows it too); the caption opens with "Measures" and is closed at first; the cards are the page's number, icon and name only. No visible sentence that a tooltip or an on-demand panel can carry; what the visitor must see to act (a hint to drag, a state of the method) is drawn on the figure.
- **Few controls**: no "Details" row, no "reference scale" command; one "Fit to the curve" toggle (off: the stable scale with the clipping alert; on: the window follows the curve, said on the plot). The values worth visiting come first as buttons (5, 11, 21), the slider for the others is small and quiet. The main command of a lab is its largest control; a run is walked with a slider, not by clicking step after step. Sliders and direct manipulation for real mathematical quantities; no questionnaires, no predictions asked.
- **Contextual access** in every main lab: `page_link()` among its actions, `Lab.link` (the page for the present state) and `Lab.naming` (its words, the concept's name: "Understand Euler", "How does Cholesky work?"). The lab's state is kept on the way there and back.
- **"In the journey"**: `Overview.journey`, one line at the foot of the Overview. Asides to other chapters are titled "Link with chapter n". No closing synthesis at the end of chapter 6.
- **References**: one list on the cover's About sheet, for now the reference book alone and the results the pages take from it (`cover.book_cited`); other books or courses enter only when the user names them. Never an invented reference, link, edition or section; no citation of a book's section inside the prose. The structural dynamics book (Alves Filho) is not named in the window for now (the docstrings of `ode.central_difference` and `ode.trapezoidal` cite it).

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