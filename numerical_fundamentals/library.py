# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: library.py
# ==============================================================================
"""
The industrial comparison: each case solved again by the routine of NumPy or SciPy that does the same job, as an
independent validation of the methods written here. Both sides compute in IEEE double.

Two kinds of check:
- SAME: the library does the same mathematics (an LU, the same polynomial, the same quadrature rule): the difference
  must be at the level of rounding.
- REFERENCE: the library gives an accurate reference (an adaptive integrator, a bracketing root finder): the
  difference is our method's own error, which the case's exact solution also measures.

This is the only module of the application that uses SciPy (optional: without it the window says so).
"""
import warnings
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import linear_systems
from numerical_fundamentals.cases import Case
from numerical_fundamentals.problems import (IntegrationProblem, InterpolationProblem, LeastSquaresProblem, LegendreProblem,
                                             LinearSystemProblem, NonlinearSystemProblem, ODEProblem, RootProblem)

SAME, REFERENCE = "same", "reference"

@dataclass(frozen=True)
class LibraryCheck:
    function: str                   # the library call, e.g. "numpy.linalg.solve"
    explanation: str                # what it does in the book's terms, and what it adds
    kind: str                       # SAME or REFERENCE
    library_value: object           # a number or a tuple
    our_value: object               # our method in IEEE double
    exact_value: object = None      # the case's exact solution, when it has one
    allowance: float = 0.0          # an agreement wider than rounding, stated: n kappa u |x| for an ill-conditioned linear system

    @property
    def difference(self) -> float:
        return _distance(self.library_value, self.our_value)

    @property
    def scale(self) -> float:
        return max(abs(v) for v in _flat(self.library_value))

    @property
    def expected_difference(self) -> float | None:
        """For a reference check: our error against the exact solution, which the difference should reproduce."""
        return None if self.exact_value is None else _distance(self.our_value, self.exact_value)

    @property
    def library_error(self) -> float | None:
        return None if self.exact_value is None else _distance(self.library_value, self.exact_value)

def _flat(value) -> list[float]:
    if isinstance(value, (tuple, list, np.ndarray)):
        return [x for v in value for x in _flat(v)]
    return [float(value)]

def _distance(a, b) -> float:
    return max(abs(x - y) for x, y in zip(_flat(a), _flat(b), strict=True))

def scipy_available() -> bool:
    try:
        import scipy  # noqa: F401
    except ImportError:
        return False
    return True

def library_check(case: Case) -> LibraryCheck | None:
    """The library counterpart of a case, or None when there is none (a method without a library counterpart) or SciPy is
    missing."""
    builder = CHECKS.get(case.method)
    if builder is None or not scipy_available():
        return None
    from numerical_fundamentals.analysis import final_value, run_case
    ours = final_value(run_case(case))
    if ours is None:
        return None
    return builder(case, case.problem, _plain(ours))

def _plain(value):
    if isinstance(value, (tuple, list)):
        return tuple(_plain(v) for v in value)
    return float(value)

# ------------------------------------------------------------------------------
# Chapter 2
# ------------------------------------------------------------------------------
def _root(case, problem: RootProblem, ours):
    from scipy import optimize
    f = problem.f.value_at
    if case.method == "newton":
        value = optimize.newton(f, problem.x0, fprime=problem.df.value_at, tol=1e-15, maxiter=100)
        return LibraryCheck("scipy.optimize.newton(f, x0, fprime)", "Newton's method from the same x0: the same iterates, "
                            "stopped by the library's own tolerance.", SAME, float(value), ours, problem.exact)
    if case.method == "secant":
        value = optimize.newton(f, problem.x0, x1=problem.x1, tol=1e-15, maxiter=100)
        return LibraryCheck("scipy.optimize.newton(f, x0, x1=x1)", "Without fprime the library's newton is the secant method "
                            "from the same two starting points.", SAME, float(value), ours, problem.exact)
    a, b = problem.interval
    value = optimize.brentq(f, a, b, xtol=1e-15)
    return LibraryCheck("scipy.optimize.brentq(f, a, b)", "Brent's method: bisection made safe and fast by secant steps and "
                        "inverse quadratic interpolation; it brackets the root the iteration converges to.", REFERENCE, float(value),
                        ours, problem.exact)

def _newton_system(case, problem: NonlinearSystemProblem, ours):
    from scipy import optimize
    names = problem.variables

    def F(x):
        return [f.value(**dict(zip(names, map(float, x), strict=True))) for f in problem.F]

    def J(x):
        return [[d.value(**dict(zip(names, map(float, x), strict=True))) for d in row] for row in problem.J]
    value = optimize.fsolve(F, problem.x0, fprime=J, xtol=1e-12)
    return LibraryCheck("scipy.optimize.fsolve(F, x0, fprime=J)", "MINPACK's hybrid Powell method: Newton steps with the "
                        "Jacobian, safeguarded by a trust region so that it also converges from farther away.", REFERENCE,
                        tuple(float(v) for v in value), ours, problem.exact)

# ------------------------------------------------------------------------------
# Chapter 3
# ------------------------------------------------------------------------------
def _matrix(problem: LinearSystemProblem):
    return np.array([[float(v) for v in row] for row in problem.A])

def linear_solve(A, b) -> np.ndarray:
    """numpy.linalg.solve: LAPACK's getrf + getrs (PA = LU with partial pivoting, then the two triangular systems). The
    interactive views of chapter 3 show it beside our direct solvers."""
    return np.linalg.solve(np.asarray(A, dtype=float), np.asarray(b, dtype=float))

def _linear(case, problem: LinearSystemProblem, ours):
    A = _matrix(problem)
    value = tuple(float(v) for v in linear_solve(A, [float(v) for v in problem.b]))
    allowance = len(A) * linear_systems.condition_number(A) * 2.0 ** -53 * max(abs(v) for v in value)
    if case.method == "cholesky":
        return LibraryCheck("numpy.linalg.solve(A, b)", "LAPACK's LU with partial pivoting on the same symmetric positive "
                            "definite matrix (numpy.linalg.cholesky would give the same L): two backward-stable direct "
                            "solvers.", SAME, value, ours, allowance=allowance)
    return LibraryCheck("numpy.linalg.solve(A, b)", "LAPACK's getrf + getrs: PA = LU with partial pivoting, then the two "
                        "triangular systems, in blocks tuned to the processor's cache.", SAME, value, ours,
                        allowance=allowance)

# ------------------------------------------------------------------------------
# Chapter 4
# ------------------------------------------------------------------------------
def _least_squares(case, problem: LeastSquaresProblem, ours):
    if problem.discrete:
        design = np.array([[g.value_at(float(x)) for g in problem.basis] for x in problem.x])
        value = np.linalg.lstsq(design, np.array([float(y) for y in problem.y]), rcond=None)[0]
        return LibraryCheck("numpy.linalg.lstsq(A, y)", "The same minimum of ||A a − y||, found from the singular value "
                            "decomposition of A instead of the normal system: no squaring of the condition number.", SAME,
                            tuple(float(v) for v in value), ours)
    from scipy import integrate
    a, b = (float(v) for v in problem.interval)

    def dot(u, v):
        with warnings.catch_warnings():                 # quad warns when it cannot prove 1e-13; the value is still exact
            warnings.simplefilter("ignore", integrate.IntegrationWarning)
            return integrate.quad(lambda x: u(x) * v(x), a, b, epsabs=1e-13, epsrel=1e-13, limit=200)[0]
    G = np.array([[dot(gi.value_at, gj.value_at) for gj in problem.basis] for gi in problem.basis])
    c = np.array([dot(g.value_at, problem.f.value_at) for g in problem.basis])
    return LibraryCheck("scipy.integrate.quad + numpy.linalg.solve", "The same normal system with the inner products "
                        "integrated by adaptive Gauss-Kronrod quadrature.", SAME, tuple(float(v) for v in np.linalg.solve(G, c)),
                        ours)

# ------------------------------------------------------------------------------
# Chapter 5
# ------------------------------------------------------------------------------
def _interpolation(case, problem: InterpolationProblem, ours):
    from scipy import interpolate
    x = float(problem.point)
    nodes = [float(v) for v in problem.nodes]
    values = [float(v) for v in problem.values]
    if problem.slopes is not None:
        xi, yi = [], []
        for node, value, slope in zip(nodes, values, problem.slopes, strict=True):
            xi.append(node)
            yi.append(value)
            if slope is not None:
                xi.append(node)                      # a repeated node carries the derivative (Krogh)
                yi.append(float(slope))
        return LibraryCheck("scipy.interpolate.KroghInterpolator", "Hermite interpolation by divided differences with "
                            "repeated nodes: the same polynomial as the Vandermonde system with slope rows.", SAME,
                            float(interpolate.KroghInterpolator(xi, yi)(x)), ours)
    return LibraryCheck("scipy.interpolate.BarycentricInterpolator", "Lagrange's form rewritten in barycentric form: the same "
                        "polynomial, O(n) per point and numerically stable.", SAME,
                        float(interpolate.BarycentricInterpolator(nodes, values)(x)), ours)

# ------------------------------------------------------------------------------
# Chapter 6
# ------------------------------------------------------------------------------
def _integration(case, problem: IntegrationProblem, ours):
    from scipy import integrate
    a, b = (float(v) for v in problem.interval)
    f = problem.f.value_at
    if case.method == "gauss_legendre":
        from numerical_fundamentals.integration import legendre_rule
        n = case.parameters["points"]
        z, w = np.polynomial.legendre.leggauss(n)
        value = (b - a) / 2 * sum(wi * f(((b - a) * zi + a + b) / 2) for zi, wi in zip(z, w, strict=True))
        nodes, weights = legendre_rule(n)
        # the points and weights themselves are compared too: our value carries them along
        ours_with_rule = (ours,) + tuple(nodes) + tuple(weights)
        library = (float(value),) + tuple(map(float, z)) + tuple(map(float, w))
        return LibraryCheck("numpy.polynomial.legendre.leggauss(n)", "The Golub-Welsch algorithm: the points as the "
                            "eigenvalues of the Jacobi matrix of the Legendre recurrence (here: Newton on P_n). Points, "
                            "weights and the integral are compared.", SAME, library, ours_with_rule)
    n = case.parameters["subintervals"]
    xs = np.linspace(a, b, n + 1)
    ys = np.array([f(x) for x in xs])
    if case.method == "trapezoidal":
        return LibraryCheck("numpy.trapz(y, x)", "The repeated trapezoidal rule on the same points.", SAME,
                            float(np.trapz(ys, xs)), ours)
    return LibraryCheck("scipy.integrate.simpson(y, x=x)", "The repeated Simpson rule on the same points (an even number of "
                        "subintervals).", SAME, float(integrate.simpson(ys, x=xs)), ours)

def _legendre(case, problem: LegendreProblem, ours):
    from numerical_fundamentals.integration import legendre_rule
    z, w = np.polynomial.legendre.leggauss(problem.degree)
    _, weights = legendre_rule(problem.degree)
    return LibraryCheck("numpy.polynomial.legendre.leggauss(n)", "The Golub-Welsch algorithm: the roots of P_n as the "
                        "eigenvalues of the Jacobi matrix of the Legendre recurrence (here: Newton on P_n). Points and "
                        "weights are compared.", SAME, tuple(map(float, z)) + tuple(map(float, w)),
                        tuple(ours) + tuple(weights))

# ------------------------------------------------------------------------------
# Chapter 7
# ------------------------------------------------------------------------------
def _ode(case, problem: ODEProblem, ours):
    from scipy import integrate
    names = problem.names
    t0, tf = (float(v) for v in problem.interval)

    def F(t, y):
        return [f.value(t=t, **dict(zip(names, y, strict=True))) for f in problem.F]
    solution = integrate.solve_ivp(F, (t0, tf), [float(v) for v in problem.y0], method="DOP853", rtol=1e-12, atol=1e-14)
    end = tuple(float(v) for v in solution.y[:, -1])
    exact = tuple(e.value_at(tf) for e in problem.exact) if problem.exact is not None else None
    if len(end) == 1:
        end, exact = end[0], (exact[0] if exact else None)
    return LibraryCheck("scipy.integrate.solve_ivp(method='DOP853')", "An adaptive Runge-Kutta method of order 8 (Dormand-"
                        "Prince) that chooses its own step to meet a tolerance: the reference; the difference is our "
                        "method's error at t_F.", REFERENCE, end, ours, exact)

CHECKS = {"fixed_point": _root, "newton": _root, "secant": _root, "newton_system": _newton_system,
          "gaussian_elimination": _linear, "lu_decomposition": _linear, "cholesky": _linear,
          "normal_equations": _least_squares, "vandermonde": _interpolation, "lagrange": _interpolation,
          "trapezoidal": _integration, "simpson": _integration, "gauss_legendre": _integration,
          "legendre_roots": _legendre,
          "euler": _ode, "heun": _ode, "runge_kutta4": _ode}

def describe(check: LibraryCheck) -> list[tuple[str, str]]:
    """The lines that show the comparison under a result."""
    if check.kind == SAME and check.allowance > 1e-9 * max(1.0, check.scale):
        verdict = (f"{check.difference:.2g} (same mathematics on an ill-conditioned matrix: both lose about log10 κ digits; "
                   f"agreement to n κ u = {check.allowance:.1g} is expected)")
    elif check.kind == SAME:
        verdict = f"{check.difference:.2g} (same mathematics: expected at the level of rounding)"
    else:
        verdict = f"{check.difference:.2g} (the library is a reference: this is our method's own error)"
    return [("Library", check.function), ("Ours − library", verdict)]
