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
  <img src=".github/readme/window.webp" alt="The Numerical Fundamentals window: the steps Problem, Method and Results on the left with their numbered equations, the result with its agreeing digits and the comparison with SciPy; in the centre the tangents of Newton's method on ruled paper over the table of iterates; on the right the theory of the method and the Python source that computes it.">
</p>

## Overview

Numerical Fundamentals revisits a first course in numerical methods for someone who has already taken it: the principles to remember, the choices between methods, and what each method does when the arithmetic has only a few digits. It follows Humes, Melo, Yoshida & Martins, *Noções de Cálculo Numérico* (1984), and prepares the way to Quarteroni's *Numerical Models for Differential Problems* and to the finite element solver of [CAE Fundamentals](https://github.com/cassiomura/CAE-Fundamentals).

Less is more: each chapter keeps at most five cases, chosen because the idea they show is at work inside a finite element solver (rounding in the assembly, Newton-Raphson, the LU of the stiffness matrix, shape functions as interpolation).

Each chapter shows:

- **Core**: the few principles that govern the chapter, as formulas, each linked to the cases that show it; where the chapter is at work inside a finite element solver; and where the same idea returns in Quarteroni.
- **Cases**: at most five fixed problems per chapter, book examples and a few beyond the book. A case runs in IEEE double, in the book's decimal arithmetic with t significant digits, rounded after every operation, as the book computes its tables by hand, or with exact fractions.
- **Step by step**: a stepper moves the plot (intervals, cobweb, tangents, secants, errors) and the highlighted row of the method's table, laid out as in the book.
- **Theory and practice**: the hypotheses of each theorem are checked on the problem (a contraction constant, the sign conditions of Newton's method...), and the error bounds are compared with the actual error.
- **Compare**: the chapter's methods on the same problems: convergence, cost, robustness, rounding or conditioning, as each chapter needs.
- **Library check**: each case solved again by the NumPy or SciPy routine that does the same job, with the difference shown beside the result; the digits of the result that agree with the exact value are set apart from the ones that do not.

Every "?" beside an equation opens its theory: the derivation in a few steps and the function of this code that computes it, read live from the source. No library replaces a method the book teaches; NumPy and SciPy appear only in the tests, as independent checks.

## Chapters

| Chapter | Methods | Status |
|---|---|---|
| 1. Floating point | normalized numbers, representation in base B, operations step by step, the system F(B, t, m, M) | available |
| 2. Roots of equations | bisection, fixed-point iteration, Newton's method, Newton's method for systems | available |
| 3. Linear systems | Gaussian elimination with and without partial pivoting, PA = LU, the condition number, Gauss-Seidel on a positive definite matrix | available |
| 5. Polynomial interpolation | the Vandermonde system (with slopes: Hermite), Lagrange's form, the error bound, piecewise interpolation against Runge | available |
| 6. Numerical integration | repeated trapezoidal and Simpson rules with their error bounds; Gauss-Legendre with its points and weights computed for any n | available |
| 4. Least squares | the normal system for any basis, discrete or continuous inner product, orthogonal (Legendre) bases | available |
| 7. Ordinary differential equations | Euler, Heun (Runge-Kutta 2) and Runge-Kutta 4, for one equation or a system, with their absolute stability | available |

## Validation

Every case carries a note, shown in the window, and a test checks that the computation agrees with it:

- **Verified** (31 cases): the answer key matches, the method stops normally and every error bound holds. In t-digit arithmetic the answer key is the book's result, digit by digit, even when the book's point is a bad result, like 3-digit elimination without pivoting.
- **Expected failure** (2 cases): the method fails where the theory says it may: Newton's method from a bad starting point, and Euler's method on an undamped oscillation, which it amplifies at every step.
- **Known difference** (1 case): the result differs from the book's, and the note explains why. In Example 3.1 of chapter 4 the book takes cos 4.5 as positive; with the right sign the fit is 1.004 x + 1.013 cos x, not 0.9861 x + 1.64 cos x.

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
