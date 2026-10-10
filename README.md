<p align="center">
  <img src="numerical_fundamentals/gui/assets/app_icon.svg" width="88" alt="Numerical Fundamentals icon: a curve crossing the axis at its root">
</p>

<h1 align="center">Numerical Fundamentals</h1>

<p align="center">
  A review of undergraduate numerical methods, topic by topic: every method written by hand in readable Python, run step by step and checked against the theory.
</p>

<p align="center">
  <a href="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml"><img src="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3d4f72" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3d4f72" alt="MIT license"></a>
</p>

<p align="center">
  <img src=".github/readme/window.webp" alt="The Numerical Fundamentals window: on the left the topics of the chapter; in the centre the principle of Newton's method, its numbered equations and the example, its picture, then the tangents over the table of iterates, beside the result with its agreeing digits and the comparison with SciPy; on the right the Python code of the method with its parts.">
</p>

## Overview

Numerical Fundamentals revisits a first course in numerical methods for someone who has already taken it: the principles to remember, the methods, and the choices between them. It follows Humes, Melo, Yoshida & Martins, *Noções de Cálculo Numérico* (1984), and the MAP3121 syllabus, and prepares the way to Quarteroni's *Numerical Models for Differential Problems* and to the finite element solver of [CAE Fundamentals](https://github.com/cassiomura/CAE-Fundamentals).

Less is more: each topic is kept because the idea it shows is at work inside a finite element solver (Newton-Raphson, the LU of the stiffness matrix, its condition number, shape functions as interpolation, Gauss points, time stepping). Everything runs in IEEE double, as Quarteroni and a solver do.

The window follows the chapters; in each one the left column offers:

- **Overview**: a picture of each topic's idea, side by side for a quick recall; the few principles that govern the chapter, as formulas, each linked to its topics; where the chapter is at work inside a finite element solver; and where the same idea returns in Quarteroni.
- **Topics**: the principle of a method in a few sentences beside a picture of its idea, its numbered equations (each "?" opens the derivation), its **Python code** and one example, with a variant or two where they show something new. Each topic ends with a "Next" line saying what it leads to. The example opens as an interactive view: a slider or buttons with the book's choice (and a reset to the book's example), the mouse reading the piece of the picture under it, and readouts with the exact value, the method's value, its error and the law of the method measured live (h², h⁴, correct digits doubling, κ times the data). Where it teaches, the data can be dragged.
- **Compare**: the chapter's methods on the same problems: convergence, cost, robustness or conditioning, as each chapter needs.

The window speaks **English** and **Português (Brasil)**, changed at any time with the box at the right end of the chapter bar (English is the default, and the choice is remembered). All the chapters are translated, with the vocabulary of Humes.

The look follows 3Blue1Brown's videos: a dark screen and the colours of manim, each with one meaning (blue the function, yellow what is being computed, teal the solution, red an error). The code a topic shows is the code that runs, coloured as in VS Code: each method is a short function written as the book states it, without comments, readable by someone who knows a little Python. The bookkeeping around it (the book's table, the figure's steps, the checks) lives elsewhere. Hovering one of its described parts marks its lines. No library replaces a method the book teaches; NumPy is only the container of vectors and matrices, and NumPy or SciPy solve each case again as an independent check, with the difference shown beside the result.

## Chapters

The chapters tell the mathematical journey to a finite element solver: linear systems first, Newton's method early because the Gauss points need it, and numerical integration as the destination.

| Chapter | Topics |
|---|---|
| 1. Linear systems | a 2 × 2 system as two lines: elimination, PA = LU and Cholesky with the factors reused, the sensitivity of the solution; LU with pivoting; Cholesky; conditioning (κ₂, residual and error, the Hilbert matrices); K u = F of a bar with its supports and load cases |
| 2. Roots of equations | fixed-point iteration (four rewritings of one equation, the guarantee on an interval); Newton's method as a fixed-point iteration, its failures, and Newton for systems; a nonlinear truss solved with an updated or a frozen tangent |
| 3. Least squares | fitting points (residuals, the normal system); approximating functions (inner product, projection); orthogonal bases (the Gram matrix, each coefficient on its own); a stress field fitted to sampled values |
| 4. Interpolation | polynomial interpolation (Lagrange, Vandermonde); the interpolation error and Runge; Hermite |
| 5. Numerical integration | trapezoids and Simpson (integrate the interpolant); Legendre polynomials and their roots by Newton's method; Gauss-Legendre for any n |
| 6. Ordinary differential equations | Euler's method; Runge-Kutta methods (Heun and the classical order 4), for one equation or a system; accuracy and stability of the time step |

## Validation

Every example carries a note, shown in the window, and a test checks that the computation agrees with it. A number printed in the book is matched digit by digit: the result, rounded to the printed decimals, must be the printed number.

- **Verified** (21 examples): the answer key matches, the method stops normally and every error bound holds.
- **Expected failure** (3 examples): the method fails where the theory says it may: Newton's method from a bad starting point, Cholesky on a singular matrix (a zero pivot), and Euler's method on an undamped oscillation, which it amplifies at every step.
- **Known difference** (5 examples): the result differs from the book's, and the note says why. Three of the book's tables were computed with 3 or 8 significant digits; in Example 3.1 of the least squares chapter the book takes cos 4.5 as positive, so its fit is 0.9861 x + 1.64 cos x instead of 1.004 x + 1.013 cos x; and on the Hilbert matrix H₈ the error of order 10⁻⁷ is the condition number at work, shared by numpy.linalg.solve.

The examples live in [`cases/`](cases), one folder per case with a `case.toml` that holds the problem, the method, the answer key and the note; each chapter's `chapter.toml` lists its topics and their Compare views.

## Getting started

Requires **Python 3.11 or newer**.

```bash
git clone https://github.com/cassiomura/Numerical-Fundamentals.git
cd Numerical-Fundamentals
python -m pip install -e ".[dev]"     # the package and its test tools (editable mode)
python -m numerical_fundamentals      # opens the window
```

The same cases run from a script, without the window:

```python
from numerical_fundamentals.analysis import run_case
from numerical_fundamentals.cases import load_cases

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

## Reference

- Humes, A. F. P. C., Melo, I. S. H., Yoshida, L. K. & Martins, W. T. *Noções de Cálculo Numérico*. McGraw-Hill do Brasil, 1984.
- Next in the series: Quarteroni, A. *Numerical Models for Differential Problems*. Springer.

## License

MIT: see [LICENSE](LICENSE).
