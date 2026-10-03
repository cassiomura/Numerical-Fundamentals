<p align="center">
  <img src="numerical_fundamentals/gui/assets/app_icon.svg" width="88" alt="Numerical Fundamentals icon: a curve crossing the axis at its root">
</p>

<h1 align="center">Numerical Fundamentals</h1>

<p align="center">
  A review of undergraduate numerical methods: every method written by hand, step by step, run in IEEE double or in the book's t-digit arithmetic, and checked against the theory.
</p>

<p align="center">
  <a href="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml"><img src="https://github.com/cassiomura/Numerical-Fundamentals/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-3d4f72" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-3d4f72" alt="MIT license"></a>
</p>

<p align="center">
  <img src=".github/readme/window.webp" alt="The Numerical Fundamentals window: the steps Problem, Method and Results on the left with their numbered equations; in the centre the cobweb of a fixed-point iteration over the book-style table of iterates; on the right the theory of the iteration and the Python source that computes it.">
</p>

## Overview

Numerical Fundamentals revisits a first course in numerical methods for someone who has already taken it: the principles to remember, the choices between methods, and what each method does when the arithmetic has only a few digits. It follows Humes, Melo, Yoshida & Martins, *Noções de Cálculo Numérico* (1984), and prepares the way to Quarteroni's *Numerical Models for Differential Problems*.

Each chapter shows:

- **Core**: the few principles that govern the chapter, as formulas, each linked to the cases that show it, and where the same idea returns in Quarteroni.
- **Cases**: fixed problems, most of them the book's worked examples. A case runs in IEEE double, in the book's decimal arithmetic with t significant digits, rounded after every operation, as the book computes its tables by hand, or with exact fractions.
- **Step by step**: a stepper moves the plot (intervals, cobweb, tangents, secants, errors) and the highlighted row of the method's table, laid out as in the book.
- **Theory and practice**: the hypotheses of each theorem are checked on the problem (a contraction constant, the sign conditions of Newton's method...), and the error bounds are compared with the actual error.
- **Compare**: the chapter's methods on the same problems, on four axes: convergence, cost, robustness and rounding.

Every "?" beside an equation opens its theory: the derivation in a few steps and the function of this code that computes it, read live from the source. No library replaces a method the book teaches; NumPy and SciPy appear only in the tests, as independent checks.

## Chapters

| Chapter | Methods | Status |
|---|---|---|
| 1. Floating point | normalized numbers, representation in base B, operations step by step, the system F(B, t, m, M) | available |
| 2. Roots of equations | isolation by a sign table, bisection, fixed-point iteration, prescribed precision, Newton's method, secant method, Newton's method for systems | available |
| 3. Linear systems | Gaussian elimination with and without partial pivoting, PA = LU, iterative refinement, the inverse, Gauss-Seidel with Sassenfeld's and the row criteria, operation counts | available |
| 5. Polynomial interpolation | Lagrange, Newton's divided differences, Hermite | stage 3 |
| 6. Numerical integration | trapezoidal and Simpson rules, Romberg, Gauss-Legendre | stage 4 |
| 4. Least squares | normal equations, the projection view | stage 5 |
| 7. Ordinary differential equations | Euler, Taylor, Runge-Kutta, systems | stage 6 |

## Validation

Every case carries a note, shown in the window, and a test checks that the computation agrees with it:

- **Verified** (45 cases): the answer key matches, the method stops normally and every error bound holds. In t-digit arithmetic the answer key is the book's table, digit by digit (Table 5.1 of the refinement, for example, all seven rows), even when the book's point is a bad result, like 3-digit elimination without pivoting.
- **Expected failure** (8 cases): the method fails where the theory says it may, for example the 2-digit bisection that stops shrinking its interval, a fixed-point iteration whose contraction constant exceeds 1, or Gauss-Seidel on the equations of a convergent system written in the other order.
- **Known difference** (2 cases): the result differs from the book's, and the note explains why. In Example 4.1 of chapter 2 the book rounds an iterate up "for safety" before a test; this app tests the rounded value as it is and gets 1.188 instead of 1.189. In Table 8.1 of chapter 3 the book prints Var⁽³⁾ = 0.464, while the iterates it prints give 0.0464.

The cases live in [`cases/`](cases), one folder per case with a `case.toml` that holds the problem, the method, the arithmetic, the answer key and the note.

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

case = next(c for c in load_cases(2) if c.name == "Bisection_sqrt5")
result = run_case(case)                     # in the case's own arithmetic (here IEEE double)
print(float(result.value), result.stop_reason.text)   # 2.2421875 Stopped: the requested precision was reached.
print([column.key for column in result.table.columns])  # the book's table: i, a, b, x, eps, sign
```

Tests and lint: `python -m pytest` (add `-m "not gui"` to skip the window tests) and `python -m ruff check .`.

## Reference

- Humes, A. F. P. C., Melo, I. S. H., Yoshida, L. K. & Martins, W. T. *Noções de Cálculo Numérico*. McGraw-Hill do Brasil, 1984.
- Next in the series: Quarteroni, A. *Numerical Models for Differential Problems*. Springer.

## License

MIT: see [LICENSE](LICENSE).
