# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: linear_systems.py
# ==============================================================================
"""
Chapter 3, linear systems Ax = b (Humes et al. 1984, chapter 3): Gaussian elimination with the multipliers kept
below the "staircase" (2b), with or without partial pivoting (condensação pivotal, 4), PA = LU, iterative
refinement (5), the inverse (7), the Gauss-Seidel iteration (8) and Sassenfeld's criterion (8b). Beyond the book,
as bridges to Quarteroni and to the finite element solver: Jacobi's iteration, the condition number and the test
for a symmetric positive definite matrix (a stiffness matrix).

Every operation goes through the given arithmetic, so the book's three-digit tables come out digit by digit and
the operation counts are the book's A_n, M_n, D_n of section 3. Elimination is written once (triangularize) and
reused by every method that needs it.
"""
from dataclasses import dataclass
from fractions import Fraction

from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic, ExactArithmetic, FloatingPointSystem, Real
from numerical_fundamentals.problems import LinearSystemProblem
from numerical_fundamentals.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

# ------------------------------------------------------------------------------
# Elimination, written once
# ------------------------------------------------------------------------------
@dataclass
class Triangularization:
    """The augmented matrix after elimination: U on and above the diagonal, the multipliers m_ik below it (book
    2.11), the right-hand sides transformed, and the swaps p_k (row k exchanged with row p_k at stage k, 1-based)."""
    rows: list[list[Real]]                  # n rows: n entries of A, then the right-hand sides
    swaps: list[int]
    snapshots: list[dict]                   # the augmented matrix after each stage, for the window
    singular_at: int | None = None          # the stage with a zero pivot and zeros below it

    @property
    def n(self) -> int:
        return len(self.rows)

def _copy(rows: list[list[Real]]) -> tuple[tuple[Real, ...], ...]:
    return tuple(tuple(row) for row in rows)

def triangularize(A, rhs: list[list], arithmetic: Arithmetic, pivoting: str = "none") -> Triangularization:
    """
    Gaussian elimination (Humes et al. 1984, 2b and 4). Stage k: choose the pivot (pivoting "none": a_kk, or the first
    non-zero entry below it when a_kk = 0; "partial": the largest |a_ik|, i >= k, the upper one on ties), swap rows,
    then for each row i below: m_ik = a_ik / a_kk, a_ij = a_ij - m_ik a_kj, b_i = b_i - m_ik b_k, keeping m_ik where
    a_ik became zero. rhs: one list per row with that row's right-hand sides (one for Ax = b, n for the inverse).
    """
    n = len(A)
    rows = [[arithmetic.number(v) for v in A[i]] + [arithmetic.number(v) for v in rhs[i]] for i in range(n)]
    snapshots = [{"stage": 0, "matrix": _copy(rows), "pivot": None, "swap": None, "zeroed": 0}]
    swaps: list[int] = []
    for k in range(n - 1):
        column = [abs(rows[i][k]) for i in range(k, n)]
        if pivoting == "partial":
            best = max(range(len(column)), key=lambda i: (column[i], -i))
            p = k + best if column[best] != 0 else None
        else:
            p = next((k + i for i, value in enumerate(column) if value != 0), None)
        if p is None:                              # only zeros on and below the diagonal: det(A) = 0
            return Triangularization(rows, swaps, snapshots, singular_at=k + 1)
        rows[k], rows[p] = rows[p], rows[k]
        swaps.append(p + 1)
        pivot = rows[k][k]
        for i in range(k + 1, n):
            m = rows[i][k] / pivot
            for j in range(k + 1, len(rows[i])):
                rows[i][j] = rows[i][j] - m * rows[k][j]
            rows[i][k] = m                         # kept where the zero would be: reused by refinement and LU
        snapshots.append({"stage": k + 1, "matrix": _copy(rows), "pivot": (k, k), "swap": (k, p) if p != k else None,
                          "zeroed": k + 1})
    if rows[n - 1][n - 1] == 0:
        return Triangularization(rows, swaps, snapshots, singular_at=n)
    return Triangularization(rows, swaps, snapshots)

def back_substitution(U, c: list[Real], arithmetic: Arithmetic) -> list[Real]:
    """x_n = c_n / u_nn, x_i = (c_i - sum_{j>i} u_ij x_j) / u_ii (Humes et al. 1984, 2a, (2.2))."""
    n = len(c)
    x: list[Real | None] = [None] * n
    for i in range(n - 1, -1, -1):
        s = c[i]
        for j in range(i + 1, n):
            s = s - U[i][j] * x[j]
        x[i] = s / U[i][i]
    return x

def forward_with_multipliers(T: Triangularization, r: list, arithmetic: Arithmetic) -> list[Real]:
    """A new right-hand side through the same elimination: first the swaps p_k, then r_i = r_i - m_ik r_k (book 5,
    p. 57: "devemos inicialmente efetuar todas as trocas indicadas por p_i e em seguida fazer os cálculos")."""
    r = [arithmetic.number(v) for v in r]
    for k, p in enumerate(T.swaps):
        r[k], r[p - 1] = r[p - 1], r[k]
    for k in range(T.n - 1):
        for i in range(k + 1, T.n):
            r[i] = r[i] - T.rows[i][k] * r[k]
    return r

def solve_with(T: Triangularization, r: list, arithmetic: Arithmetic) -> list[Real]:
    """Solve A c = r reusing a triangularization of A (refinement, Newton for systems)."""
    return back_substitution(T.rows, forward_with_multipliers(T, r, arithmetic), arithmetic)

def solve(A, b, arithmetic: Arithmetic = DOUBLE, pivoting: str = "partial") -> list[Real] | None:
    """x with Ax = b by Gaussian elimination; None when A is singular."""
    T = triangularize(A, [[v] for v in b], arithmetic, pivoting)
    if T.singular_at is not None:
        return None
    return back_substitution(T.rows, [row[T.n] for row in T.rows], arithmetic)

def determinant(T: Triangularization) -> Fraction:
    """det(A) = (-1)^(number of swaps) times the product of the pivots (exactly, not counted as operations)."""
    sign = (-1) ** sum(1 for k, p in enumerate(T.swaps) if p != k + 1)
    product = Fraction(1)
    for k in range(T.n):
        product *= T.rows[k][k].fraction()
    return sign * product

def condition_number(A) -> Fraction | None:
    """kappa_inf(A) = ||A||_inf ||A^-1||_inf, ||A||_inf = max_i sum_j |a_ij| (not in the book; Quarteroni 3.1). Computed
    exactly from the case's data, with the inverse of section 7 in fractions: a property of the problem, not of any
    method. None when A is singular."""
    n = len(A)
    T = triangularize(A, [[1 if i == j else 0 for j in range(n)] for i in range(n)], ExactArithmetic(), "partial")
    if T.singular_at is not None:
        return None
    exact = ExactArithmetic()
    columns = [back_substitution(T.rows, [row[n + j] for row in T.rows], exact) for j in range(n)]
    norm = max(sum(abs(Fraction(v)) for v in row) for row in A)
    inverse_norm = max(sum(abs(columns[j][i].fraction()) for j in range(n)) for i in range(n))
    return norm * inverse_norm

def positive_definite(A) -> bool:
    """A symmetric and every pivot of elimination without exchanges positive (Sylvester's criterion: the leading minors
    are the products of the pivots). Exact. Not in the book: the stiffness matrices of finite elements are like this."""
    n = len(A)
    if any(A[i][j] != A[j][i] for i in range(n) for j in range(i)):
        return False
    T = triangularize(A, [[] for _ in range(n)], ExactArithmetic(), "none")
    return T.swaps == list(range(1, n)) and all(T.rows[k][k].fraction() > 0 for k in range(n))

def _error_bound(problem: LinearSystemProblem, x) -> tuple[ErrorBound, ...]:
    if problem.exact is None or x is None:
        return ()
    actual = max(abs(float(v) - e) for v, e in zip(x, problem.exact, strict=True))
    return (ErrorBound("Error against the exact solution (measured)", r"\max_i |\bar{x}_i - \tilde{x}_i|",
                       bound=float("inf"), actual=actual),)

# ------------------------------------------------------------------------------
# Gaussian elimination
# ------------------------------------------------------------------------------
GAUSS_COLUMNS = (Column("k", "k"), Column("step", r"\mathrm{step}"), Column("pivot", r"a_{kk}"), Column("p", "p_k"),
                 Column("m", r"m_{ik}"), Column("x", r"x_k"))

def gaussian_elimination(problem: LinearSystemProblem, arithmetic: Arithmetic = DOUBLE, pivoting: str = "none") -> MethodResult:
    """
    Gaussian elimination and back substitution. Humes et al. (1984) 2 (Examples 2.1 to 2.3) and 4 (condensação
    pivotal, Examples 4.1 to 4.3). pivoting "none" swaps rows only for a zero pivot; "partial" takes the largest
    |a_ik| of the column. Counts: (4n^3 + 9n^2 - 7n)/6 operations (section 3, Table 3.1).
    """
    start = arithmetic.count.copy()
    n = problem.n
    T = triangularize(problem.A, [[v] for v in problem.b], arithmetic, pivoting)
    rows = [(0, "augmented matrix", "", "", "", "")]
    steps = [dict(T.snapshots[0], x=())]
    for k, snapshot in enumerate(T.snapshots[1:], start=1):
        matrix = snapshot["matrix"]
        rows.append((k, "elimination", matrix[k - 1][k - 1], T.swaps[k - 1], tuple(matrix[i][k - 1] for i in range(k, n)), ""))
        steps.append(dict(snapshot, x=()))
    if T.singular_at is not None:
        return MethodResult("gaussian_elimination", None, IterationTable("Elimination", GAUSS_COLUMNS, tuple(rows)),
                            StopReason.SINGULAR, steps=tuple(steps), operations=arithmetic.count - start)
    x = back_substitution(T.rows, [row[n] for row in T.rows], arithmetic)
    final = T.snapshots[-1]
    for i in range(n - 1, -1, -1):
        rows.append((i + 1, "back substitution", T.rows[i][i], "", "", x[i]))
        steps.append(dict(final, x=tuple((j + 1, x[j]) for j in range(i, n)), pivot=(i, i), swap=None, back=i))
    steps[-1]["det"] = determinant(T)
    return MethodResult("gaussian_elimination", tuple(x), IterationTable("Elimination", GAUSS_COLUMNS, tuple(rows)),
                        StopReason.COMPLETED, steps=tuple(steps), bounds=_error_bound(problem, x),
                        operations=arithmetic.count - start)

# ------------------------------------------------------------------------------
# PA = LU
# ------------------------------------------------------------------------------
LU_COLUMNS = (Column("i", "i"), Column("L", r"\mathrm{row}_i(L)"), Column("U", r"\mathrm{row}_i(U)"), Column("Pb", r"(Pb)_i"),
              Column("y", r"y_i"), Column("x", r"x_i"))

def factors(T: Triangularization, arithmetic: Arithmetic) -> tuple[tuple, tuple, tuple[int, ...]]:
    """L (unit lower triangular, the multipliers), U and the row order P of PA = LU, read from a triangularization."""
    n, one, zero = T.n, arithmetic.number(1), arithmetic.number(0)
    L = tuple(tuple(T.rows[i][j] if j < i else (one if j == i else zero) for j in range(n)) for i in range(n))
    U = tuple(tuple(T.rows[i][j] if j >= i else zero for j in range(n)) for i in range(n))
    order = list(range(1, n + 1))
    for k, p in enumerate(T.swaps):
        order[k], order[p - 1] = order[p - 1], order[k]
    return L, U, tuple(order)

def lu_decomposition(problem: LinearSystemProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """
    PA = LU with partial pivoting: L holds the multipliers of the elimination, U the triangular matrix, P the row
    exchanges p_k; then Ly = Pb (forward) and Ux = y (back). Humes et al. (1984) chapter 3, exercises (E_i matrices,
    PA = LU), and the stored multipliers of 2b and 5. The same operations as Gaussian elimination, in another order.
    """
    start = arithmetic.count.copy()
    n = problem.n
    T = triangularize(problem.A, [[v] for v in problem.b], arithmetic, "partial")
    if T.singular_at is not None:
        return MethodResult("lu_decomposition", None, IterationTable("PA = LU", LU_COLUMNS, ()), StopReason.SINGULAR,
                            operations=arithmetic.count - start)
    L, U, order = factors(T, arithmetic)
    Pb = [arithmetic.number(problem.b[i - 1]) for i in order]
    y = [row[n] for row in T.rows]                 # Ly = Pb: the forward pass the elimination already made on b
    x = back_substitution(U, y, arithmetic)
    rows = tuple((i + 1, L[i], U[i], Pb[i], y[i], x[i]) for i in range(n))
    steps = tuple({"L": L, "U": U, "P": order, "row": i, "matrix": T.snapshots[-1]["matrix"], "zeroed": n} for i in range(n))
    return MethodResult("lu_decomposition", tuple(x), IterationTable("PA = LU", LU_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=_error_bound(problem, x), operations=arithmetic.count - start)

# ------------------------------------------------------------------------------
# Iterative refinement
# ------------------------------------------------------------------------------
def wider(arithmetic: Arithmetic) -> Arithmetic:
    """The "double precision" of book section 5: 2t digits for a t-digit system; for IEEE double, exact fractions
    (then rounded back to double), the analogue of computing with twice the digits."""
    if isinstance(arithmetic, FloatingPointSystem):
        return FloatingPointSystem(arithmetic.base, 2 * arithmetic.digits, rounding=arithmetic.rounding)
    return ExactArithmetic()

def residual(A, b, x: list[Real], arithmetic: Arithmetic, wide: Arithmetic) -> list[Real]:
    """r = b - Ax computed in the wider arithmetic, each r_i then rounded to the working precision (book p. 56)."""
    r = []
    for i in range(len(A)):
        s = wide.number(A[i][0]) * wide.number(x[0].fraction())
        for j in range(1, len(A)):
            s = s + wide.number(A[i][j]) * wide.number(x[j].fraction())
        r.append(arithmetic.number((wide.number(b[i]) - s).fraction()))
    return r

def relative_variation(new: list[Real], old: list[Real], arithmetic: Arithmetic) -> Real:
    """Var^(k) = max_i v_i, v_i = |x_i^(k) - x_i^(k-1)| / |x_i^(k)| (0 when both are 0; 1 when only x_i^(k) is 0).
    Humes et al. (1984) 5 and 8, in the working arithmetic, as the book's tables show it."""
    variations = []
    for a, b in zip(new, old, strict=True):
        if a == 0:
            variations.append(arithmetic.number(0 if b == 0 else 1))
        else:
            variations.append(abs(a - b) / abs(a))
    return max(variations, key=lambda v: v.fraction())

REFINEMENT_COLUMNS = (Column("k", "k"), Column("r", r"r^{(k-1)}"), Column("c", r"c^{(k-1)}"), Column("x", r"x^{(k)}"),
                      Column("var", r"\mathrm{Var}^{(k)}"))

def iterative_refinement(problem: LinearSystemProblem, arithmetic: Arithmetic = DOUBLE, precision: float = 1e-3,
                         max_iterations: int = 10) -> MethodResult:
    """
    Iterative refinement of the solution. Humes et al. (1984) 5, Examples 5.1 and 5.2, Table 5.1. x^(0) by Gaussian
    elimination with partial pivoting; then r^(k) = b - A x^(k) with twice the digits, A c^(k) = r^(k) solved with the
    stored multipliers and swaps, x^(k+1) = x^(k) + c^(k), until Var^(k) <= epsilon or ITMAX iterations.
    """
    start = arithmetic.count.copy()
    wide = wider(arithmetic)
    wide_start = wide.count.copy()
    n = problem.n
    T = triangularize(problem.A, [[v] for v in problem.b], arithmetic, "partial")
    if T.singular_at is not None:
        return MethodResult("iterative_refinement", None, IterationTable("Table 5.1", REFINEMENT_COLUMNS, ()),
                            StopReason.SINGULAR, operations=arithmetic.count - start)
    x = back_substitution(T.rows, [row[n] for row in T.rows], arithmetic)
    rows, steps = [(0, "", "", tuple(x), "")], [{"x": tuple(x)}]
    eps = arithmetic.number(precision)
    stop = StopReason.MAX_ITERATIONS
    for k in range(1, max_iterations + 1):
        r = residual(problem.A, problem.b, x, arithmetic, wide)
        c = solve_with(T, r, arithmetic)
        new = [a + b for a, b in zip(x, c, strict=True)]
        var = relative_variation(new, x, arithmetic)
        rows.append((k, tuple(r), tuple(c), tuple(new), var))
        steps.append({"x": tuple(new)})
        x = new
        if var <= eps:
            stop = StopReason.PRECISION_REACHED
            break
    operations = (arithmetic.count - start) + (wide.count - wide_start)
    errors = [max(abs(float(v) - e) for v, e in zip(row[3], problem.exact, strict=True)) for row in rows] \
        if problem.exact is not None else []
    return MethodResult("iterative_refinement", tuple(x), IterationTable("Table 5.1", REFINEMENT_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), bounds=_error_bound(problem, x), operations=operations, errors=tuple(errors))

# ------------------------------------------------------------------------------
# Inverse
# ------------------------------------------------------------------------------
INVERSE_COLUMNS = (Column("k", "k"), Column("step", r"\mathrm{step}"), Column("pivot", r"a_{kk}"), Column("p", "p_k"),
                   Column("m", r"m_{ik}"), Column("column", r"\mathrm{column}\ j\ \mathrm{of}\ A^{-1}"))

def inverse(problem: LinearSystemProblem, arithmetic: Arithmetic = DOUBLE) -> MethodResult:
    """
    A^-1 by Gaussian elimination with partial pivoting: the n systems A x_j = e_j share one triangularization, the
    identity's columns riding along as n right-hand sides. Humes et al. (1984) 7, Example 7.1.
    """
    start = arithmetic.count.copy()
    n = problem.n
    identity = [[1 if i == j else 0 for j in range(n)] for i in range(n)]
    T = triangularize(problem.A, identity, arithmetic, "partial")
    rows = [(0, "augmented matrix [A | I]", "", "", "", "")]
    steps = [dict(T.snapshots[0], x=())]
    for k, snapshot in enumerate(T.snapshots[1:], start=1):
        matrix = snapshot["matrix"]
        rows.append((k, "elimination", matrix[k - 1][k - 1], T.swaps[k - 1], tuple(matrix[i][k - 1] for i in range(k, n)), ""))
        steps.append(dict(snapshot, x=()))
    if T.singular_at is not None:
        return MethodResult("inverse", None, IterationTable("Inverse", INVERSE_COLUMNS, tuple(rows)), StopReason.SINGULAR,
                            steps=tuple(steps), operations=arithmetic.count - start)
    columns = []
    for j in range(n):
        x = back_substitution(T.rows, [row[n + j] for row in T.rows], arithmetic)
        columns.append(x)
        rows.append((j + 1, "back substitution", "", "", "", tuple(x)))
        steps.append(dict(T.snapshots[-1], x=(), column=j, swap=None))
    X = tuple(tuple(columns[j][i] for j in range(n)) for i in range(n))
    residual_error = max(abs(sum(problem.A[i][k] * X[k][j].fraction() for k in range(n)) - (1 if i == j else 0))
                         for i in range(n) for j in range(n))
    bound = ErrorBound("Residual of the inverse (measured)", r"\max_{ij} |(A\,A^{-1} - I)_{ij}|", bound=float("inf"),
                       actual=float(residual_error))
    return MethodResult("inverse", X, IterationTable("Inverse", INVERSE_COLUMNS, tuple(rows)), StopReason.COMPLETED,
                        steps=tuple(steps), bounds=(bound,), operations=arithmetic.count - start)

# ------------------------------------------------------------------------------
# Gauss-Seidel and its convergence criteria
# ------------------------------------------------------------------------------
DIVERGENCE_LIMIT = 1e12

def sassenfeld_betas(A) -> list[Fraction]:
    """beta_1 = sum_{j>1} |a_1j| / |a_11|, beta_i = (sum_{j<i} |a_ij| beta_j + sum_{j>i} |a_ij|) / |a_ii| (book (8.6)),
    exactly, from the case's data."""
    betas: list[Fraction] = []
    for i, row in enumerate(A):
        total = sum((abs(row[j]) * betas[j] for j in range(i)), Fraction(0)) + sum((abs(row[j]) for j in range(i + 1, len(A))),
                                                                                  Fraction(0))
        betas.append(total / abs(row[i]))
    return betas

def criteria(A) -> tuple:
    """Sassenfeld (Prop. 8.2) and the row criterion (Prop. 8.4), both sufficient only; for order 2 also Prop. 8.1,
    necessary and sufficient."""
    if any(A[i][i] == 0 for i in range(len(A))):
        return ()
    betas = sassenfeld_betas(A)
    M = max(betas)
    rows_hold = all(sum(abs(v) for j, v in enumerate(row) if j != i) < abs(row[i]) for i, row in enumerate(A))
    checks = [HypothesisCheck(rf"M = \max_i \beta_i = {float(M):.4g} < 1", "Sassenfeld's criterion (Prop. 8.2, sufficient)",
                              holds=M < 1, informative=True),
              HypothesisCheck(r"\sum_{j \neq i} |a_{ij}| < |a_{ii}|", "Row criterion: strict diagonal dominance (Prop. 8.4, "
                              "sufficient)", holds=rows_hold, informative=True)]
    if len(A) == 2:
        checks.append(_order_two(A, "Gauss-Seidel"))
    elif positive_definite(A):
        checks.append(HypothesisCheck(r"A = A^T,\ x^T A x > 0", "A symmetric positive definite: Gauss-Seidel converges "
                                      "(Quarteroni 7.2, not in the book; sufficient)", holds=True, informative=True))
    return tuple(checks)

def _order_two(A, method: str) -> HypothesisCheck:
    ratio = abs(A[0][1] * A[1][0] / (A[0][0] * A[1][1]))
    return HypothesisCheck(rf"\left|\frac{{a_{{12}} a_{{21}}}}{{a_{{11}} a_{{22}}}}\right| = {float(ratio):.4g} < 1",
                           f"Prop. 8.1: for order 2, {method} converges if and only if this holds", holds=ratio < 1)

def jacobi_criteria(A) -> tuple:
    """Jacobi: the row criterion (sufficient) and, for order 2, the same condition as Prop. 8.1 (necessary and
    sufficient: the iteration matrix has eigenvalues +-sqrt(a12 a21 / (a11 a22))). Sassenfeld does not apply."""
    if any(A[i][i] == 0 for i in range(len(A))):
        return ()
    rows_hold = all(sum(abs(v) for j, v in enumerate(row) if j != i) < abs(row[i]) for i, row in enumerate(A))
    checks = [HypothesisCheck(r"\sum_{j \neq i} |a_{ij}| < |a_{ii}|", "Row criterion: strict diagonal dominance "
                              "(sufficient for Jacobi too)", holds=rows_hold, informative=True)]
    if len(A) == 2:
        checks.append(_order_two(A, "Jacobi"))
    return tuple(checks)

SEIDEL_COLUMNS = (Column("k", "k"), Column("x", r"x^{(k)}"), Column("var", r"\mathrm{Var}^{(k)}"))

def gauss_seidel(problem: LinearSystemProblem, arithmetic: Arithmetic = DOUBLE, precision: float = 1e-3,
                 max_iterations: int = 50) -> MethodResult:
    """
    Gauss-Seidel iteration. Humes et al. (1984) 8, (8.2), Tables 8.1 and 8.2: x_i^(k+1) = (b_i - sum_{j<i} a_ij x_j^(k+1)
    - sum_{j>i} a_ij x_j^(k)) / a_ii, stopping when Var^(k) <= epsilon or after ITMAX iterations. Each new component
    is used at once. Convergence: Prop. 8.1 (order 2), Sassenfeld (8.2) and the row criterion (8.4) are checked.
    """
    return _iterate("gauss_seidel", problem, arithmetic, precision, max_iterations, newest=True)

def jacobi(problem: LinearSystemProblem, arithmetic: Arithmetic = DOUBLE, precision: float = 1e-3,
           max_iterations: int = 50) -> MethodResult:
    """
    Jacobi iteration (not in the book; Quarteroni 7.2): x_i^(k+1) = (b_i - sum_{j != i} a_ij x_j^(k)) / a_ii, every
    component from the previous iterate only, with the book's stop Var^(k) <= epsilon. The splitting A = D - (L + U)
    with D the diagonal: the simplest preconditioner of the conjugate gradient solvers (Ansys JCG).
    """
    return _iterate("jacobi", problem, arithmetic, precision, max_iterations, newest=False)

def _iterate(name: str, problem: LinearSystemProblem, arithmetic: Arithmetic, precision: float, max_iterations: int,
             newest: bool) -> MethodResult:
    """The loop of Gauss-Seidel (newest values used at once) and Jacobi (only the previous iterate)."""
    start = arithmetic.count.copy()
    n, A = problem.n, problem.A
    hypotheses = criteria(A) if newest else jacobi_criteria(A)
    title = "Gauss-Seidel" if newest else "Jacobi"
    x0 = problem.x0 or (0.0,) * n
    x = [arithmetic.number(v) for v in x0]
    rows, steps = [(0, tuple(x), "")], [{"x": tuple(x), "path": ((float(x[0]), float(x[1])),) if n == 2 else ()}]
    if any(A[i][i] == 0 for i in range(n)):
        return MethodResult(name, None, IterationTable(title, SEIDEL_COLUMNS, tuple(rows)),
                            StopReason.ZERO_DERIVATIVE, steps=tuple(steps), operations=arithmetic.count - start)
    a = [[arithmetic.number(v) for v in row] for row in A]
    b = [arithmetic.number(v) for v in problem.b]
    eps = arithmetic.number(precision)
    stop = StopReason.MAX_ITERATIONS
    path = list(steps[0]["path"])
    for k in range(1, max_iterations + 1):
        old = list(x)
        source = x if newest else old              # Gauss-Seidel reads x as it is updated; Jacobi the old vector
        for i in range(n):
            s = b[i]
            for j in range(n):
                if j != i:
                    s = s - a[i][j] * source[j]
            x[i] = s / a[i][i]
            if n == 2 and newest:
                path.append((float(x[0]), float(x[1])))
        if n == 2 and not newest:                  # Jacobi moves both coordinates at once
            path.append((float(x[0]), float(x[1])))
        var = relative_variation(x, old, arithmetic)
        rows.append((k, tuple(x), var))
        steps.append({"x": tuple(x), "path": tuple(path)})
        if any(abs(float(v)) > DIVERGENCE_LIMIT for v in x):
            stop = StopReason.DIVERGED
            break
        if var <= eps:
            stop = StopReason.PRECISION_REACHED
            break
    bounds = []
    M = float(max(sassenfeld_betas(A))) if newest else 1.0          # Prop. 8.3 holds for Gauss-Seidel only
    if problem.exact is not None:
        actual = max(abs(float(v) - e) for v, e in zip(x, problem.exact, strict=True))
        if M < 1 and len(rows) > 2:
            last_step = max(abs(float(u) - float(v)) for u, v in zip(rows[-1][1], rows[-2][1], strict=True))
            first_step = max(abs(float(u) - float(v)) for u, v in zip(rows[1][1], rows[0][1], strict=True))
            k = len(rows) - 1
            bounds.append(ErrorBound("Prop. 8.3 (a posteriori)", r"\max_i |\bar{x}_i - x_i^{(k)}| \leq \frac{M}{1-M}"
                                     r"\max_i |x_i^{(k)} - x_i^{(k-1)}|", bound=M / (1 - M) * last_step, actual=actual))
            bounds.append(ErrorBound("A priori", r"\max_i |\bar{x}_i - x_i^{(k)}| \leq \frac{M^k}{1-M}\max_i |x_i^{(1)} - x_i^{(0)}|",
                                     bound=M ** k / (1 - M) * first_step, actual=actual))
        else:
            bounds.extend(_error_bound(problem, x))
    errors = [max(abs(float(v) - e) for v, e in zip(row[1], problem.exact, strict=True)) for row in rows] \
        if problem.exact is not None else []
    return MethodResult(name, tuple(x), IterationTable(title, SEIDEL_COLUMNS, tuple(rows)), stop,
                        steps=tuple(steps), hypotheses=hypotheses, bounds=tuple(bounds), operations=arithmetic.count - start,
                        errors=tuple(errors))

SASSENFELD_COLUMNS = (Column("i", "i"), Column("beta", r"\beta_i"))

def sassenfeld(problem: LinearSystemProblem) -> MethodResult:
    """Sassenfeld's beta_i (8.6) and M = max beta_i (Prop. 8.2), exactly; the row criterion and, for order 2, Prop. 8.1.
    Humes et al. (1984) 8b, Examples 8.3 to 8.5."""
    if any(problem.A[i][i] == 0 for i in range(problem.n)):
        return MethodResult("sassenfeld", None, IterationTable("Sassenfeld", SASSENFELD_COLUMNS, ()), StopReason.ZERO_DERIVATIVE)
    betas = sassenfeld_betas(problem.A)
    rows = tuple((i + 1, beta) for i, beta in enumerate(betas))
    steps = tuple({"betas": tuple(betas[: i + 1])} for i in range(len(betas)))
    return MethodResult("sassenfeld", max(betas), IterationTable("Sassenfeld", SASSENFELD_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, hypotheses=criteria(problem.A))
