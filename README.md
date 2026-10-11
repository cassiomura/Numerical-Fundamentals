<p align="center">
  <img src="numerical_fundamentals/gui/assets/app_icon.svg" width="88" alt="Numerical Fundamentals icon: a curve crossing the axis at its root">
</p>

<h1 align="center">Numerical Fundamentals</h1>

<p align="center">
  An interactive laboratory of the numerical methods behind a finite element solver: six chapters to explore, every method written by hand in readable Python and seen at work.
</p>

<p align="center">
  <a href="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml"><img src="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3d4f72" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3d4f72" alt="MIT license"></a>
</p>

<p align="center">
  <img src=".github/readme/cover.webp" alt="The cover of Numerical Fundamentals: the six chapters as one journey, from linear systems to ordinary differential equations, each with a picture of its method computed by the app, one sentence about the problem it answers and the names of its fundamentals.">
</p>

<p align="center">
  <img src=".github/readme/window.webp" alt="A chapter of Numerical Fundamentals: on the left its pages (the overview, the fundamentals and the finite element application); in the centre the laboratory of the chapter, a figure moved with sliders and the mouse over a strip of computed results, with a link to the page that explains what is on screen.">
</p>

## Overview

Numerical Fundamentals revisits a first course in numerical methods for someone who has already taken it: the principles to remember, the methods, and the choices between them. It follows Humes, Melo, Yoshida & Martins, *Noções de Cálculo Numérico* (1984), and the MAP3121 syllabus, and prepares the way to Quarteroni's *Numerical Models for Differential Problems* and to the finite element solver of [CAE Fundamentals](https://github.com/cassiomura/CAE-Fundamentals).

Less is more: each topic is kept because the idea it shows is at work inside a finite element solver (Newton-Raphson, the LU of the stiffness matrix, its condition number, shape functions as interpolation, Gauss points, time stepping). Everything runs in IEEE double, as Quarteroni and a solver do.

The window opens on a cover, the map of the six chapters as one journey: each card shows its chapter's method at work in a picture computed by the app. A chapter has the same three kinds of page, listed in the left column:

- **Overview**: one laboratory that shows the chapter's method at work, with few controls (sliders, a click on the figure, the arrow keys), a compact strip of computed results (a lamp gives the sentence that reads them, "Measures" says what each one is), a link to the page that explains what is on screen, then the cards of the fundamentals.
- **Fundamentals**: two or three pages (observe, experiment, explain) with their own small laboratories, the formulation, the hypotheses, the error, cost or stability, and the limits of each method. Each page has a **Python code** button: the cores that run, coloured as in VS Code, with their parts described.
- **FEA application**: where the chapter's idea takes part in a finite element analysis, as a chain from the field to the interpreted result, with a small experiment (a bar, a truss, a Q4 element, an oscillator).

The window speaks **English** and **Português (Brasil)**, changed at any time with the box at the right end of the chapter bar (English is the default, and the choice is remembered). All the chapters are translated, with the vocabulary of Humes.

The look is a dark screen in charcoal tones with cyan as the accent and, in the plots, the hues of 3Blue1Brown's manim, each with one meaning in a chapter (blue the function or the main object, yellow what is being computed, teal the solution, red an error, slate a reference). The code a page shows is the code that runs, coloured as in VS Code: each method is a short function written as the book states it, without comments, readable by someone who knows a little Python. Hovering one of its described parts marks its lines. No library replaces a method the book teaches; NumPy is only the container of vectors and matrices, and NumPy or SciPy solve each example of the book again as an independent check, in the tests.

## Chapters

The chapters tell the mathematical journey to a finite element solver: linear systems first, Newton's method early because the Gauss points need it, and numerical integration as the destination.

| Chapter | Topics |
|---|---|
| 1. Linear systems | a 2 × 2 system as two lines: elimination, PA = LU and Cholesky with the factors reused, the sensitivity of the solution; LU with pivoting; Cholesky; conditioning (κ₂, residual and error, the Hilbert matrices); K u = F of a bar with its supports and load cases |
| 2. Roots of equations | fixed-point iteration (four rewritings of one equation, the guarantee on an interval); Newton's method as a fixed-point iteration, its failures, and Newton for systems; a nonlinear truss solved with an updated or a frozen tangent |
| 3. Least squares | fitting points (residuals, the normal system); approximating functions (inner product, projection); orthogonal bases (the Gram matrix, each coefficient on its own); a stress field fitted to sampled values |
| 4. Interpolation | polynomial interpolation (the Lagrange basis, the barycentric form); the interpolation error, Runge and the Chebyshev nodes; Hermite; a tapered bar and a cantilever beam built from shape functions |
| 5. Numerical integration | trapezoids and Simpson (integrate the interpolant); Gauss-Legendre for any n, with the Legendre polynomials and their roots by Newton's method; the stiffness of a four-node element, full and reduced integration |
| 6. Ordinary differential equations | Euler's method; Runge-Kutta methods (Heun and the classical order 4), for one equation or a system; accuracy and stability of the time step; M ü + C u̇ + K u = f in time, one vibration mode under four integrators |

## Validation

The cores are checked against the worked examples of the book. Every example carries a note, and a test checks that the computation agrees with it. A number printed in the book is matched digit by digit: the result, rounded to the printed decimals, must be the printed number.

- **Verified** (21 examples): the answer key matches, the method stops normally and every error bound holds.
- **Expected failure** (3 examples): the method fails where the theory says it may: Newton's method from a bad starting point, Cholesky on a singular matrix (a zero pivot), and Euler's method on an undamped oscillation, which it amplifies at every step.
- **Known difference** (5 examples): the result differs from the book's, and the note says why. Three of the book's tables were computed with 3 or 8 significant digits; in Example 3.1 of the least squares chapter the book takes cos 4.5 as positive, so its fit is 0.9861 x + 1.64 cos x instead of 1.004 x + 1.013 cos x; and on the Hilbert matrix H₈ the error of order 10⁻⁷ is the condition number at work, shared by numpy.linalg.solve.

The examples live in [`cases/`](cases), one folder per case with a `case.toml` that holds the problem, the method, the answer key and the note; each chapter's `chapter.toml` lists its pages and the cases that validate them. The code that reads, runs and checks them is [`numerical_fundamentals/validation/`](numerical_fundamentals/validation); the window does not show the cases and never loads that package.

## Getting started

Requires **Windows** and **Python 3.11 or newer** from [python.org](https://www.python.org/downloads/) (the window uses the fonts of Windows; other systems were not tried. The Python of the Microsoft Store keeps its files in a folder too long for the libraries of the window: the launcher says so and stops).

**To use it, without a terminal**: download the repository as a ZIP, extract it and double-click `Abrir Numerical Fundamentals.bat` (or open [`run_app.py`](run_app.py) in VS Code and press Run). The first run prepares a private Python environment with what the window needs (NumPy, matplotlib and PySide6: about 110 MB to download, 360 MB in `%LOCALAPPDATA%\NumericalFundamentals`), which takes a few minutes and an internet connection; the next ones open the window at once. Nothing is installed in your own Python, and deleting that folder removes everything.

**To work on it**:

```bash
git clone https://github.com/cassiomura/Numerical-Fundamentals.git
cd Numerical-Fundamentals
python -m pip install -e ".[dev]"     # the package and its test tools (editable mode)
python -m numerical_fundamentals      # opens the window
```

Checked on Python 3.11 and 3.12, from NumPy 1.26, matplotlib 3.8 and PySide6 6.7 to the newest of October 2026 (NumPy 2.5, matplotlib 3.11, PySide6 6.12).

The book's examples run from a script, without the window:

```python
from numerical_fundamentals.validation.analysis import run_case
from numerical_fundamentals.validation.cases import load_cases

case = next(c for c in load_cases(2) if c.name == "Newton_exp_minus_two")
result = run_case(case)
print(result.value, result.stop_reason.text)            # 0.6931471805599453 Stopped: the requested precision was reached.
print([column.key for column in result.table.columns])  # the table: n, x, fx, dfx, dx
```

The methods themselves are plain functions:

```python
from numerical_fundamentals.roots import newton

newton(lambda x: x * x - 2, lambda x: 2 * x, 1.0, 1e-12)[-1]   # 1.414213562373095
```

Tests and lint: `python -m pytest` (add `-m "not gui"` to skip the window tests) and `python -m ruff check .`.

## The code

| Where | What |
|---|---|
| `numerical_fundamentals/roots.py`, `linear_systems.py`, `least_squares.py`, `interpolation.py`, `integration.py`, `ode.py` | the readable cores: one plain function per method, the code the window shows; they depend on nothing but each other |
| `numerical_fundamentals/explorers/` | the laboratories, without Qt: what each one computes from the cores, draws and measures |
| `numerical_fundamentals/gui/` | the window (PySide6): the pages of each chapter as data, the views that show them, the cover, the style |
| `numerical_fundamentals/i18n/` | the texts, in English and Português (Brasil) |
| `numerical_fundamentals/validation/` | the book's examples read from `cases/`, run and checked against their answer keys, and solved again by NumPy and SciPy; used by the tests, never by the window |
| `tests/` | the cores against the book, every number a page quotes against its laboratory, the window, the translation, and the rules above (only `gui/` imports Qt; the window never loads the validation; no library routine replaces a method; the window never reaches the network) |
| `AGENTS.md` | the rules of the project, written for coding agents and useful as a map for a person (`CLAUDE.md` only imports it) |

## Reference

- Humes, A. F. P. C., Melo, I. S. H., Yoshida, L. K. & Martins, W. T. *Noções de Cálculo Numérico*. McGraw-Hill do Brasil, 1984.
- Next in the series: Quarteroni, A. *Numerical Models for Differential Problems*. Springer.

## License

MIT: see [LICENSE](LICENSE).
