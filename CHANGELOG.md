# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Project skeleton: package, tests, lint and CI.
- Arithmetic: IEEE double, exact rational, and the book's floating-point system F(B, t, m, M) on exact fractions, with
  rounding (ties away from zero), chopping or ties to even after every operation, operation counts and a trace.
- Expressions: safe parsing of formulas (no `eval`), evaluation in any arithmetic, LaTeX for the window.
- Chapter 1, floating point: operations step by step with their rounding errors, representation in base B, the system
  F(B, t, m, M) enumerated.
- Chapter 2, roots of equations: isolation by a sign table, bisection, fixed-point iteration (Theorem 3.1 and
  Corollary 3.1 checked on the problem), prescribed precision, Newton's method (convexity conditions and a sign-change
  certificate), secant method.
- Case notes of three kinds: verified, known difference, expected failure; a test checks every case against its note.
- Compare view: the chapter's methods on convergence, cost, robustness and rounding.
- Window: Core card per chapter, step blocks with numbered equations and their theory, a stepper over the plot and the
  book-style table, light and dark themes.
- Chapter 3, linear systems: Gaussian elimination with the multipliers kept below the staircase, with or without
  partial pivoting; PA = LU; iterative refinement with the residual in 2t digits; the inverse; Gauss-Seidel with
  Sassenfeld's criterion, the row criterion and Prop. 8.1; operation counts equal to the book's Table 3.1, and a
  Compare view (convergence, cost against Cramer, robustness, rounding).
- Newton's method for systems (chapter 2, section 5), each step solved by Gaussian elimination.
- Exact arithmetic (fractions) for the book's examples worked by hand, in cases and in the window.
- Chapter 5, polynomial interpolation: the Vandermonde system (with slope rows, Hermite, as the beam element builds
  its shape functions), Lagrange's form with the basis view (the shape functions of the 3-node bar), the truncation
  error bound (4.2) against the truncation error and the total error, and a Compare view: one polynomial against the
  piecewise linear and quadratic interpolants of finite elements on Runge's function.
- Beyond the book in chapter 3: the condition number κ∞(A) in the results, Jacobi's iteration, and symmetric positive
  definiteness as a convergence hypothesis of Gauss-Seidel.
- Core cards: "In CAE Fundamentals", where each chapter is at work in the finite element solver.
- Chapter 6, numerical integration: the repeated trapezoidal and Simpson rules with the error bounds (1.12) and
  (1.21), digit by digit with the book's 8 digits; Gauss-Legendre with `legendre_rule(n)`, the points and weights for
  any n computed as the roots of the Legendre polynomial by Newton's method (the book's Table 2.1 to 8 decimals); a
  Compare view of the error against the evaluations of f.
- Chapter 4, least squares: the normal system for any basis, with a discrete (table) or continuous (Gauss-Legendre)
  inner product, the orthogonality of the residual, and a Compare view of the conditioning of monomials against
  Legendre polynomials. Example 3.1 is a known difference: the book takes cos 4.5 as positive.
- Chapter 7, ordinary differential equations: Euler, Heun and the classical Runge-Kutta method for one equation or a
  system, the book's Examples 2.1, 3.1 and 3.2, the absolute stability |R(h lambda)| <= 1 as a hypothesis, the phase
  plane, and a Compare view of the observed orders 1, 2 and 4.
- Library comparison (`library.py`): every case solved again by the NumPy/SciPy routine doing the same job, shown in
  Results; "same" checks must agree to rounding, "reference" checks reproduce our method's own error; a test runs it
  for every case. SciPy is optional at run time (extra `library`).
- The result digit by digit: the significant digits that agree with the exact value (or the library) in ink, the
  others in red pencil, with the count.

### Changed
- A look of its own: the light theme is an engineering computation pad (pale green ruled paper, graphite, fountain-pen
  blue, a red pencil), the dark theme unchanged; headings in Bahnschrift (DIN 1451 lettering); steps marked by a
  rule instead of filled bars; figures on ruled paper with series colours checked for colour-vision deficiency.
- Chapter 5: the two cases built on finite element examples became general ones (Lagrange's form of Example 2.1 and
  a two-point Hermite cubic).
- Core cards say where each chapter is at work inside a finite element solver in general terms, without naming the
  code of a particular solver.
- At most five cases per chapter, chosen for what they show about a finite element solver.

### Fixed
- The hypothesis "phi' keeps its sign on I" lost the backslash of \varphi and could not be typeset.
