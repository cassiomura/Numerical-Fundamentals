# CLAUDE.md — Numerical Fundamentals wing

This folder is the package of Numerical Fundamentals, a repository of its own again since 2026-10-29 (a wing of CAE
Fundamentals from 2026-10-14 to 2026-10-29).
The repository rules (git, privacy, commands, CI, the language of the answers, the CHANGELOG, the version) are those
of the `CLAUDE.md` at the root and are not repeated here. These are the rules of the wing; Claude Code loads this file
when it works in this folder. Keep it short (`tests/numerical/test_repository.py` checks it): the chapters, the
architecture tour and the gotchas are in `ARCHITECTURE.md`, read it before changing the code; detail belongs in the
docstring of the module it describes.

Status (2026-10-14): a cover and six dominant laboratories, bilingual (English / Português), with optional real-Python
reading panels (the FEA application pages were removed on 2026-10-29); an application of its own since 2026-10-29, with its
version (`numerical_fundamentals/__init__.py`); its look is `fundamentals_ui/`. Web only since 2026-12-21: the site
(`web/`) shows the package, and the desktop window was removed after 2.0.0 (the tag `v2.0.0` keeps it).

## Authority
The course was designed in the author's own notes, which are not in the repository; this file is their public
summary. Where a machine has them, its `CLAUDE.local.md` says where they are and which prevails; never cite or quote
them in the code, the README or the changelog. Above every older note stand two decisions (2026-10-14 and
2026-10-29): an application of its own whose look is the one shared with CAE Fundamentals (`fundamentals_ui`); it is
about the numerical methods only, with no FEA application page and no link to or from CAE Fundamentals, which uses
its algorithms; it imports nothing of `cae_fundamentals` or `cae_lab`. The section "Content rules" below holds the
author's later decisions: they prevail over an older design note.

## What this wing is
A virtual, interactive museum of the main concepts and methods of an undergraduate numerical methods course, for
graduates who want to revisit the methods; a pure numerical methods course (since 2026-10-29): no finite element
motivation in its texts. Not a complete course, not an exercise platform, no obligatory path. In the chapter order
each chapter uses the ones before it: linear systems → roots (Newton) → least squares → interpolation → numerical
integration → ODEs; floating point and splines are not in it.

Everything runs in IEEE double; the course at a glance is in `ARCHITECTURE.md`.

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984.

## Commands (the wing's; the rest at the root)
- `python -m pytest tests/numerical -p no:faulthandler` (the wing's tests, about 2 minutes). One case: `python -m pytest tests/numerical/test_analysis.py -k Newton_bad_start -p no:faulthandler`
  (case tests are parametrized by the case's folder name).
- The site: `python web/build.py`, then serve the folder it writes (root `CLAUDE.md`); `tests/test_web.py` drives every
  laboratory through the bridge as the page does.
- The theme names the faces (Segoe UI, Cambria, Consolas) of Windows; a browser without them gets the open face
  Selawik the site carries (`web/README.md`).

## Rules
- No black boxes: each method is implemented explicitly, with the book's names and symbols, citing its section in the docstring (never an invented section or reference). NumPy/SciPy routines appear only in `tests/numerical/` and in `validation/library.py`. Never form an explicit inverse to solve a system.
- The cores are the main part of the wing: faithful to the book's idea, easy to read for someone who knows a little Python (pseudocode-like, self-explanatory, no comments; not the shortest, not the most efficient). The code panel shows them without docstrings; their parts are described in `gui/code_notes.py`. Ruff's B007/B905 are off for the core modules. CAE Fundamentals (another repository) imports `linear_systems`, `roots` and `integration`: changing one changes its [K] and results, so it moves to a new version only on purpose (root `CLAUDE.md`).
- Algorithms stay general and reusable (e.g. Gauss-Legendre points for any n, computed, not tabulated). Concrete FEA content (stiffness matrices, shape functions, Bᵀ D B, M ü + C u̇ + K u = f) has no page in this wing (since 2026-10-29): it belongs to CAE Fundamentals.
- Every number shown is computed: define each measure (error, residual, evaluations, steps, factorizations); a sampled maximum is called a sampled maximum; operation counts are never presented as measured times; check the example for symmetries or special exactness that change its reading. Keep apart: error and residual; absolute and relative, local and global error; conditioning of the problem and stability of the algorithm; stability and accuracy; degree of interpolation and of exactness. Never claim that nodal values are exact, stresses continuous between elements, every stiffness matrix fit for Cholesky, a factorization reusable after any change, reduced integration always good, every implicit method unconditionally stable, or a small residual a small error.
- Graphics represent the computation implemented: no smoothing that invents values, no areas that are not the rule, reference / approximation / samples / auxiliary constructions distinguished, clippings and scale changes indicated. No animation of computed curves (intermediate frames would be curves nobody computed); frames that reveal the stages of one computed construction are fine. (The cover, 2026-12-24: its curves change only by the reader's hand, computed again at each move.)
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with a short neutral reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference. Tolerance 0 means every printed digit agrees (`analysis._matches`). Three note kinds: `verified`, `known_difference`, `expected_failure`; `tests/numerical/test_analysis.py` checks every case against its note. At most five cases per chapter.
- Every main lab mode has a real code reading (`gui/lab_code.py`), and every validation case remains the example or a variant of exactly one validation topic (`tests/numerical/test_labs.py`, `tests/numerical/test_gui_data.py`, `tests/numerical/test_cases.py`). When a change alters these requirements, change the tests deliberately with it, never delete a check silently.
- Adding a method: the core in its chapter module, a record in `validation/records/`, `cases.METHOD_PROBLEMS`, `METHOD_PARAMETERS`, `METHOD_REQUIRES` (+ `PROBLEM_KEYS` and `build_problem` for a new problem kind), `analysis.METHODS`, `library.CHECKS`, a case folder, and a validation topic or variant in `chapter.toml`; a method exposed in a main lab has its reading in `gui/lab_code.py` and its notes in `code_notes.TOPIC_CODE`.
- Look: the LAB's slate and cyan (`fundamentals_ui/theme.py`, written into the page by `web/build.py`), discreet extra colours to tell methods apart, surfaces told apart by tone and not by borders (but the cover's panels, with a 1 px edge since 2026-12-24), generous spacing, large plots, no decoration; keyboard navigation and contrast. Colours live in `palette.py` and `gui/style.py`: one meaning per colour across a chapter's plots. Computer Modern for formulas, VS Code's Dark+ for the code panel; legends as large as the controls, the reference curve light and wide under the method's colour.
- Two languages for what the reader reads, English and Português (Brasil) (chosen in the language box of the site's bar, which remembers it; the first visit follows the browser, a test starts in English, `i18n.DEFAULT_LANGUAGE`); code, identifiers, comments, commit messages and the log stay English, and Portuguese letters appear in no `.py` file of the package but the name of the language (`tests/numerical/test_i18n.py`). The decimal point stays a point in both. No interface text in the code: it lives in the catalogs. Every new or changed text comes with its Portuguese, in the book's vocabulary (condensação pivotal, termos independentes, mal condicionado, "cota" for a bound): the procedure and the vocabulary are in `.claude/skills/translate-topic/SKILL.md` (the skill `translate-topic`).
- Notation follows the international literature, consistent between formulas, plots and code. Symbols fixed (one meaning per symbol): `ε_mach` = 2⁻⁵² (`sys.float_info.epsilon`); `x*` a reference solution, `x̂` a computed one, `x̃` the solution of a perturbed system; `E` Young's modulus only (chapter 3's integrated squared error is `‖f − g‖²`, chapter 6's largest error `e_max`); `r` the root of chapter 2. Kept on purpose, the usual symbol of each field: `R` (force residual in chapter 2, amplification factor in chapter 6), σ, κ, h, q, k, P, L.
- The book is copyrighted: no page, figure or prose of it is in the repository, only the numbers of its worked examples with their source. The package never reaches the network and writes no file (`tests/numerical/test_repository.py`). The icons are the project's own, and no file of another author without its licence. The site (`web/`) loads Pyodide, NumPy and matplotlib from jsDelivr at a pinned version, sets no cookie and runs no analytics, and carries the open face Selawik with its licence, since a browser has no Segoe UI (`web/README.md`). Text files are opened with an explicit `encoding` (TOML in binary mode).
- Ask the author about every relevant mathematical or numerical choice instead of deciding it silently. Software architecture is decided, explained briefly and listed for veto. Other questions only when indispensable information is missing; routine reversible decisions are taken and reported. Report at the end: what was implemented, how it was validated, which concrete limitations remain.

## Content rules (the author's decisions; they refine the design notes)
- **Laboratory first** (2026-10-13): the chapter is an interactive installation. Controls change real mathematics.
  The book carries theory; enough explanation of data, measures and limitations stays to read the experiment.
- **Code as curiosity**: "View code" opens a panel alongside the same lab, with one actual method/function first,
  a short explanation and interactive line notes; related real functions open on demand. Small means a small reading
  unit, never a shortened or illustrative algorithm different from the computation. No rendering/control plumbing.
  Opening code preserves state; an active method/mode change updates it; the language changes with the page.
- **No theory navigation**: no fundamentals subpages or cards, no topics on cover tiles, no "In the journey" text.
  The old theory pages, their standalone labs and their texts were removed (the author's decision, 2026-11-29): the
  package holds only what a screen opens. A chapter is its Overview (`CHAPTER_DESIGNS`). Validation topics/cases stay
  independent.
- **No FEA pages** (2026-10-29, replacing the temporary MEF access): the six FEA application pages, their labs, the
  "Show FEA applications" toggle and Ctrl+Shift+F were removed; the chapter has no column of pages.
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
  courses without the author's choice. Alves Filho is not named on the site.

## Working on the wing
- A change to a chapter stays in that chapter: `benchmarks/humes/<folder>/`, its core, its `validation/records/` module, its `explorers/` modules, its Overview (`gui/pages_<subject>.py`), its entries in `gui/code_notes.py` and `validation/library.py`, and its locale files (`content_<subject>.json`, `explorer_*.json`). A shared piece (`explorers/lab.py`, `web/bridge.py`, `web/shell/`, the theme) is changed for all six chapters and tested on all six.
- A change that must not alter a figure is proved by drawing every laboratory state before and after and comparing the pictures pixel by pixel; a change to the page is checked in a browser, on a desktop's size and a phone's.
- At the end: update "Chapters" in `ARCHITECTURE.md` if the content changed and the root `CHANGELOG.md` (and the machine's `CLAUDE.local.md`, where it keeps the state).

## Findings that shape the design
- The book computes in decimal floating point with t significant digits (t = 2 to 4; 8 in book chapter 6). In double most of its printed tables still agree digit by digit; where its arithmetic changed a printed digit the case is a known difference.
- Book misprints found so far (kept as known differences or documented in tests): book ch. 3 Table 1.1 M₈; book ch. 4 Ex. 3.1 takes cos 4.5 as positive; book ch. 6 Simpson bound 2.792528e-6 for 2.7925314e-6.
