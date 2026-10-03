# CLAUDE.md

Status: STAGES 1 TO 6 DONE (all seven chapters), 2026-10-03. Next: a final review of the whole app, then the optional industrial comparison. Current state and next steps: `CLAUDE.local.md` (private).

## What this project is
A didactic desktop application that reviews an undergraduate numerical methods course, written by hand and explained step by step, as **CAE Fundamentals** (the author's finite element app, github.com/cassiomura/CAE-Fundamentals) does for the finite element method. Audience: someone who already took the course and masters it, reviewing the principles, the methods and the choices between them before Quarteroni's _Numerical Models for Differential Problems_. Theory is condensed, but the core principle that governs each method is always shown. Series: this app → an app on Quarteroni → CAE Fundamentals.

**Less is more (user's rule, 2026-10-03):** at most 5 cases per chapter (6 only if indispensable), chosen for what they show about the finite element solver of CAE Fundamentals; a book topic the solver does not use is left out (and flagged to the user), not implemented for completeness. Each Core card says, in general terms (no CAE class names), where the chapter is at work inside a finite element solver. Build the numerical algorithms here, general and reusable (e.g. Gauss-Legendre points for any n), without concrete CAE element examples in new cases: the user couples them to CAE himself (2026-10-03).

Reference book: Humes, Melo, Yoshida & Martins, _Noções de Cálculo Numérico_, McGraw-Hill do Brasil, 1984. Private reference material (copyrighted PDFs, notes, design records) lives in git-ignored folders described in `CLAUDE.local.md`; nothing from them is committed.

## Commands
Always `python -m ...` (the Microsoft Store Python's Scripts folder is not on PATH). Ask before installing packages or changing the Python environment.
- `python -m pytest -p no:faulthandler` (all tests; `-m "not gui"` skips the window tests, which CI skips anyway)
- `python -m ruff check .` (never `ruff format`: hand-aligned tables are part of the style)
- `python -m numerical_fundamentals` (the window)

## Architecture (spec §5)
- Pure computation: `arithmetic` (IEEE double, exact, the book's F(B, t, m, M) on exact fractions), `expressions` (safe parser, evaluation in any arithmetic, LaTeX), `floating_point` (ch. 1), `roots` (ch. 2, with Newton for systems), `linear_systems` (ch. 3: one `triangularize` reused by Gauss, LU, refinement, inverse, the condition number and Newton for systems), `interpolation` (ch. 5), `integration` (ch. 6; `legendre_rule(n)` is meant to be reused by the CAE solver), `least_squares` (ch. 4), `ode` (ch. 7), `convergence`; every method returns a `results.MethodResult` (value, book-style `IterationTable`, `StopReason`, steps, hypotheses, bounds, operation counts).
- `cases.py` reads and validates `cases/<chapter folder>/<CASE>/case.toml` (and `chapter.toml` for Compare); `analysis.py` runs cases and Compare views for the window, the tests and scripts alike; `figures.py` draws with matplotlib, no Qt.
- `gui/` only presents: `style`, `widgets`, `equations`, `theory`, `core`, `summaries`, `main_window`. Nothing outside `gui/` imports Qt.

## Rules
- No black boxes: each method the book teaches is implemented explicitly, with the book's names and symbols, citing its section in the docstring. NumPy/SciPy appear only in `tests/` (as checks) and in `library.py`, the industrial comparison: each case solved again by the NumPy/SciPy routine doing the same job (SAME: must agree to rounding; REFERENCE: the difference is our method's own error), shown in Results and tested for every case; SciPy is optional at run time.
- Answer keys copied from the book are immutable: when the app computes something else, the case becomes `known_difference` with the reason; a number is never changed to make a test pass, and a tolerance is never widened to hide a difference.
- Three note kinds: `verified`, `known_difference`, `expected_failure`. `tests/test_analysis.py` checks every case against its note.
- Every new method gets equations (`gui/equations.py`), a theory (`gui/theory.py`), figure views (`figures.VIEWS`) and at least one case; the tests enforce the links.
- Look (gui/style.py, 2026-10-03, Claude as the user's design lead): light = engineering computation pad, dark = the original near-black theme (the user rejected a chalkboard, 2026-10-03); Bahnschrift headings, Computer Modern equations, Cambria digits; steps marked by rules, not filled bars; one bold element only, the result digit by digit (agreeing digits in ink, the rest in red pencil). The light series colours are validated (OKLab, Machado CVD): re-run the check when changing them. Not a copy of CAE Fundamentals' look.
- English only in the interface, code and comments; decimal point. Notation follows the international literature and Quarteroni (x̄ root, x̃ approximation, δ precision, k contraction constant, (f, g) inner product).
- Every difference from the reference is measured and explained, never hidden. Didactic first, simple GUI.
- Conventions (as CAE): snake_case modules and functions, PascalCase classes, the file header banner, type hints with `np.ndarray`, files opened with an explicit `encoding` (TOML in binary mode), `CHANGELOG.md` in Keep a Changelog format, version only in `numerical_fundamentals/__init__.py`.
- Step by step: each stage is usable on its own before the next starts. Stage plans live in `docs/superpowers/plans/` (private).

## Findings that shape the design
- The book computes in decimal floating point with t significant digits (t = 2, 3 or 4), rounding after every operation with ties away from zero; the residual of iterative refinement is computed with 2t digits. Exact fractions with a hand-written fl() reproduce the book's tables digit by digit.
- Decimal data in TOML are read through `Fraction(repr(x))`, so 4.26 is exactly 4.26 even when chopping.
- Book Ex. 5.2 (refinement) uses partial pivoting even though the text does not stress it.
- Book Ex. 4.1 (prescribed precision) rounds x₃ up "for safety" before the a posteriori test; without that directed rounding the 4-digit x₃ falls on the wrong side of the root.
