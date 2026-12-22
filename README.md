<p align="center">
  <img src="numerical_fundamentals/gui/assets/app_icon.svg" width="88" alt="Numerical Fundamentals icon: a curve crossing the axis at its root">
</p>

<h1 align="center">Numerical Fundamentals</h1>

<p align="center">
  An interactive laboratory of a first course in numerical methods: six chapters to explore, every method written by hand in readable Python and seen at work.
</p>

<p align="center">
  <a href="https://cassiomura.github.io/Numerical-Fundamentals/"><b>Open it in the browser →</b></a>
</p>

<p align="center">
  <a href="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml"><img src="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3d4f72" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-all%20rights%20reserved-3d4f72" alt="All rights reserved"></a>
  <img src="https://img.shields.io/badge/English%20%C2%B7%20Portugu%C3%AAs-3d4f72" alt="English and Português (Brasil)">
</p>

<p align="center">
  <img src=".github/readme/cover.webp" alt="The cover of Numerical Fundamentals in the browser: the title and the reader's visit at the left and, at the right, six chapter cards from linear systems to ordinary differential equations, each with a picture of its laboratory computed by the app, one sentence about the problem it answers and its methods.">
</p>

## Overview

Numerical Fundamentals revisits a first course in numerical methods for someone who has already taken it: the principles to remember, the methods, and the choices between them. It follows Humes, Melo, Yoshida & Martins, *Noções de Cálculo Numérico* (1984), and prepares the way to Quarteroni's *Numerical Models for Differential Problems*.

Less is more: each topic is kept for the idea it shows about computing with numbers (a factorization reused, the condition of a problem, the convergence of an iteration, the error of an interpolant, the exactness of a quadrature rule, the stability of a step). Everything runs in IEEE double.

Three things make it a laboratory and not a set of slides:

- **Every number on screen is computed** by the method it names, at the moment the reader moves something: a line of the system, the starting point of an iteration, a node of an interpolant, the step of an integrator. Nothing is animated that was not computed.
- **Every method is written by hand**, as the book states it. No library routine stands in for a method the course teaches: NumPy is only the container of vectors and matrices, and NumPy or SciPy solve each example of the book again as an independent check, in the tests.
- **The code is the one that runs.** "View code" opens, beside the experiment, the actual Python function that produced what is on screen.

The site speaks **English** and **Português (Brasil)**, changed at any time with PT | EN at the right end of the bar (the first visit follows the browser, and the choice is remembered). The experiment keeps its state while opening code, changing chapters or switching languages.

## Chapters

The site opens on a cover, the map of the six chapters. A chapter opens directly on its laboratory, with a few buttons and sliders, direct manipulation with the mouse or a finger and a keyboard alternative, the measures of the experiment and an optional explanation. There are no theory pages and no obligatory path: every chapter opens at any time, in any order.

Each chapter uses the ones before it: linear systems first, because Newton's method for systems and the normal equations of least squares solve them; Newton's method early, because the Gauss points are its roots; and the step of an ODE as the integral of its slope.

| Chapter | The experiment |
|---|---|
| 1. Linear systems | Two equations as two lines, with the matrix always visible. **Understand the system** by dragging a line; **explore the methods** on the same system: elimination, PA = LU with pivoting, Cholesky, the factors reused for a new right-hand side, and the conjugate gradient from a dragged x⁽⁰⁾, on the level curves of the energy, with the gradient method's zigzag beside it; **conditioning**, where a small relative change of the data moves the solution by a factor that κ₂ bounds. Two laboratories open apart: fill-in and reordering of a sparse matrix, and the convergence of the conjugate gradient with and without a preconditioner. |
| 2. Roots of equations | Fixed-point iteration and Newton's method compared on x³ − 2x − 5 = 0 from the same draggable start: the final error of the root, the iterations and the actual reason each one stopped, under the same residual test. |
| 3. Least squares | Fit five points by a line, with the squares of the residuals drawn; approximate x² on [0, 1] by a line the reader moves; or let the method find the best approximation with one, two or three monomial or orthogonal functions. |
| 4. Interpolation | Runge's function through n nodes, by one polynomial, by lines or by cubic Hermite pieces; equally spaced, Chebyshev or the reader's own nodes, moved along the function while the interpolant follows. |
| 5. Numerical integration | Trapezoids, Simpson and Gauss–Legendre with the same number of evaluations on four integrands; the Gauss contributions drawn as signed rectangles whose widths are the weights, and the three errors side by side. |
| 6. Ordinary differential equations | Euler and the classical Runge–Kutta method on y′ = −λy: change the step and the decay rate, select a trajectory, and compare accuracy, stability and the evaluations each one spends. |

<p align="center">
  <img src=".github/readme/conjugate_gradient.webp" alt="Chapter 1, Explore the methods, Conjugate gradient: at the left the lesson's three steps, the four methods and the command First step; in the figure the two equations as two lines, the starting point x(0) to drag and a level curve of the energy through it; at the right the update formula, the matrix A, the vector b and the first residual.">
</p>

<p align="center">
  <img src=".github/readme/integration.webp" alt="Chapter 5, Numerical integration: at the left the function, the rule, where each rule evaluates f and with what weight, and the number of points; the trapezoids under e to the x with five points, and at the right the error of the three rules at the same five evaluations: 0.00894 for the trapezoids, 3.70e-5 for Simpson, 6.54e-13 for Gauss-Legendre.">
</p>

### Fill-in and preconditioning

Two commands of chapter 1 open a laboratory apart, over the chapter, which keeps its state and follows the language of the page:

- **Fill-in and reordering** (from the Cholesky case): a sparse symmetric positive definite matrix, an arrow 5 × 5 or the 4 × 4 grid of 16 unknowns, is numbered in one of four orders (natural, reversed, shuffled, reverse Cuthill–McKee) and factored column by column. The graph of A, P A Pᵀ with its profile, and L with each new non-zero in gold show why the numbering of the unknowns decides the cost of a sparse factorization.
- **Convergence and preconditioning** (from the conjugate gradient): the m × m grid with its unknowns in different scales, solved with M = I and with the Jacobi preconditioner M = diag(A): the residual per iteration against the tolerance, and the iterations against κ₂ for every grid side.

<p align="center">
  <img src=".github/readme/fill_in.webp" alt="The fill-in laboratory apart: the graph of the arrow matrix with unknown 1 at the centre, the matrix P A P transposed with its profile shaded, and the factor L still empty; at the left the matrix, the order of the unknowns and the command Compute column 1; below, the non-zeros of A and of L and the fill-in.">
</p>

### View code

"View code" opens one small unit of the actual Python used by the current experiment, beside it (below it on a narrow screen, in a sheet on a phone): `newton_phi`, `lu_decomposition`, `conjugate_gradient`, `barycentric`, `gauss_legendre`, `runge_kutta4_step`. The functions it calls open on demand, hovering a described part of the code marks its lines, and a verified chapter, topic and page of Humes point to deeper study. The panel follows the method on screen. It is an optional curiosity: the laboratory is complete without it.

<p align="center">
  <img src=".github/readme/code.webp" alt="Chapter 2, Roots of equations, with the code panel open at the right: the fixed-point iteration in 11 steps beside Newton's method in 5 steps from the same start, their final errors below; the panel shows the function newton_phi in Python, a sentence about each of its parts and the reference to Humes, chapter 2.">
</p>

The look is shared with CAE Fundamentals (`fundamentals_ui/`): a dark slate screen with cyan as the accent and, in the plots, the hues of 3Blue1Brown's manim, each with one meaning in a chapter (blue the function or the main object, yellow what is being computed, teal the solution, red an error, slate a reference). The code is coloured as in VS Code's Dark+; each method is a short function without comments, readable by someone who knows a little Python.

## In a browser or on a phone

The course runs at **https://cassiomura.github.io/Numerical-Fundamentals/** with nothing to install, on a desktop or a phone. The application's own Python package runs in the page in [Pyodide](https://pyodide.org) (CPython compiled to WebAssembly), so every number and every picture comes from the cores and the laboratories themselves, and "View code" shows the functions that ran. The page is a static site with no server behind it; it sets no cookie and runs no analytics. The first visit downloads Python, NumPy and matplotlib (a few tens of megabytes, from jsDelivr); later visits start from the browser's cache.

Its cover appears at once, before Python has started, with the six chapters and the reader's visit: a chapter is marked once visited and "Continue" goes back to the last one, but nothing is ever locked. A chapter is a bench that fits one screen: a question the laboratory answers, the controls with the method's formula under them, the figure as large as the screen allows and a short strip of readings. "How it works" opens a short animated scene for each method (19 in all), which shows the idea behind it on a small example. On a phone held upright the same bench is one screen too, with two tabs, the figure and the experiment, and the controls at the thumb; what is dragged with the mouse is dragged with a finger. Its map and the contract between the Python side and the page are in [`web/README.md`](web/README.md).

<p align="center">
  <img src=".github/readme/phone.webp" width="300" alt="Chapter 4, Interpolation, on a phone held upright: the tabs Figure and The experiment, Runge's function and the global polynomial through five equally spaced nodes, the readings below, and the controls at the thumb: the number of nodes, the strategy, the distribution, arrow buttons and Fit to the curve.">
</p>

Up to version 2.0.0 the course was also a desktop application (PySide6); it was removed after that version, and the tag [`v2.0.0`](https://github.com/cassiomura/Numerical-Fundamentals/tree/v2.0.0) keeps it.

## Validation

The cores are checked against 29 worked examples of the book. Every example carries a note, and a test checks that the computation agrees with it. A number printed in the book is matched digit by digit: the result, rounded to the printed decimals, must be the printed number.

- **Verified** (21 examples): the answer key matches, the method stops normally and every error bound holds.
- **Expected failure** (3 examples): the method fails where the theory says it may: Newton's method from a bad starting point, Cholesky on a singular matrix (a zero pivot), and Euler's method on an undamped oscillation, which it amplifies at every step.
- **Known difference** (5 examples): the result differs from the book's, and the note says why. Three of the book's tables were computed with 3 or 8 significant digits; in Example 3.1 of the least squares chapter the book takes cos 4.5 as positive, so its fit is 0.9861 x + 1.64 cos x instead of 1.004 x + 1.013 cos x; and on the Hilbert matrix H₈ the error of order 10⁻⁷ is the condition number at work, shared by `numpy.linalg.solve`.

The examples live in [`benchmarks/humes/`](benchmarks/humes), one folder per case with a `case.toml` that holds the problem, the method, the answer key and the note. The code that reads, runs and checks them is [`numerical_fundamentals/validation/`](numerical_fundamentals/validation), which also solves each case again with NumPy or SciPy; the site does not show the cases and never loads that package.

## Getting started

The course needs nothing but a browser: [open it](https://cassiomura.github.io/Numerical-Fundamentals/). To work on it, or to use its methods from Python, it requires **Python 3.11 or newer**:

```bash
git clone https://github.com/cassiomura/Numerical-Fundamentals.git
cd Numerical-Fundamentals
python -m pip install -e ".[dev]"     # the package and its test tools (editable mode)
python web/build.py                   # writes the site to web/dist
python -m http.server 8775 --bind 127.0.0.1 --directory web/dist
```

and open http://127.0.0.1:8775/ (`python web/preview.py` does all of it, for the branch it asks for, and stops when the page is closed).

The methods themselves are plain functions:

```python
from numerical_fundamentals.roots import newton

newton(lambda x: x * x - 2, lambda x: 2 * x, 1.0, 1e-12)[-1]   # 1.414213562373095
```

The book's examples run from a script (from a clone: the cases are files of the repository, not of the installed package):

```python
from numerical_fundamentals.validation.analysis import run_case
from numerical_fundamentals.validation.cases import load_cases

case = next(c for c in load_cases(2) if c.name == "Newton_exp_minus_two")
result = run_case(case)
print(result.value, result.stop_reason.text)            # 0.6931471805599453 Stopped: the requested precision was reached.
print([column.key for column in result.table.columns])  # the table: n, x, fx, dfx, dx
```

Tests and lint: `python -m pytest` and `python -m ruff check .`. Continuous integration runs both on Windows at every push and every Monday, and publishes the site at every push to `main`.

## The code

| Where | What |
|---|---|
| `numerical_fundamentals/roots.py`, `linear_systems.py`, `least_squares.py`, `interpolation.py`, `integration.py`, `ode.py` | the readable cores: one plain function per method, the code "View code" shows; they depend on nothing but each other, `math` and NumPy as a container |
| `numerical_fundamentals/explorers/` | the laboratories, without Qt: what each one computes from the cores, draws on a matplotlib figure and measures |
| `numerical_fundamentals/gui/` | the chapters' data: each chapter's page, the code readings and their notes, the theme |
| `numerical_fundamentals/i18n/` | the texts, in English and Português (Brasil) |
| `numerical_fundamentals/validation/` | the book's examples read from `benchmarks/humes/`, run and checked against their answer keys, and solved again by NumPy and SciPy; used by the tests, never by the site |
| `fundamentals_ui/` | the look shared with CAE Fundamentals: the colours, the base style, the controls, the Python highlighter |
| `web/` | the site: `bridge.py` drives the laboratories for the page, `bench.py` frames each laboratory, `scenes/` holds the "How it works" scenes, `shell/` is the page, `build.py` writes the static site |
| `tests/` | the cores against the book, every laboratory in every state, the site's bridge, build and page, the translation, and the rules above (the site never loads the validation; no library routine replaces a method; the package never reaches the network) |
| [`numerical_fundamentals/ARCHITECTURE.md`](numerical_fundamentals/ARCHITECTURE.md) | the map of the application: its chapters, its modules and the pitfalls met while building it |
| `CLAUDE.md` | the rules of the project, written for Claude Code and useful as a map for a person |

The cores `linear_systems`, `roots` and `integration` are also the algorithms of CAE Fundamentals, a finite element laboratory that installs this repository at a tag: they change only on purpose, with a new version ([CHANGELOG](CHANGELOG.md)).

## Contributing

This is a one-author educational project. Corrections are welcome, above all of the mathematics, of a number that disagrees with the book and of the Portuguese: open an [issue](https://github.com/cassiomura/Numerical-Fundamentals/issues) saying what you saw and where.

## Reference

- Humes, A. F. P. C., Melo, I. S. H., Yoshida, L. K. & Martins, W. T. *Noções de Cálculo Numérico*. McGraw-Hill do Brasil, 1984.
- Next in the series: Quarteroni, A. *Numerical Models for Differential Problems*. Springer.

## License

All rights reserved: see [LICENSE](LICENSE). The course is free to use on its site; copying, modifying, publishing or selling it takes the author's written permission. The fonts keep their authors' own licences.
