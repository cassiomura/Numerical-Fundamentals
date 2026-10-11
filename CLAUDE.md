# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Status (2026-10-11): the application is finished: a cover and six chapters, bilingual (English / Português). Two
audits were done on it, content (branch `content-audit`) and code and architecture (branch `code-audit`); this file
describes the result, not the way there (`CHANGELOG.md` and the git history keep that). Private state and next
steps: `CLAUDE.local.md`.

## Governing documents (read first, in this order of authority)
1. **The chapter design guide** of the chapter being worked on (`docs/chapter_guides/<n>_<chapter>.md`, private; n is
   the app's chapter number). It complements the master directive and prevails over it in a conflict.
2. **The master directive** (`docs/master_directive.md`, private, in Portuguese; imported by `CLAUDE.local.md`): the
   identity of the project (audience, progressive disclosure, navigation, layout, the "FEA application" page, the
   competence of each chapter, professional cautions, results, graphics, validation, delivery format). Cited as
   "directive §n". Its §14 (the museum identity, the lab as the core of the chapter, how a subpage opens, contextual
   access, references) is later than the six guides: on those subjects it prevails over a guide written before it.
3. **This file**: the codebase, its rules and gotchas. Where a rule here conflicts with 1 or 2, 1 and 2 win; fix the
   rule here in the same change.

## What this project is
A desktop application (Python, PySide6): a virtual, interactive museum of the main concepts and methods of an
undergraduate numerical methods course, for graduated professionals who work with simulation (structural FEA, e.g.
Ansys) and want to revisit the methods and reconnect them to finite element practice (directive §0, §14.1). Not a
complete course, not an exercise platform, not a learning centre with an obligatory path. The chapter order tells
the mathematical journey that makes a finite element solver possible: linear systems → roots (Newton) → least squares
→ interpolation → numerical integration → ODEs; floating point and splines are not in the app. Series: this app → an
app on Quarteroni → CAE Fundamentals (github.com/cassiomura/CAE-Fundamentals).

The window opens on a **cover**, the map of the six chapters. Each chapter (directive §2–§4, §14) has an **Overview**
with a dominant interactive lab (few controls, a compact results strip, an access to each fundamental beside what it
explains, cards to the fundamentals), **fundamentals** pages (each opens from the lab's experiment, then operation,
formulation, hypotheses, error/cost/stability, limitations; theory lives here), and its own **"FEA application"**
page (the concrete chain field → numerical operation → element contribution → global system → interpreted result; no
product-specific claims without a verifiable reference). Everything runs in IEEE double.

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984. Private
reference material (copyrighted PDFs, notes, design records) lives in git-ignored folders described in
`CLAUDE.local.md`; nothing from them is committed.

## Chapters (app order; internal keys and folders keep the book's numbers)
| App | Key | Chapter | Core, explorers, pages | The Overview lab | Fundamentals pages | FEA page |
|---|---|---|---|---|---|---|
| 1 | 3 | Linear systems | `linear_systems`, `explorers/linear_systems*.py`, `pages_linear_systems` | a 2 × 2 system in three stages: understand (drag a line), methods (elimination frame by frame, PA = LU with "Swap the equations", Cholesky, factors reused), assess (the family A(ε), κ₂, the scaled residual) | LU with pivoting; Cholesky; Conditioning (Hilbert as an expandable) | K u = F of a bar: supports, load cases, a weak spring |
| 2 | 2 | Roots of equations | `roots`, `explorers/roots*.py`, `pages_roots` | x³ − 2x − 5 = 0, one method at a time (Newton first), x₀ dragged, a slider walks the run stage by stage, Animate; Compare methods on demand | Fixed point; Newton (Newton for systems inside it) | a two-bar truss, updated or frozen tangent |
| 3 | 4 | Least squares | `least_squares`, `explorers/least_squares*.py`, `pages_least_squares` | x² on [0, 1] against a line moved by sliders, handles or keys; three free modes sharing the line: fit five points, approximate on the interval, explore the basis | Fitting points; Approximating functions; Orthogonal bases (Gram, QR and conditioning inside it) | element stresses of a bar fitted by a nodal field |
| 4 | 5 | Interpolation | `interpolation`, `explorers/interpolation*.py`, `pages_interpolation` | Runge's function through n nodes: one polynomial (equally spaced or Chebyshev nodes), lines, Hermite pieces; "Fit to the curve" | Polynomial interpolation; Error and reliability; Hermite | a tapered bar and a cantilever beam from shape functions |
| 5 | 6 | Numerical integration | `integration`, `explorers/integration*.py`, `pages_integration` | one plot, the rule chosen; the three errors at the same m in the strip | Trapezoids and Simpson; Gauss-Legendre (Legendre inside it) | a Q4 element, full and reduced integration |
| 6 | 7 | ODEs | `ode`, `explorers/ode*.py`, `pages_ode` | y′ = −λy on [0, 4], Euler and RK4 on one plot; a click on a curve or its legend name examines one method; Examine a step on demand | Euler; Runge-Kutta (Heun inside it); Accuracy and stability (stiffness and implicit Euler inside it) | M ü + C u̇ + K u = f as a system in time: one mode under Euler, RK4, the central difference method and the trapezoidal rule |

No chapter has a "Compare" entry: each comparison lives in a laboratory. Still only on pages, declared there as extra
examples: Heun and the implicit Euler method. Chapter 6's FEA page was written from `Knowledge/Fundamentos CAE - Analise
Dinâmica.pdf` (items 4.12.4 to 4.12.6 and chapter 3 were read; Houbolt, Newmark and Wilson are only named there): cite
only what was read.

## Commands
Always `python -m ...` (the Microsoft Store Python's Scripts folder is not on PATH). Ask before installing packages or changing the Python environment.
- `python -m pytest -p no:faulthandler` (all tests, about 5 minutes; `-m "not gui"` skips the window tests, which CI skips anyway: no display there). Run the related tests while working, the whole suite once before each commit.
- One test: `python -m pytest tests/test_analysis.py -k Newton_bad_start -p no:faulthandler` (case tests are parametrized by the case's folder name)
- `python -m pip install -e ".[dev]"` (editable install with pytest, ruff, scipy; ask first, see above). CI (`.github/workflows/tests.yml`) runs ruff then pytest on Windows, Python 3.11
- `python -m ruff check .` (never `ruff format`: hand-aligned tables are part of the style)
- `python -m numerical_fundamentals` (the window). `run_app.py` and "Abrir Numerical Fundamentals.bat" open it without a terminal, from a private environment they prepare on the first run (the requirements are read from `pyproject.toml`).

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
tests/
```

Dependencies go one way: `gui` → `explorers` → cores; `validation` → cores; the cores import only each other, `math`
and NumPy. Nothing outside `gui/` imports Qt. Separate numerical core, interface state and rendering (directive §12).

### The cores
`roots` (fixed point, Newton, secant, Newton for systems), `linear_systems` (one `triangularize` reused by
elimination, Newton for systems and interpolation; PA = LU; Cholesky, which also solves the normal system of least
squares; the singular values by one-sided Jacobi rotations, κ₂ = σ_max/σ_min with no inverse, the scaled residual),
`interpolation`, `integration` (`legendre_rule(n)` is meant to be reused by the CAE solver; it finds the Legendre
roots with `roots.newton`), `least_squares`, `ode` (one function per step, `euler_step`, `heun_step`,
`runge_kutta4_step`, returning y_(n+1) and the stages it evaluated as (instant, state, slope); `march` repeats a step N
times with t_n = t0 + n (tF − t0)/N; `implicit_euler_step` solves its equation with `roots.newton`; the amplification
factors R(z); `central_difference` and `trapezoidal` for M ü + C u̇ + K u = f). Plain functions on floats and NumPy
arrays (NumPy only as a container, never `numpy.linalg`), returning what they computed; no bookkeeping, no failure
tests the book does not teach.

### The laboratories (`explorers/`, no Qt)
One module per chapter for the Overview's lab, `<chapter>_pages.py` for the labs of its pages, `<chapter>_fea.py`
for its FEA lab; `explorers.LABS` maps "<subject>.<name>" to the class, `lab_for(key)` makes one.
- `base.py`: `Control` (key, label, values, `initial` the index of its first value, `show`, `names` for buttons,
  `shortcuts` before a small slider, `visible(settings)`, `check`, `tip`, `below` under the figure, `ends` the names of
  a slider's extremes, `width`, `alone` on a line of its own), `style_axes`, `nearest`, the number formatters `sci`
  (rich text), `number`, `minus`.
- `lab.py`: `Lab`, the base of every laboratory. Fields: `controls`, `actions`, `height`, `tools_row`,
  `table_beside`, `commands_below`, `restore`, `stretch`, `frame_ms`, `data` (settings that are not controls), `tip`.
  Hooks, all optional but `state` and `draw`: `settings` (the initial state), `adjust`, `shown`, `state`, `draw`,
  `hit` / `grab` / `drag` / `grabbable` / `clickable` (mouse), `press` (arrow keys), `act`, `enabled`, `offered`,
  `limit` (a slider's range for the present state), `naming` (a command whose text names its next step), `link` (the
  page a command opens), frames (`advance`, `at_rest`, `frame_time`, `rewind`), and what to read: `lead`, `metrics`
  (`Metric` with `color`, `detail`), `note`, `caption`, `alert`, `notice`, `table` (`Table`), `height_for(width)`.
  `Action`: `toggle`, `motion` ("step" or "run" with `playing_label`), `top`, `primary`, `quiet`, `opens`;
  `page_link()` / `LINK` is the contextual link. Drawing helpers: `lab_axes`, `box` (margins in pixels), `legend`
  (`LEGEND_SIZE`), `segment` (a tangent along a true slope), `outside` / `mark_clipping` (clipping shown, never
  silent), `fitted`.
- Reusable pieces that live in a chapter's module: `linear_systems.Sheet` (an axes laid out in pixels: `Words`, `Grid`
  matrices), `split_boxes`, `Factors` (a factorization kept while its matrix stays the same, counting what was
  really computed); `least_squares.panels`, `draw_parts`, `decimal`, `combination`; `ode.draw_equation`, `Run` / `run`,
  `draw_step`, `beyond` (every value outside the window marked on the edge), `step_size`, the legend as a click
  target (`EvolutionLab.legend_entry`); `integration.drawn` (a plain number formatter for text drawn on a figure).
- `numerical_fundamentals/cover.py`: the six pictures of the cover as marks (`Picture(window, marks)`, each `Mark` a
  line, an area or dots with a role), computed by the cores from the constants of the chapter's own lab.

### The window (`gui/`)
- `chapter_pages.py`: pages as data. `ChapterDesign(chapter, Overview, pages)`; `Overview(lead, lab, lab_title,
  journey, fea, title)`; a `Page` is a header (title, question, icon) and `Section`s (step observe / experiment /
  explain on a fundamentals page, none on the FEA page) of blocks `Prose`, `Bullets`, `Formula`, `Lab`, `Code`,
  `Chain`, `Expandable`, `Aside(kind fea | caution | bridge)`. Every text has a stable key
  `page.<chapter>.<page>.<section>.<block id>` (ids are words, never positions); `page_texts(design)` lists them.
  `CHAPTER_DESIGNS` registers the six `pages_<chapter>.py`.
- `page_views.py`: `OverviewView` (header, the dominant lab card fitted to the first screen by `fit_first_screen`, the
  cards made from `design.fundamentals`, the FEA link, the journey line) and `DocumentView` (any page; previous / next
  links); `TitleRow` puts a lab's commands beside its title, or under it in a narrow window.
- `lab_views.py`: `LabView` shows any `Lab` (built in parts: `build_controls`, `build_commands`, `build_figure`,
  `build_strip`, then `arrange` or `arrange_commands_below`); `refresh` computes the state and updates everything;
  `snapshot()` is its state. The note is the tooltip of the lamp (`note_button`), "Measures" (`info_button`) opens the
  caption, `show_alert` writes on the figure's corner (a clipping, a notice, settings that cannot be computed).
  `FlowLayout` wraps controls and metrics, `Segmented` is the track with a sliding pill, `position` puts a slider
  beside a value between two of its own. Styles of a command: `PrimaryAction`, `ToolChip`, `PlotAction`, `Quiet`,
  `LabLink`. Frames are played with a QTimer (`pace` scales them; a test sets 0) and stop on any other change.
- `widgets.py`: `TopicList` (the chapter's column, drawn by `ListDelegate`; an item's own text stays "01   Title" for
  tests), `CodePanel` (the right column: the code of a page with its parts, `PythonHighlighter`), `formula_label`,
  `prose_label`, `PlotCanvas` (a matplotlib figure; `forget_pending_draw` cancels the redraw matplotlib queued when
  the canvas is destroyed). `code_notes.py`: `TOPIC_CODE`, each page's cores and their described parts, anchored to
  a piece of a line (a test checks every anchor); the Dark+ tokens. `prose.py` typesets the plain notation of the
  texts (x_n, h^(n+1), f', ω_máx).
- `cover.py`: `CoverView`, the journey of six `ChapterTile`s along a thread (each paints itself with QPainter), the
  title beside it in a window of 980 px or more, above it in a narrower one; `AboutButton` and `AboutSheet` (the
  author and the reference book). `Motion` is the base of every animated widget (`Spring`, critically damped and
  exact for any time step), `Pressable` what answers like a button (lit under the pointer, pressed on the press,
  released by dragging away, a focus ring only for a keyboard focus). The keyboard reads `focusWidget()`; keys 1 to
  6, the arrows, Tab, Enter / Space. Its texts are in `locales/<language>/cover.json`; a tile's sentence
  (`cover.role.<chapter key>`) is a statement about the problem the chapter answers, never a promise the pages do
  not keep; the fundamentals on a tile are the titles of its pages.
- `main_window.py`: `MainWindow.screens` stacks the cover and the chapter's splitter (column, page, code panel). The
  chapter bar is the same everywhere: the "Home" action (Alt+Home) and the six chapters are one `QActionGroup`.
  `show_cover`, `select_chapter`, `show_page`; `lab_states` and `scroll_states` keep each page's labs and scroll
  between pages, chapters and languages. No status bar: the log sits under the cover and the chapters alike, opens
  with Ctrl+Shift+L, and by itself when an error was not handled (`report_error`, the excepthook set by
  `run_application`: a window started without a console must not fail in silence). No
  chapter page is built before one is chosen (`page_view` is None on the cover: window tests start with
  `select_chapter`).
- `style.py`: the `Theme` (only the colours the window reads), `style_sheet` (the window) + `pages_sheet` (pages and
  labs), `icon(name, color)` from the SVGs of `assets/icons`, `motion_allowed()` (Windows' "Show animations").
  `palette.py`: the colours of the figures and the materials (`BACKGROUND`, `CARD`, `SLATE` a reference curve,
  `TRACK`, `HOVER`, `PRESSED`, `PILL`, `LIFT`, the aside tints). `localize.py`: `collect_keys(chapter)` lists what a
  translation needs.

### The texts (`i18n/`)
`get_text("key", default, **params)`; catalogs in `i18n/locales/<language>/*.json`. Long English prose stays in the
data modules as the default of a key (`pages_<chapter>.py`, `code_notes.py`); the texts of the labs and of the window,
which take parameters, live in JSON for both languages (parity tested).

### The validation (`validation/`, used by tests and scripts only)
Data flow of a case: `case.toml` → `cases.Case` → `problems.py` (a frozen dataclass per kind of problem, built by
`cases.build_problem`; `expressions.py` is the safe parser of the functions written as text) → a `records/` function
(the core run, with the book's table, the stop reason, hypotheses, bounds, evaluations; failures read from nan,
ZeroDivisionError, SingularMatrixError through `records.Guarded` / `attempt`) → `results.MethodResult` →
`analysis.py` (`run_case`, `check_answer_key`, `note_consistency`). `library.py` solves each case again with NumPy or
SciPy (SAME: must agree to rounding; REFERENCE: the difference is our method's own error). `convergence.py` measures
an observed order. A failure is a stop reason in the result, never an exception. `chapter.toml` (`[[topics]]`: a
page's name, its example case and its variants) ties every case to one page.

## Rules
- No black boxes: each method is implemented explicitly, with the book's names and symbols, citing its section in the docstring (never an invented section or reference: directive §10). NumPy/SciPy routines appear only in `tests/` and in `validation/library.py`; SciPy is optional. Never form an explicit inverse to solve a system.
- The cores are the main part of the project: faithful to the book's idea, easy to read for someone who knows a little Python (pseudocode-like, self-explanatory, no comments; not the shortest, not the most efficient). The code panel shows them without docstrings; their parts are described in `gui/code_notes.py`. Ruff's B007/B905 are off for the core modules.
- Algorithms stay general and reusable (e.g. Gauss-Legendre points for any n, computed, not tabulated). Concrete FEA content (stiffness matrices, shape functions, Bᵀ D B, M ü + C u̇ + K u = f) belongs on the chapter's FEA page, computed by the app, not hard-coded from pictures (directive §11).
- Every number shown is computed (directive §10): define each measure (error, residual, evaluations, steps, factorizations); a sampled maximum is called a sampled maximum; operation counts are never presented as measured times; check the example for symmetries or special exactness that change its reading. Keep the distinctions of directive §6 and the cautions of §9.
- Graphics represent the computation implemented (directive §11): no smoothing that invents values, no areas that are not the rule, reference / approximation / samples / auxiliary constructions distinguished, clippings and scale changes indicated. No animation of computed curves (intermediate frames would be curves nobody computed); frames that reveal the stages of one computed construction are fine.
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with a short neutral reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference. Tolerance 0 means every printed digit agrees (`analysis._matches`). Three note kinds: `verified`, `known_difference`, `expected_failure`; `tests/test_analysis.py` checks every case against its note.
- Every page of the fundamentals has its labs and its code (`TOPIC_CODE`), and every case is the example or a variant of exactly one page (`tests/test_labs.py`, `tests/test_gui_data.py`, `tests/test_cases.py`). When a change alters these requirements, change the tests deliberately with it, never delete a check silently.
- Adding a method: the core in its chapter module, a record in `validation/records/`, `cases.METHOD_PROBLEMS/METHOD_PARAMETERS/METHOD_REQUIRES` (+ `PROBLEM_KEYS` and `build_problem` for a new problem kind), `analysis.METHODS`, `library.CHECKS`, and a topic (or variant) in the chapter's `chapter.toml`; the page that shows the idea has its entry in `code_notes.TOPIC_CODE`.
- Look (directive §4, §11): dark charcoal theme, cyan the main accent, discreet extra colours to tell methods apart, surfaces told apart by tone and not by borders, generous spacing, plots with a large useful area, no decoration competing with the content; keyboard navigation and contrast. Colours live in `palette.py` and `gui/style.py`; one meaning per colour, consistent across a chapter's plots. Computer Modern for formulas; the code panel in VS Code's Dark+ colours. Legends as large as the controls (`lab.LEGEND_SIZE`), the reference curve light and wide under the method's colour.
- Two languages for what the reader reads, English and Português (Brasil) (a box at the right end of the chapter bar; remembered in QSettings); code, identifiers, comments, commit messages and the log stay English, and Portuguese letters appear in no `.py` file but the name of the language (`tests/test_i18n.py`). The decimal point stays a point in both. No interface text in a widget. Every new or changed text comes with its Portuguese: use the project skill `translate-topic`.
- Notation follows the international literature, consistent between formulas, plots and code (directive §6). Symbols fixed (one meaning per symbol): `ε_mach` = 2⁻⁵² (`sys.float_info.epsilon`); `x*` a reference solution, `x̂` a computed one, `x̃` the solution of a perturbed system; `E` Young's modulus only (chapter 3's integrated squared error is `‖f − g‖²`, chapter 6's largest error `e_max`); `r` the root of chapter 2. Kept on purpose, the usual symbol of each field: `R` (force residual in chapter 2, amplification factor in chapter 6), σ, κ, h, q, k, P, L. The later apps of the series adapt to this notation.
- Portuguese: Humes' vocabulary (condensação pivotal, termos independentes, mal condicionado); "Visão geral", "aplicativo" (not "app"), "nós igualmente espaçados", "cota" for a bound ("limite" for a limit of stability or of iterations), "precisão dupla", "pivoteamento"; the button back to the cover is "Início".
- Conventions (as CAE): snake_case modules and functions, PascalCase classes, the file header banner, type hints with `np.ndarray`, files opened with an explicit `encoding` (TOML in binary mode), `CHANGELOG.md` in Keep a Changelog format, version only in `numerical_fundamentals/__init__.py`. The code and the README do not cite the private documents (the directive, the guides): only this file does.
- Questions to the user only when indispensable information is missing; routine reversible decisions are taken and reported (directive §13). Report at the end: what was implemented, how it was validated, which concrete limitations remain.

## Content rules decided by the user (they refine the guides)
- **A museum, not a course** (directive §14): a chapter is an installation; the visitor handles an experiment, watches the mathematics behave and chooses how deep to go. The Overview lab is the didactic core: every fundamentals topic is seen at work in it (a mode or a selector is enough) and its page opens from that experiment. A topic that the lab does not show is either connected or it is not a topic. Before adding: a subtopic, "which behaviour of the main lab does it explain?"; a control, "which mathematical discovery does it allow?"; more theory, "does it help to read the experiment, or does it belong to a reference?". These guide the work and never appear in the interface.
- **Concise**: a whole chapter reads in 5 to 10 minutes for an FEA professional (`tests/test_labs.py` counts the words of its pages: at most about 2300, expandable details included). Concise is not superficial: what stays is what explains something the visitor could observe.
- **A fundamentals page** reads observe → experiment → explain, with no "apply" step: every application to finite elements goes on the chapter's "FEA application" page. It opens with a `Prose("lab", ...)`: "In the laboratory, [what was done], [what was seen, with the numbers of the lab's opening state]. [The question of the page]", 2 or 3 sentences, about 60 words (a test checks that every fundamentals page has it). No page refers to another by position ("page 3") or supposes it was read.
- **No book examples on the pages.** A page's lab keeps, when possible, the example, notation, colours and names of the Overview lab; another example enters only to show a hypothesis or a limitation, and the page says so (`Prose("context", ...)`). The book's cases are the validation of the cores.
- **Little visible text around a lab.** ONE sentence above it (`Overview.lead`: the problem of the chapter). The lab's note is the tooltip of the lamp (a click or Enter shows it too); the caption opens with "Measures" and is closed at first; the cards are the page's number, icon and name only. Do not add a visible sentence that a tooltip or an on-demand panel can carry; what the visitor must see to act (a hint to drag, a state of the method) is drawn on the figure.
- **Few controls**: no "Details" row, no separate "reference scale" command; one "Fit to the curve" toggle (off: the stable scale with the clipping alert; on: the window follows the curve, said on the plot). The values worth visiting are offered first as buttons (5, 11, 21), the slider for the others is small and quiet. Sliders and direct manipulation for real mathematical quantities; no questionnaires, no predictions asked.
- **Contextual access** in every main lab: `page_link()` among its actions, `Lab.link` (the page for the present state) and `Lab.naming` (its words, the concept's name: "Understand Euler", "How does Cholesky work?"). The lab's state is kept on the way there and back.
- **"In the journey"**: `Overview.journey`, one line at the foot of the Overview. Asides to other chapters are titled "Link with chapter n". No closing synthesis at the end of chapter 6.
- **References**: one list on the cover's About sheet, for now the reference book alone and the results the pages take from it (`cover.book_cited`); other books or courses enter only when the user names them. Never an invented reference, link, edition or section; no citation of a book's section inside the prose. The structural dynamics book (Alves Filho) is not named in the window for now (the docstrings of `ode.central_difference` and `ode.trapezoidal` cite it).
- Decisions in full: `docs/audits/` (private).

## Working on the project
- Work on a branch, never directly on `main`; commit only when the user asks. If two chats run at the same time, each uses its own git worktree.
- A change to a chapter stays in that chapter: `cases/<folder>/`, its core, its `validation/records/` module, its `explorers/` modules, its pages (`gui/pages_<chapter>.py`), its entries in `gui/code_notes.py` and `validation/library.py`, and its locale files (`content_<chapter>.json`, `explorer_*.json`). A shared piece (`explorers/lab.py`, `gui/lab_views.py`, `gui/page_views.py`, the theme) is changed for all six chapters and tested on all six.
- A change that must not alter the window is proved by portraits: `prototypes/portraits.py` (private) saves every page in both languages, rendered off screen at a fixed scale, and compares two sets pixel by pixel.
- At the end: update "Chapters" above if the content changed, `CHANGELOG.md`, and the State in `CLAUDE.local.md`.

## Findings that shape the design
- The book computes in decimal floating point with t significant digits (t = 2 to 4; 8 in book chapter 6). In double most of its printed tables still agree digit by digit; where its arithmetic changed a printed digit the case is a known difference.
- Book misprints found so far (kept as known differences or documented in tests): book ch. 3 Table 1.1 M₈; book ch. 4 Ex. 3.1 takes cos 4.5 as positive; book ch. 6 Simpson bound 2.792528e-6 for 2.7925314e-6.

## Gotchas
- Edit scripts with backslashes (LaTeX: `\frac`, `\varphi`, `\neq`; `\n`, `\r` in strings) or triple quotes must be written to a file with the Write tool, not passed through a shell heredoc (Git Bash collapses `\\` and turns `\f`, `\v`, `\n` into control characters; `test_no_control_characters_in_the_sources` catches it; in this harness a heredoc with an apostrophe fails to parse). Run them with `PYTHONUTF8=1`; the console is cp1252, so print to a file and read it.
- The working copy is CRLF, the repository LF. An edit script that reads with `read_text` and writes the text back turns a file into LF: read the bytes, replace `\r\n` by `\n`, edit, and write `\r\n` back. `sed -i` does the same damage. `git checkout <file>` to undo a bad edit also throws away every earlier uncommitted edit of that file.
- Windows PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM, which tomllib refuses: edit TOML files with Python or the editor tools.
- Never `splitter.setSizes` with the hidden code panel: it keeps width 0 when it opens.
- matplotlib's mathtext has no `\big`, `\Big` or `\tfrac`: use `\left( \right)` and `\frac`. Computer Modern (`cmr10`) has no accented letters in plain text: give a fallback family. Labels drawn with subscripts use mathtext (`$y_{n+1}$`).
- In gui/style.py the module `palette` is imported as `manim`: the function `palette(theme)` builds the QPalette.
- Caches keyed by text must include the language. `clear_layout` leaves widgets alive until the event loop runs: tests that read labels filter with `isVisibleTo(window)`.
- Qt `offscreen` has no fonts (tofu boxes in captures): capture with the real platform (`Qt.WA_DontShowOnScreen` keeps the window off the screen; `QT_ENABLE_HIGHDPI_SCALING=0` fixes the scale, which otherwise follows the screen).
- Qt style sheets drop a rule with an invalid selector without a word (`QSlider:focus::handle` made the whole slider a filled bar): style one sub-control per rule. Never `.upper()` a text with Greek letters: σ becomes Σ.
- The labels of a lab (note, caption, metric, tip) are rich text: a `<` starts a tag and eats the rest (write "k below j" in words). Text drawn on a figure is plain: no `base.sci` (it writes `<sup>`), a subscript is a Unicode one (σₕ). A text of a lab that takes parameters goes through `str.format`: write no literal braces in it.
- A new hook of `Lab` must not have the name of a helper of some lab (`RootsLab.label` existed: the hook is `naming`; `tests/test_labs.py` calls it on every lab).
- A lab whose figure has a panel at the right says its alert and notice on the plot, since the view's own alert sits on the figure's top-right corner; a lab whose legend sits at the top keeps a top margin of 32 px (44 px with a titled panel at the right).
- A timer belongs to the widget it calls: `QTimer(widget, singleShot=True)`, never `QTimer.singleShot(ms, lambda: widget...)`, which fires after the widget is gone (a page replaced in the same turn of the event loop) and raises in a callback: the log would open for nothing. matplotlib's own `draw_idle` does exactly that; `widgets.forget_pending_draw` answers it.
- Window tests take `qt_app` and `discard` from `tests/conftest.py`: a window is destroyed at the end of its test (`discard`), not only closed. A closed window stays alive, every later window styles it again, and the suite took 19 minutes instead of 1.
- New widgets of a page are not `isVisibleTo(window)` until the event loop runs: window tests call `processEvents()` first. A QTimer restarted in a loop (`setInterval`) never fires: wait for frames by time. `hasFocus()` and `focusInEvent` need the active window, which a test run in the background does not have: a test of keyboard navigation reads `focusWidget()` and sends a `QFocusEvent` itself (`tests/test_cover.py`).
- A note of a case may name another case by its folder name; `test_notes_name_only_existing_cases` fails when a pruned case is still named. Case `order` values must increase within a chapter.
- A scratch script must not have the name of a standard module (`numbers.py` broke `import numpy`).
