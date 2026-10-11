# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Status (2026-10-11): six chapters built, bilingual (English / Português); all six redesigned and merged into `main`;
the final content audit (2026-10-11, branch `content-audit`) brought every chapter to directive §14 (see "The content
audit of 2026-10-11" below). The older page kind (topic page with Run, numbered equations, theory panel, Overview
card, pictures, Compare tabs, `ExplorerView`) was removed; the window opens on a cover, the map of the six
chapters ("Architecture", "The cover"). The user rewrote the design: a
**master directive** now governs the project, and each chapter is redesigned in its own Claude Code chat, guided by a
chapter design guide. Since 2026-10-10 the directive's §14 gives the app its identity, an **interactive museum** whose
main lab is the core of each chapter (see "The museum identity" below); the chapters were built before it and are
brought to it one by one. Private state and next steps: `CLAUDE.local.md`.

## Governing documents (read first, in this order of authority)
1. **The chapter design guide** of the chapter being worked on (`docs/chapter_guides/`, private). It complements the
   master directive and prevails over it in a conflict.
2. **The master directive** (`docs/master_directive.md`, private, in Portuguese; imported by `CLAUDE.local.md`). It is the
   identity of the project: audience, progressive disclosure, navigation, layout, the "FEA application" page, the
   competence of each chapter, professional cautions, results, graphics, validation, delivery format. Cited as "directive §n".
   Its §14 (2026-10-10: the museum identity, the lab as the core of the chapter, how a subpage opens, contextual
   access, references) is later than the six guides: on those subjects it prevails over a guide written before it.
3. **This file**: the codebase, its rules and gotchas. Where an older rule here conflicts with 1 or 2, 1 and 2 win;
   fix the rule here in the same change.

## One chat per chapter
Each chapter is redesigned in a separate chat, which receives the chapter's design guide from the user.
- At the start: save the guide verbatim to `docs/chapter_guides/<n>_<chapter>.md` (n = the app's chapter number,
  e.g. `1_linear_systems.md`), then follow directive §12 (read, examine the chapter's current behaviour) before changing code.
- Scope: that chapter only (directive §12, last line). Its files: `cases/<folder>/` (its `chapter.toml` and cases), its
  core module, its `records/` module, its `explorers/` module, its pages (`gui/pages_<chapter>.py`), its entries in
  `gui/code_notes.py`, `library.py`, and its locale files (`content_<chapter>.json`, `explorer_*.json`).
- **Shared pieces** (the new page layout, the sidebar with a "Fundamentals" group and the separate "FEA application"
  entry, the FEA page type, the theme, the laboratory, state preservation): the first chapter chat that needs one
  builds it generically, for all six chapters, tests it, and records it in "Architecture" below; later chats reuse it and
  extend it without breaking the other chapters.
- Work on a branch `chapter-<n>-<name>`, never directly on `main`. If two chapter chats run at the same time, each uses
  its own git worktree, and shared pieces are built in one chat first. Commit only when the user asks.
- At the end: update "Chapters" below (the line of that chapter), `CHANGELOG.md`, and the State in `CLAUDE.local.md`.

### The user's decisions for every chapter (2026-10-08, after reviewing chapter 4; they refine the guides)
- Simple and concise: a whole chapter reads in 5 to 10 minutes for an FEA professional (`tests/test_labs.py` counts
  the words of its pages: at most about 2300, expandable details included). Concise is not superficial (§14.1): what
  stays is what explains something the visitor could observe; the rest belongs to a reference.
- A fundamentals page reads observe -> experiment -> explain, with no "apply" step: every application to finite
  elements (shape functions, elements, solver, reading results) goes on the chapter's "FEA application" page.
  "Observe" is the Overview lab's experiment taken up again, not a new abstract opening (§14.3).
- No book examples on the pages. A page's lab keeps, when possible, the example, notation, colours and names of the
  Overview lab; another example enters only to show a hypothesis or a limitation, and the page says that the context
  changed and how it relates to the experiment (§14.3). The book's cases stay as the validation of the cores
  (`tests/test_analysis.py`).
- The lab has few controls: no "Details" row and no separate "reference scale" command; one "Fit to the curve" toggle
  (off: the stable scale with the clipping alert; on: the window follows the curve, said on the plot). The values worth
  visiting are offered first as buttons (5, 11, 21), the slider for the others is small and quiet.
- Legends as large as the controls (`explorers.lab.LEGEND_SIZE`), and the original function, the reference, clearly
  visible (light, wide, under the method's colour), not faint.

### The content audit of 2026-10-11 (the user's answers to its questionnaire; they refine everything above)
- Little visible text around a lab. ONE sentence above it (`Overview.lead`: the problem of the chapter; there is no
  lab question any more). The lab's note is NOT on the page: it is the tooltip of the lamp in the results strip (a
  click or Enter shows it too). The caption (what the measures are) opens with "Measures" and is closed at first. The
  cards of the Overview are the page's number, icon and name only (made from the pages: no card texts). Do not add a
  visible sentence that a tooltip or an on-demand panel can carry; what the visitor must see to act (a hint to drag, a
  state of the method) is drawn on the figure, not left to the note.
- A fundamentals page opens with a `Prose("lab", ...)`: "In the laboratory, [what was done], [what was seen, with the
  numbers of the lab's opening state]. [The question of the page]", 2 or 3 sentences, about 60 words; a test checks
  that every fundamentals page has it. A lab on a page that uses another example says so (`Prose("context", ...)`).
- Contextual access in every main lab: `explorers.lab.page_link()` among its actions, `Lab.link` (the page for the
  present state) and `Lab.naming` (its words, the concept's name: "Understand Euler", "How does Cholesky work?").
- "In the journey": `Overview.journey`, one line at the foot of the Overview (where the chapter comes from, where it
  leads). The asides to other chapters are titled "Link with chapter n"; no page refers to another by position
  ("page 3") or supposes it was read. No closing synthesis at the end of chapter 6 (the user declined it).
- References: one list on the cover's About sheet, not per chapter. For now it is the reference book alone (the
  user's answer of 2026-10-11) and the results the pages take from it (`cover.book_cited`); other books or courses
  enter only when the user names them. No citation
  of a book's section inside the prose. The structural dynamics book (Alves Filho) is NOT named in the app for now:
  this app points to the numerical analysis book; the attribution returns when it is joined to the finite element app
  (the docstrings of `ode.central_difference` and `ode.trapezoidal` still cite it).
- Symbols (one meaning per symbol where two met): `ε_mach` = 2⁻⁵² the machine epsilon (`sys.float_info.epsilon`), in
  every chapter; `x*` a reference solution, `x̂` a computed one, `x̃` the solution of a perturbed system; `E` Young's
  modulus only (chapter 3's integrated squared error is `‖f − g‖²`, chapter 6's largest error `e_max`); `r` the root
  of chapter 2 (the user's choice: the app on Quarteroni adapts to this notation, not the other way round). Kept on
  purpose, the usual symbol of each field in different chapters: `R` (force residual in chapter 2, amplification
  factor in chapter 6), σ, κ, h, q, k, P, L.
- Portuguese: "Visão geral" (capital V), "aplicativo" (not "app"), "nós igualmente espaçados" (not "uniformes"),
  "cota" for a bound ("limite" for a limit of stability or of iterations), "precisão dupla" (not "double"); the
  button back to the cover is "Início".
- Decisions in full: `docs/audits/2026-10-11_content_audit_final.md` (private).

### The museum identity (directive §14, 2026-10-10: read it there, this is only how to apply it)
- The app is a virtual, interactive museum of the main concepts and methods of numerical analysis; a chapter is an
  installation: the visitor handles an experiment, watches the mathematics behave and chooses how deep to go. No
  complete course, no obligatory path, nothing to finish before the theory opens.
- The Overview lab is the didactic core. Every fundamentals topic must be seen at work in it (a mode or a selector is
  enough), and its page opens from that experiment: the problem, the objects, what the visitor did, what was seen, the
  question it raises; then the operation, then the reasons and conditions. A topic that the lab does not show is
  either connected (change the lab or the organisation) or it is not a topic.
- Access in context: beside the method or concept in the lab, a command with a specific label ("Understand Euler",
  "How does LU work?") opens its page (`Lab.link`); the cards under the lab remain as complementary accesses. The lab's
  state is kept on the way there and back; a page that explains with a fixed example says so.
- References for further study: a discreet section per chapter, one or two entries (title and author or institution,
  what it deepens, chapter or section only when verified), sources of the content told apart from suggestions. Never
  an invented reference, link, edition or section; no copies of books.
- Before adding: a subtopic, "which behaviour of the main lab does it explain?"; a control, "which mathematical
  discovery does it allow?"; more theory, "does it help to read the experiment, or does it belong to a reference?".
  These guide the work and never appear in the interface.
- Implemented by the content audit of 2026-10-11: the openings of the 16 pages, the contextual links of the six
  labs, the labs of chapter 4's pages on the main lab's example, pivoting seen in chapter 1's lab ("Swap the
  equations"). The references are one list on the About sheet, for now the reference book alone. Still only on pages:
  Heun and the implicit Euler method (declared there as extra examples).

## Chapters (app order; internal keys and folders keep the book's numbers)
| App | Chapter | Folder / core / explorer | Fundamentals in the directive (§8) | Current topics (before the redesign) |
|---|---|---|---|---|
| 1 | Linear systems | `ch3_linear_systems` / `linear_systems` | LU with pivoting, Cholesky, conditioning | REDESIGNED (2026-10-10, branch `chapter-1-linear-systems`): one lab on a 2 × 2 system in three stages (understand: drag a line; methods: elimination played frame by frame, PA = LU and Cholesky with the factors reused; assess: the family A(ε), κ₂, the scaled residual on demand) + 3 fundamentals pages (Hilbert as an expandable of Conditioning) + FEA page (K u = F of a bar: supports, load cases, a weak spring); no Compare |
| 2 | Roots of equations | `ch2_roots` / `roots` | fixed point, Newton | REDESIGNED (2026-10-09, branches `chapter-2-roots`, `chapter-2-root-lab`): root lab (one method at a time, Newton first; x₀ dragged; a slider walks the run stage by stage, with Animate/Pause/Replay, the window narrowing by tens; Compare methods and Why does it work? as secondary accesses) + 2 fundamentals pages (Newton for systems inside Newton) + FEA page (two-bar truss, updated or frozen tangent); no Compare |
| 3 | Least squares | `ch4_least_squares` / `least_squares` | fitting points, approximating functions and projection, orthogonal bases | REDESIGNED (2026-10-10, branch `chapter-3-least-squares`): approximation lab (x² on [0, 1] against a line moved by sliders, handles or keys; three free modes sharing the line: fit five points, approximate on the interval, explore the basis from canonical to orthogonal, with the coefficients and φ₂ on demand; no "Next" buttons) + 3 fundamentals pages (Gram, QR and conditioning inside Orthogonal bases) + FEA page (element stresses of a bar fitted by a nodal field); no Compare |
| 4 | Interpolation | `ch5_interpolation` / `interpolation` | polynomial interpolation, error and reliability, Hermite | REDESIGNED (2026-10-08, branch `chapter-4-interpolation`): Overview lab + 3 fundamentals pages + FEA page; no Compare |
| 5 | Numerical integration | `ch6_integration` / `integration` | trapezoids and Simpson, Gauss-Legendre (Legendre theory inside it) | REDESIGNED (2026-10-09, branch `chapter-5-integration`): quadrature lab (one plot, the rule chosen; the 3 errors at the same m in the strip) + 2 fundamentals pages (Legendre inside Gauss) + FEA page (Q4 element, reduced integration); no Compare |
| 6 | ODEs | `ch7_ode` / `ode` | Euler, Runge-Kutta, accuracy and stability | REDESIGNED (2026-10-10, branch `chapter-6-ode`): time evolution lab (y′ = −λy on [0, 4], Euler and RK4 on one plot, a click on a curve or on its legend name examines one method while the other fades; sliders for the step h = 4/N and the rate λ; the largest error at the instants, the evaluations of F and the behaviour read from the amplification factor; Examine a step, with RK4's stages one at a time, on demand; presets and Fit as quiet commands; no "Next" buttons, no animation) + 3 fundamentals pages (Heun inside Runge-Kutta; stiffness and the implicit Euler method inside Accuracy and stability) + FEA page (M ü + C u̇ + K u = f as a system in time; one mode ü + ω²u = 0 under Euler, RK4 and the central difference method and the trapezoidal rule of the dynamics book, with its code and its reference); no Compare |

Chapter 6: its "FEA application" page was refined with `Knowledge/Fundamentos CAE - Analise Dinâmica.pdf` (Avelino, with the
user's go-ahead, 2026-10-10; the PDF has a text layer). Verified there and used: items 4.12.4 to 4.12.6 (direct integration, the
central difference method, equations 4.72 to 4.78, stability h ≤ 2/ω_max; the trapezoidal rule, 4.79 to 4.90) and chapter 3 (consistent
and lumped mass). Cite only what was read; Houbolt, Newmark and Wilson are only named there. No chapter has a "Compare" entry any
more: each comparison lives in a laboratory.

## What this project is
A desktop application (Python, PySide6): a virtual, interactive museum of the main concepts and methods of an
undergraduate numerical methods course, for graduated professionals who work with simulation (structural FEA, e.g.
Ansys) and want to revisit the methods and reconnect them to finite element practice (directive §0, §14.1). Not a
complete course, not an exercise platform, not a learning centre with an obligatory path. The chapter order tells
the mathematical journey that makes a finite element solver possible: linear systems → roots (Newton) → least squares
→ interpolation → numerical integration → ODEs; floating point and splines are not in the app. Series: this app → an
app on Quarteroni → CAE Fundamentals (github.com/cassiomura/CAE-Fundamentals).

Each chapter (directive §2–§4, §14): an **Overview** with a dominant interactive lab (few controls, a compact results
strip, a short contextual note, an access to each fundamental beside what it explains, cards to the fundamentals),
**fundamentals** subpages (each opens from the lab's experiment, then operation, formulation, hypotheses,
error/cost/stability, limitations; theory lives here), and its own **"FEA application"** page (the concrete chain field →
numerical operation → element contribution → global system → interpreted result; real structural examples are welcome;
no product-specific claims without a verifiable reference). Everything runs in IEEE double.

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984. Private
reference material (copyrighted PDFs, notes, design records) lives in git-ignored folders described in
`CLAUDE.local.md`; nothing from them is committed.

## Commands
Always `python -m ...` (the Microsoft Store Python's Scripts folder is not on PATH). Ask before installing packages or changing the Python environment.
- `python -m pytest -p no:faulthandler` (all tests, ~11 min; `-m "not gui"` skips the window tests, which CI skips anyway). Run the related tests while working, the whole suite once before each commit.
- One test: `python -m pytest tests/test_analysis.py -k Newton_bad_start -p no:faulthandler` (case tests are parametrized by the case's folder name)
- `python -m pip install -e ".[dev]"` (editable install with pytest, ruff, scipy; ask first, see above). CI (`.github/workflows/tests.yml`) runs ruff then pytest on Windows, Python 3.11
- `python -m ruff check .` (never `ruff format`: hand-aligned tables are part of the style)
- `python -m numerical_fundamentals` (the window)

## Architecture (current; the redesign extends it)
- Readable numerical cores, the code the window shows: `roots` (fixed point, Newton, secant, Newton for systems), `linear_systems` (one `triangularize` reused by elimination, Newton for systems and interpolation; PA = LU; Cholesky, which also solves the normal system of least squares; the singular values by one-sided Jacobi rotations, κ₂ = σ_max/σ_min with no inverse, the scaled residual), `interpolation`, `integration` (`legendre_rule(n)` is meant to be reused by the CAE solver; it finds the Legendre roots with `roots.newton`), `least_squares`, `ode` (one function per step, `euler_step`, `heun_step`, `runge_kutta4_step`, returning y_(n+1) and the stages it evaluated as (instant, state, slope); `march` repeats a step N times with t_n = t0 + n (tF − t0)/N; `implicit_euler_step` solves its equation with `roots.newton`; the amplification factors R(z)). Plain functions on floats and NumPy arrays (NumPy only as a container, never `numpy.linalg`), returning what they computed; no bookkeeping, no failure tests the book does not teach.
- `records/` wraps each core for a case: the book's table, the figure's steps, the stop reason (failures read from nan, ZeroDivisionError, SingularMatrixError, via `records.Guarded`/`attempt`), hypotheses, bounds, evaluations → `results.MethodResult`. `expressions` (safe parser, double evaluation, LaTeX), `convergence`, `library` (the NumPy/SciPy counterpart of every case: the validation).
- Data flow of a case: `case.toml` → `cases.Case` → `problems.py` (frozen dataclass per problem kind, built by `cases.build_problem`) → `records/` function → `results.MethodResult` → figure, window and tests. A failure is a stop reason in the result, never an exception reaching the window.
- `cases.py` reads and validates `cases/<chapter folder>/<CASE>/case.toml` and the chapter's topics (`chapter.toml`, `[[topics]]`: a page's name, its example case and its variants); `analysis.py` runs cases (`METHODS` → records). The cases validate the cores against the book; the window does not show them.
- `palette` (the colours of the figures and the window).
- Interactive views: every topic has an `explorers.Exploration` (controls, state, draw, hit, readouts, the law in `note`, the piece under the mouse in `chosen`, optional drag), one module per chapter, no Qt, values from the readable cores; `explorers.EXPLORATIONS` maps a topic id to it; the generic `gui/explorer_views.ExplorerView` shows it. This is the natural base of the directive's lab (§5): a chapter's lab is an Exploration (or a set of modes of one) driven by the cores.
- `gui/` only presents: `style`, `widgets` (TopicList, DetailsPanel with the code of a page, PythonHighlighter, formula and prose labels), `code_notes` (`TOPIC_CODE`: each page's cores and their described parts, anchored to text of a line; the Dark+ tokens), `chapter_pages`, `page_views`, `lab_views`, `main_window`. Nothing outside `gui/` imports Qt. Separate numerical core, interface state and rendering (directive §12).
- Shared pieces of the redesign, built by chapter 4 (Interpolation) for every chapter:
  - Since the content audit of 2026-10-11: `Overview(lead, lab, lab_title, journey, fea, title)` (no lab question, no
    `Card`: `OverviewView` makes the cards from `design.fundamentals`, with `Page.icon` and the page's title);
    `LabView.note` is a hidden label whose text is the tooltip of `note_button` (the lamp), `info_button` ("Measures")
    opens `caption`; `Action.opens` draws a command as a link (`LabLink`), `explorers.lab.page_link()` / `LINK` is the
    contextual link; `Lab.tip` replaces the figure's tooltip (chapter 6: "click a curve"); `gui/prose.py` accepts an
    accented subscript (ω_máx).
  - Pages as data, `gui/chapter_pages.py`: `ChapterDesign(chapter, Overview, pages)`; a `Page` is a header and `Section`s
    (step observe / experiment / explain on a fundamentals page, none on the FEA page) of blocks `Prose`, `Bullets`,
    `Formula`, `Lab`, `Code`, `Chain`, `Expandable`, `Aside(kind fea | caution | bridge)`. Every text has a stable key
    `page.<chapter>.<page>.<section>.<block id>` (ids are words, never positions); `page_texts(design)` lists them and
    `localize.collect_keys` includes them, so the Portuguese is tested like the rest. Register a design in
    `CHAPTER_DESIGNS` (`_design_registry`); chapter 4's is `gui/pages_interpolation.py`.
  - The laboratory, `explorers/lab.py` (no Qt): a `Lab` declares `controls` (`explorers.base.Control`, now with
    `shortcuts` before a small slider, `visible(settings)`, `check`), `actions` (plot commands; `toggle=True`: on/off,
    its state is `settings[key]`, e.g. Fit to the curve), `state`, `draw`,
    `hit`/`grab`/`drag`, `press` (arrow keys on the figure), `metrics` (the strip), `note`, `caption` (define the measures
    there), `alert` (part of a curve outside the window); helpers `box` (axes margins in pixels), `segment` (a tangent
    along a slope, its length in pixels), `outside`/`mark_clipping` (clipping shown, never silent), `fitted`. Register it
    in `explorers.LABS` ("<subject>.<name>"). `gui/lab_views.LabView` shows any Lab; `snapshot()` is its state.
    Added by chapter 5 (Integration): `Lab.table(state, hovered)` -> `lab.Table` (columns, rows, total, the row under the
    mouse; rendered under the strip); `Metric.color` (a dot tying a value to its panel) and `Metric.detail`/`detail_kind`
    (a second line, e.g. the error under a value); `Lab.height_for(width)` (more figure height when panels stack in a
    narrow window); `lab_views.FlowLayout` wraps the controls row and the metrics in a narrow window (all chapters).
    Text drawn on a figure must not use `base.sci` (rich text `<sup>`): use a plain formatter (`integration.drawn`).
    Added by chapter 2 (Roots): `Lab.table_beside` (a short history at the figure's right, fixed width, instead of under
    the strip); shortcut values labelled with `:g` (2, not 2.0); `OverviewView.fit_first_screen` discounts the figure's
    own size from the card's least height (matplotlib's size hint is the figure's current size, which kept the card
    from shrinking: the cards now reach the first screen at 1440 × 900 for chapters 2 and 4).
    Then, for the one-method root lab: `Lab.commands_below` (the commands under the figure, beside the strip; the note
    on its own line), `Action.top` (secondary commands beside the controls), `Lab.lead` (one sentence on its own line
    under the controls), frames (`Action.motion` "step" plays one step's frames, "run" plays to the end and reads its
    `playing_label`; `Lab.advance`, `Lab.at_rest`, `Lab.frame_ms`; `LabView` plays them with a QTimer, stops them on any
    other change and shows a step whole when Windows animations are off), `Lab.link` (a command that opens a page:
    `LabView.page_requested`, connected by the page views), `Lab.offered` (commands shown per mode), `Lab.grabbable`
    (hand pointer), `Lab.restore` (hide Restore). An Overview may leave `lab_title`/`lab_question` empty (no title row),
    and `OverviewView` fits the card again when its lab's layout changes (a mode that adds lines).
    Main command of a lab with its commands below (chapters 1 and 2): `Action.primary` is the lab's main command, a large
    accent-filled button (`PrimaryAction`, at least 52 px tall); the other commands of such a lab are `ToolChip`s (36 px,
    toggles filled with the accent when on). `Control.below` puts a control under the figure beside the main command (a
    scrubber, `LabScrub`: a thick slider), `Lab.limit(key, settings)` gives a slider the range of the present state, and
    `Lab.rewind` starts a "run" command again from the beginning when the run is at its end (the label says Replay through
    `naming`). `TitleRow` puts the lab's secondary commands under its title in a window too narrow for both.
    Added by chapter 1 (Linear systems): `Lab.naming(key, state)` (a command whose text names its next step: one "Next" button
    for a sequence), `Lab.frame_time(settings)` (a short frame for a move, a long one for a stage to be read), `Lab.stretch`
    (False: the figure keeps `height_for(width)`, for a sheet of matrices), the `extras` of a lab with a title shown beside that
    title (`LabView(extras_inside=False)`, so the controls keep one row). In `explorers/linear_systems.py`, reusable by any
    chapter: `Sheet` (an axes laid out in pixels: `Words`, `Grid` matrices in brackets with marked, hidden and special entries,
    rows that shrink to fit, the entry under the mouse), `split_boxes` (plot at the left, panel at the right, stacked when
    narrow), `Factors` (a factorization kept while its matrix stays the same, counting factorizations and right-hand sides
    really computed). A lab whose figure has a panel at the right says its alert and notice on the plot (`outside`, `framing`),
    since the view's own alert sits on the figure's top-right corner. `LabView.pace` scales the frames' durations (a test
    sets 0). `OverviewView` puts its cards one per row when the window is too narrow for them side by side (all chapters).
    Added by chapter 3 (Least squares), whose guide asks for sliders and direct manipulation instead of "Next" buttons:
    a slider whose setting lies between two of its values (a computed optimum, a value another control implies) stands at
    the nearest one while its text shows the value itself (`lab_views.position`); `Control.ends` (the names of a
    slider's two extremes, written at its sides), `Control.width` (its least width), `Control.alone` (a control on a line
    of its own: the selector of modes above the controls of each mode; `FlowLayout` breaks the line after it);
    `LabView.refresh` syncs the controls with the settings (a command or a hidden control may move them);
    `Overview.title` (the Overview's own title, the chapter bar keeping the short name); `TitleRow` also carries the
    plot commands and Restore of any titled lab (under the title in a narrow window) and arranges itself again when a
    mode shows other commands. In
    `explorers/least_squares.py`, reusable: `panels` (a main plot and a smaller panel, side by side or stacked),
    `draw_parts`, `decimal` / `combination` (coefficients and combinations as text). A lab with several metrics keeps
    its note short: the strip gives the note what the metrics leave.
    Added by chapter 6 (ODE), in `explorers/ode.py`, reusable: `Action.quiet` (a discreet command drawn like Restore, for
    what is pressed once to land somewhere: presets, Fit), `Lab.clickable` (the pointer becomes a pointing hand over
    what answers a click; the lab's `grab` returns a handle whose `drag` applies it once), the legend as click target
    (`EvolutionLab.legend_entry`: the legend's extent, known before the figure is drawn, divided into its equal rows;
    the positions of its texts exist only after a draw), `draw_equation` (the equation being solved, large, above
    the plot), `Run` / `run` (a trajectory with the stages, errors and
    amplification factor, cached), `draw_step` (the anatomy of one step of any one-step method: evaluation states, slopes
    as strokes along the true slope, the construction dotted, the solution through the numerical state dashed), `beyond`
    (every computed value outside the window, each marked on the edge: for a trajectory of few points, where `outside`
    marks one point per run), `step_size` (a step as decimals, or as a fraction and three decimals). A lab whose legend
    sits at the top keeps a top margin of 32 px (44 px with a titled panel at the right) so that the view's alert never
    covers it. `Control.alone` on the last permanent control starts a new line for the controls shown on demand. Labels
    drawn with subscripts use mathtext (`$y_{n+1}$`), which every font renders. Shared, for every chapter: a lab with
    more than four plot commands (`lab_views.MANY_COMMANDS`) lays them out in a `FlowLayout`, and `TitleRow` lets them
    wrap under the title in a narrow window instead of widening the page.
  - The pages on screen, `gui/page_views.py`: `OverviewView` (header, the dominant lab card fitted to the first screen,
    fundamentals cards, the FEA link) and `DocumentView` (any page; Code opens the Details panel; previous/next
    links).
  - The column: `TopicList.fill_design` (a heading with the chapter's number, name and its cover sentence, Overview, a
    numbered "Fundamentals" group, a rule, "FEA application"), 300 px wide, drawn by `ListDelegate` (12 pt rows of at
    least 48 px, a numbered circle like the cover's nodes; the item's own text stays "01   Title" for tests).
  - The window: `MainWindow.show_page`; `lab_states` and `scroll_states` keep each page's labs and scroll between
    pages, chapters and languages. Every chapter is in `CHAPTER_DESIGNS`.
  - The cover (2026-10-10, branch `cover-page`; redesigned as a journey on 2026-10-10, branch `cover-premium`): the
    window opens on `gui/cover.CoverView`, the map of the project, not on a chapter. `MainWindow.screens` stacks the
    cover and the chapter's splitter. The chapter bar is the same on the cover and in a chapter: the "Home" action
    (Alt+Home; its word is dropped under `COVER_WORD_WIDTH`) is checkable and in the same `QActionGroup` as the
    chapters, so the bar shows where the window is (nothing is hidden); `show_cover()` keeps the page's state,
    `select_chapter` leaves the cover, `on_cover()` tells where the window is; no chapter page is built before one is
    chosen (`page_view` is None on the cover: window tests start with `select_chapter`). There is no status bar (the
    help line was removed): the log opens with Ctrl+Shift+L (`MainWindow.log_action`). The six chapters are laid out
    as one journey, not a grid: a thread runs down the page through six numbered nodes and each node opens a card
    (a `ChapterTile`, which paints itself with QPainter, no child widgets): the picture of
    `numerical_fundamentals/cover.py` (no Qt: `Picture(window, marks)`, each `Mark` a line, an area or dots with a
    role, reference / answer / second / guide / axis, one colour per role; computed by the cores from the constants of
    the chapter's own lab, so a lab that changes its example changes its card), the title, ONE sentence about what the
    chapter adds to the story (`cover.role.<chapter key>` in cover.json: write it as a statement about the problem the
    chapter answers, never as a promise the pages do not keep) and the fundamentals (the titles of
    `CHAPTER_DESIGNS[n].fundamentals`: the map cannot differ from the chapters; a line breaks between two of them,
    never inside one). In a window of 980 px or more the title and the sentence of the project stand at the left and
    the journey at the right, sharing the first screen's height (`arrange`); narrower, the title comes first and the
    page scrolls; under 430 px of card the picture is dropped. `Motion` (a QWidget with springs and one timer) is the
    base of every animated widget of the cover: `Spring`, critically damped and exact for any time step (a new target
    keeps value and velocity), for the pointer over a card, the press (answered on the press, cancelled by dragging
    away) and the arrival of the cards when the window opens (the thread is drawn as they come);
    `style.motion_allowed()` off: at once. A discreet round button at the top right (`AboutButton`) opens the sheet
    of the author and the main literature (`AboutSheet`): it comes from the right edge as a spring over the dimmed
    cover, goes back there with Esc, its close button or a click outside, can be turned back in mid-flight, and
    swallows the cover's keys while it is open; it is put away when the cover is left. Its texts are
    `cover.author_*`, `cover.book_*`: a name, a title and an address are not translated (parity tested); the book
    follows the user's own citation (Humes, Ana Flora Pereira de Castro, et al., 1984), and the LinkedIn profile was
    NOT read (the site refuses automated reads): the role and education lines are the user's own words (ESSS,
    Escola Politécnica da USP, Politecnico di Milano). Above the title stands the project's purpose, one line
    (`cover.purpose`: an interactive laboratory of numerical methods). The keyboard reads `focusWidget()`, which works in an inactive window too, the
    arrows move along the journey (up and left: previous, down and right: next), and the focus ring shows only for a
    focus that came by the keyboard. The cover's style sheet is its own (`cover.sheet`: colours only, the fonts are set
    in code so that letter spacing works), its texts are in `locales/<language>/cover.json`.
  - Theme: `palette.BACKGROUND` (page), `palette.CARD` (lab cards and their figures), `palette.SLATE` (a reference
    curve, light and wide under the method's colour); surfaces told apart by tone, not borders (`palette.TRACK`, `HOVER`,
    `PRESSED`, `PILL`, `LIFT`, the aside tints); `style.redesign_sheet` styles the new widgets; `style.HEADING_FONT` is
    Segoe UI. Apple-style pass (skill apple-design, approved 2026-10-08): `lab_views.Segmented` (a track, the chosen
    segment a pill that slides from where it is, `style.motion_allowed()` honours Windows' "Show animations"), pressed
    states on the press, `Lab.notice` for a neutral remark in the figure's corner, drags keep the grab offset (`grip`).
    No animation of computed curves: intermediate frames would be curves nobody computed (directive §11). Frames
    that reveal the stages of one computed construction (a tangent, then its crossing) are fine: every frame is exact.

## Rules
- No black boxes: each method is implemented explicitly, with the book's names and symbols, citing its section in the docstring (never an invented section or reference: directive §10). NumPy/SciPy routines appear only in `tests/` and in `library.py`, the industrial comparison: each case solved again by the NumPy/SciPy routine doing the same job (SAME: must agree to rounding; REFERENCE: the difference is our method's own error), tested for every case; SciPy is optional at run time. Never form an explicit inverse to solve a system.
- The cores are the main part of the project: faithful to the book's idea, easy to read for someone who knows a little Python (pseudocode-like, self-explanatory, no comments; not the shortest, not the most efficient). The Code panel shows them without docstrings; their parts are described in `gui/code_notes.py` (a test checks every anchor). Ruff's B007/B905 are off for the core modules.
- Algorithms stay general and reusable (e.g. Gauss-Legendre points for any n, computed, not tabulated). Concrete FEA content (stiffness matrices, shape functions, Bᵀ D B, M ü + C u̇ + K u = f) belongs on the chapter's FEA page, computed by the app, not hard-coded from pictures (directive §11).
- Every number shown is computed (directive §10): define each measure (error, residual, evaluations, steps, factorizations); a sampled maximum is called a sampled maximum; operation counts are never presented as measured times; check the example for symmetries or special exactness that change its reading. Keep the distinctions of directive §6 and the cautions of §9.
- Graphics represent the computation implemented (directive §11): no smoothing that invents values, no areas that are not the rule, reference / approximation / samples / auxiliary constructions distinguished, clippings and scale changes indicated.
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with a short neutral reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference. Tolerance 0 means every printed digit agrees (`analysis._matches`). Three note kinds: `verified`, `known_difference`, `expected_failure`; `tests/test_analysis.py` checks every case against its note.
- Every topic of a chapter has one page with its labs and its code (`TOPIC_CODE`, with its parts: a test checks every anchor) (`tests/test_labs.py`, `tests/test_gui_data.py`); its cases are not shown, they validate the cores against the book. The tests enforce these links. Every case is the example or a variant of exactly one topic (tested). When a chapter's redesign changes these requirements (e.g. a topic folded into another, as Legendre into Gauss-Legendre), change the tests deliberately with it, never delete a check silently.
- Adding a method: the core in its chapter module, a record in `records/`, `cases.METHOD_PROBLEMS/METHOD_PARAMETERS/METHOD_REQUIRES` (+ `PROBLEM_KEYS` and `build_problem` for a new problem kind), `analysis.METHODS`, `library.CHECKS`, and a topic (or variant) in the chapter's `chapter.toml`; the page that shows the idea has its entry in `code_notes.TOPIC_CODE`.
- Look (directive §4, §11): dark charcoal theme, cyan the main accent, discreet extra colours to tell methods apart, thin borders, generous spacing, compact sidebar, plots with a large useful area, no decoration competing with the content; keyboard navigation and contrast. Colours live in `palette.py`, shared by `gui/style.py` and the explorers; one meaning per colour, consistent across a chapter's plots. (The previous 3Blue1Brown/manim palette is the current implementation; the first chapter chat that rebuilds the theme replaces it for all.) Computer Modern for formulas; code panel in VS Code's Dark+ colours.
- Two languages for what the reader reads, English and Português (Brasil) (a box at the right end of the chapter bar; remembered in QSettings); code, identifiers, comments, commit messages and the log stay English, and Portuguese letters appear in no `.py` file but the name of the language (`tests/test_i18n.py`). Portuguese follows Humes' vocabulary (condensação pivotal, termos independentes, mal condicionado); the decimal point stays a point in both. No interface text in a widget: `i18n.get_text("key", default, **params)`, catalogs in `numerical_fundamentals/i18n/locales/<language>/*.json`. Long English prose stays in the data modules as the default of a key; `gui/localize.py` overlays the translation (`collect_keys(chapter)` lists what a chapter needs). Every new or changed text of a chapter comes with its Portuguese: use the project skill `translate-topic`.
- Notation follows the international literature, consistent between formulas, plots and code (directive §6); the symbols fixed by the content audit of 2026-10-11 are listed in "The content audit of 2026-10-11" (r root, x* / x̂ / x̃, ε_mach, E, ‖f − g‖², e_max). The later apps of the series adapt to this notation.
- Conventions (as CAE): snake_case modules and functions, PascalCase classes, the file header banner, type hints with `np.ndarray`, files opened with an explicit `encoding` (TOML in binary mode), `CHANGELOG.md` in Keep a Changelog format, version only in `numerical_fundamentals/__init__.py`.
- Questions to the user only when indispensable information is missing; routine reversible decisions are taken and reported (directive §13). Report at the end: what was implemented, how it was validated, which concrete limitations remain.

## Findings that shape the design
- The book computes in decimal floating point with t significant digits (t = 2 to 4; 8 in book chapter 6). In double most of its printed tables still agree digit by digit; where its arithmetic changed a printed digit the case is a known difference. The removed t-digit machinery is in git history (before branch `topic-navigation`).
- Book misprints found so far (kept as known differences or documented in tests): book ch. 3 Table 1.1 M₈; book ch. 4 Ex. 3.1 takes cos 4.5 as positive; book ch. 6 Simpson bound 2.792528e-6 for 2.7925314e-6.

## Gotchas
- Edit scripts with backslashes (LaTeX: `\frac`, `\varphi`, `\neq`) or triple quotes must be written to a file with the Write tool, not passed through a shell heredoc (Git Bash collapses `\\` and turns `\f`, `\v`, `\n` into control characters; `test_no_control_characters_in_the_sources` catches it). Run them with `PYTHONUTF8=1`; the console is cp1252, so print to a file and read it.
- Windows PowerShell 5.1 `Set-Content -Encoding utf8` writes a BOM, which tomllib refuses: edit TOML files with Python or the editor tools.
- Never `splitter.setSizes` with the hidden details panel: it keeps width 0 when it opens.
- matplotlib's mathtext has no `\big`, `\Big` or `\tfrac`: use `\left( \right)` and `\frac`. Computer Modern (`cmr10`) has no accented letters in plain text: give a fallback family.
- In gui/style.py the module `palette` is imported as `manim`: the function `palette(theme)` builds the QPalette.
- Caches keyed by text must include the language. `clear_layout` leaves widgets alive until the event loop runs: tests that read labels filter with `isVisibleTo(window)`.
- Qt `offscreen` has no fonts (tofu boxes in captures): capture screenshots with the real platform.
- Qt style sheets drop a rule with an invalid selector without a word (`QSlider:focus::handle` made the whole slider a
  filled bar): style one sub-control per rule. Never `.upper()` a text with Greek letters: σ becomes Σ.
- Shell heredocs also turn `\n` inside Python strings into real newlines, and in this harness a heredoc with an apostrophe
  fails to parse: edit scripts go in a file (Write tool). `sed -i` rewrites a CRLF file with LF: edit with Python instead.
- The labels of a lab (note, caption, metric, tip) are rich text: a `<` starts a tag and eats the rest (write "k below j" in
  words). A new hook of `Lab` must not have the name of a helper of some lab (`RootsLab.label` existed: the hook is `naming`;
  `tests/test_labs.py` calls it on every lab).
- New widgets of a page are not `isVisibleTo(window)` until the event loop runs: window tests call `processEvents()` first.
  A QTimer restarted in a loop (`setInterval`) never fires: wait for frames by time.
- A note may name another case by its folder name; `test_notes_name_only_existing_cases` fails when a pruned case is still named. Case `order` values must increase within a chapter: renumber after adding or removing a case.
- A scratch script must not have the name of a standard module (`numbers.py` broke `import numpy`).
- A text of a lab that takes parameters goes through `str.format`: write no literal braces in it ("{1, x}" is built in
  the code). Text drawn on a figure is plain: a subscript is a Unicode one (σₕ), not `_h`.
- An edit script that reads with `read_text` and writes the text back turns a CRLF working copy into LF (git still
  stores LF, but the file differs from its neighbours): read the bytes, replace `\r\n` by `\n`, edit, and write
  `\r\n` back.
- `hasFocus()` and `focusInEvent` need the active window, which a test run in the background does not have: a test of
  keyboard navigation reads `focusWidget()` and sends a `QFocusEvent` itself (`tests/test_cover.py`).
