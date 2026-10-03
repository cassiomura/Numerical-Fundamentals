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
  F(B, t, m, M) enumerated; 15 cases.
- Chapter 2, roots of equations: isolation by a sign table, bisection, fixed-point iteration (Theorem 3.1 and
  Corollary 3.1 checked on the problem), prescribed precision, Newton's method (convexity conditions and a sign-change
  certificate), secant method; 17 cases, among them the book's Tables 3.1 to 3.4.
- Case notes of three kinds: verified, known difference (Example 4.1: the book rounds an iterate up "for safety"),
  expected failure; a test checks every case against its note.
- Compare view: the chapter's methods on convergence, cost, robustness and rounding.
- Window: Core card per chapter, step blocks with numbered equations and their theory, a stepper over the plot and the
  book-style table, light and dark themes.
- Chapter 3, linear systems: Gaussian elimination with the multipliers kept below the staircase, with or without
  partial pivoting; PA = LU; iterative refinement with the residual in 2t digits; the inverse; Gauss-Seidel with
  Sassenfeld's criterion, the row criterion and Prop. 8.1; operation counts equal to the book's Table 3.1; 22 cases,
  among them Tables 5.1, 8.1 and 8.2 digit by digit, and a Compare view (convergence, cost against Cramer,
  robustness, rounding).
- Newton's method for systems (chapter 2, section 5), each step solved by Gaussian elimination.
- Exact arithmetic (fractions) for the book's examples worked by hand, in cases and in the window.
