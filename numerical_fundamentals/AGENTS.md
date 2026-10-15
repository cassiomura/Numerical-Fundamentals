# AGENTS.md — Numerical Fundamentals wing

This folder is the Numerical Fundamentals wing of CAE Fundamentals (one project since 2026-10-14, user's decision).
The repository rules (git, privacy, commands, CI, the language of the answers, the CHANGELOG, the version) are those
of the `AGENTS.md` at the root and are not repeated here. These are the rules of the wing. `CLAUDE.md` beside this file
only imports it. The root and this file together stay under 31 500 bytes (Codex stops reading at 32 KiB;
`tests/numerical/test_repository.py` checks it): the chapters, the architecture tour and the gotchas are in `ARCHITECTURE.md`,
read it before changing the code; detail belongs in the docstring of the module it describes.

Status (2026-10-14): a cover and six dominant laboratories, bilingual (English / Português), with optional real-Python
reading panels and session-only access to FEA pages; it still opens alone (`python -m numerical_fundamentals`) until the
wings share one window.

## Private context (git-ignored: on the author's machine only)
Never commit or quote these, and never cite the directive, the guides or the audits in the code or the README (only
the instructions do). Any agent reads the first two before changing the wing's content:
- `docs/numerical_fundamentals/CLAUDE_local_numerical.md`: the user, the machine and the decisions of the wing until
  the merge (the root `CLAUDE.local.md` holds the present state).
- `docs/numerical_fundamentals/master_directive.md` (in Portuguese): the identity of the wing, cited as "directive §n".
- `docs/numerical_fundamentals/chapter_guides/<n>_<subject>.md`: the design guide of each chapter (n is the app's
  chapter number). Read it before changing that chapter.
- `docs/numerical_fundamentals/audits/` (every decision in full), `docs/numerical_fundamentals/knowledge_notes.md` (the
  reference book's worked examples with their numbers), the author's private Knowledge folder outside this repository
  (the sources), `prototypes/numerical_fundamentals/` (tools).

## Governing documents (in this order of authority)
1. **The chapter design guide** of the chapter being worked on. It complements the master directive and prevails over
   it in a conflict.
2. **The master directive**: the identity of the wing. Its §14 (the museum identity, the lab as the core of the
   chapter, how a subpage opens, contextual access, references) is later than the six guides: on those subjects it
   prevails over a guide written before it.
3. **This file**. Where a rule here conflicts with 1 or 2, 1 and 2 win; fix the rule here in the same change. The
   exception is the section "Content rules decided by the user": those are the user's later decisions (2026-10-08 to
   2026-10-13) and prevail over a guide or over §0 to §13 of the directive.
4. **Above all three, the user's decisions of 2026-10-14** (root `AGENTS.md`, "Wings of the application"): one product
   whose look is the LAB's (this wing's own theme is temporary), the real case of the CAE as the trigger and this wing
   as the explanation. The FEA pages of chapters 1, 4 and 5 give way to bridges from the CAE; those of 2, 3 and 6 stay
   until the CAE has non-linear analysis, stress recovery and modal analysis.

## What this wing is
A virtual, interactive museum of the main concepts and methods of an undergraduate numerical methods course, for
graduated professionals who work with simulation (structural FEA, e.g. Ansys) and want to revisit the methods and
reconnect them to finite element practice. Not a complete course, not an exercise platform, no obligatory path. The
chapter order tells the mathematical journey that makes a finite element solver possible: linear systems → roots
(Newton) → least squares → interpolation → numerical integration → ODEs; floating point and splines are not in it.

It opens on a **cover**, the map of the six chapters. Each chapter has a dominant interactive laboratory. "View code"
opens one small unit of the actual Python beside it (below in a narrow window); optional functions open on demand. It
is a curiosity, not a programming lesson or a theory course. A verified Humes topic in the code panel points to deeper
study. The preserved **"FEA application"** pages become accessible only with "Show FEA applications", off at launch,
shared across chapters for this session only. Everything runs in IEEE double.

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984.

## Commands (the wing's; the rest at the root)
- `python -m numerical_fundamentals` (the window, alone).
- `python -m pytest tests/numerical -p no:faulthandler` (the wing's tests, about 2 minutes; `-m "not gui"` skips the
  window tests). One case: `python -m pytest tests/numerical/test_analysis.py -k Newton_bad_start -p no:faulthandler`
  (case tests are parametrized by the case's folder name).

## Rules
- No black boxes: each method is implemented explicitly, with the book's names and symbols, citing its section in the docstring (never an invented section or reference). NumPy/SciPy routines appear only in `tests/numerical/` and in `validation/library.py`. Never form an explicit inverse to solve a system.
- The cores are the main part of the wing: faithful to the book's idea, easy to read for someone who knows a little Python (pseudocode-like, self-explanatory, no comments; not the shortest, not the most efficient). The code panel shows them without docstrings; their parts are described in `gui/code_notes.py`. Ruff's B007/B905 are off for the core modules. `cae_fundamentals/numerical/` holds a copy of three cores taken at `edd30e4`: whoever changes a core says whether that copy needs it too (one source is a later sub-project).
- Algorithms stay general and reusable (e.g. Gauss-Legendre points for any n, computed, not tabulated). Concrete FEA content (stiffness matrices, shape functions, Bᵀ D B, M ü + C u̇ + K u = f) belongs on the chapter's FEA page, computed by the app, not hard-coded from pictures.
- Every number shown is computed: define each measure (error, residual, evaluations, steps, factorizations); a sampled maximum is called a sampled maximum; operation counts are never presented as measured times; check the example for symmetries or special exactness that change its reading. Keep apart: error and residual; absolute and relative, local and global error; conditioning of the problem and stability of the algorithm; stability and accuracy; degree of interpolation and of exactness. Never claim that nodal values are exact, stresses continuous between elements, every stiffness matrix fit for Cholesky, a factorization reusable after any change, reduced integration always good, every implicit method unconditionally stable, or a small residual a small error.
- Graphics represent the computation implemented: no smoothing that invents values, no areas that are not the rule, reference / approximation / samples / auxiliary constructions distinguished, clippings and scale changes indicated. No animation of computed curves (intermediate frames would be curves nobody computed); frames that reveal the stages of one computed construction are fine.
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with a short neutral reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference. Tolerance 0 means every printed digit agrees (`analysis._matches`). Three note kinds: `verified`, `known_difference`, `expected_failure`; `tests/numerical/test_analysis.py` checks every case against its note. At most five cases per chapter.
- Every main lab mode has a real code reading (`gui/lab_code.py`), and every validation case remains the example or a variant of exactly one validation topic (`tests/numerical/test_labs.py`, `tests/numerical/test_gui_data.py`, `tests/numerical/test_cases.py`). When a change alters these requirements, change the tests deliberately with it, never delete a check silently.
- Adding a method: the core in its chapter module, a record in `validation/records/`, `cases.METHOD_PROBLEMS`, `METHOD_PARAMETERS`, `METHOD_REQUIRES` (+ `PROBLEM_KEYS` and `build_problem` for a new problem kind), `analysis.METHODS`, `library.CHECKS`, a case folder, and a validation topic or variant in `chapter.toml`; a method exposed in a main lab has its reading in `gui/lab_code.py` and its notes in `code_notes.TOPIC_CODE`.
- Look (temporary, until the LAB's theme is the product's): dark charcoal theme, cyan the main accent, discreet extra colours to tell methods apart, surfaces told apart by tone and not by borders, generous spacing, large plots, no decoration; keyboard navigation and contrast. Colours live in `palette.py` and `gui/style.py`: one meaning per colour across a chapter's plots. Computer Modern for formulas, VS Code's Dark+ for the code panel; legends as large as the controls, the reference curve light and wide under the method's colour.
- Two languages for what the reader reads, English and Português (Brasil) (a box at the right end of the chapter bar; remembered in QSettings; English the default, `i18n.DEFAULT_LANGUAGE`); code, identifiers, comments, commit messages and the log stay English, and Portuguese letters appear in no `.py` file of the package but the name of the language (`tests/numerical/test_i18n.py`). The decimal point stays a point in both. No interface text in a widget. Every new or changed text comes with its Portuguese, in the book's vocabulary (condensação pivotal, termos independentes, mal condicionado, "cota" for a bound): the procedure and the vocabulary are in `.claude/skills/translate-topic/SKILL.md` (a skill for Claude Code, a file to read for any other agent).
- Notation follows the international literature, consistent between formulas, plots and code. Symbols fixed (one meaning per symbol): `ε_mach` = 2⁻⁵² (`sys.float_info.epsilon`); `x*` a reference solution, `x̂` a computed one, `x̃` the solution of a perturbed system; `E` Young's modulus only (chapter 3's integrated squared error is `‖f − g‖²`, chapter 6's largest error `e_max`); `r` the root of chapter 2. Kept on purpose, the usual symbol of each field: `R` (force residual in chapter 2, amplification factor in chapter 6), σ, κ, h, q, k, P, L.
- The book PDFs are copyrighted and stay private. The window never reaches the network (its one link, the author's profile on the About sheet, opens in the browser) and writes nothing but its settings (`tests/numerical/test_repository.py`). The icons are the project's own; no font is bundled.
- Ask the user about every relevant mathematical or numerical choice instead of deciding it silently. Software architecture is decided, explained briefly and listed for veto. Report at the end: what was implemented, how it was validated, which concrete limitations remain.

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

## Working on the wing
- A change to a chapter stays in that chapter: `benchmarks/humes/<folder>/`, its core, its `validation/records/` module, its `explorers/` modules, its pages (`gui/pages_<subject>.py`), its entries in `gui/code_notes.py` and `validation/library.py`, and its locale files (`content_<subject>.json`, `explorer_*.json`). A shared piece (`explorers/lab.py`, `gui/lab_views.py`, `gui/page_views.py`, the theme) is changed for all six chapters and tested on all six.
- A change that must not alter the window is proved by portraits: `prototypes/numerical_fundamentals/portraits_labs.py` (private) saves every view in both languages, rendered off screen at a fixed scale, and compares two sets pixel by pixel.
- At the end: update "Chapters" in `ARCHITECTURE.md` if the content changed, the root `CHANGELOG.md`, and the State in the root `CLAUDE.local.md`.

## Findings that shape the design
- The book computes in decimal floating point with t significant digits (t = 2 to 4; 8 in book chapter 6). In double most of its printed tables still agree digit by digit; where its arithmetic changed a printed digit the case is a known difference.
- Book misprints found so far (kept as known differences or documented in tests): book ch. 3 Table 1.1 M₈; book ch. 4 Ex. 3.1 takes cos 4.5 as positive; book ch. 6 Simpson bound 2.792528e-6 for 2.7925314e-6.
