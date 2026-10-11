# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                     Title: records/linear_systems.py
# ==============================================================================
"""Records of chapter 3: the cores of linear_systems.py run on a case, with the elimination stage by stage, the
factors of PA = LU and of Cholesky, the operation counts."""
import numpy as np

from numerical_fundamentals import linear_systems
from numerical_fundamentals.linear_systems import SingularMatrixError
from numerical_fundamentals.validation.problems import LinearSystemProblem
from numerical_fundamentals.validation.results import Column, ErrorBound, HypothesisCheck, IterationTable, MethodResult, StopReason

def _arrays(problem: LinearSystemProblem) -> tuple[np.ndarray, np.ndarray]:
    return np.array(problem.A, dtype=float), np.array(problem.b, dtype=float)

def _error_bound(problem: LinearSystemProblem, x) -> tuple[ErrorBound, ...]:
    if problem.exact is None or x is None:
        return ()
    actual = max(abs(v - e) for v, e in zip(x, problem.exact, strict=True))
    return (ErrorBound("Error against the exact solution (measured)", r"\max_i |\bar{x}_i - \tilde{x}_i|",
                       bound=float("inf"), actual=actual),)

def determinant(M: np.ndarray, swaps: list[int]) -> float:
    """det(A) = (-1)^(number of exchanges) times the product of the pivots (Humes 3.9)."""
    sign = (-1) ** sum(1 for k, p in enumerate(swaps) if p != k)
    return sign * float(np.prod([M[k, k] for k in range(len(M))]))

# ------------------------------------------------------------------------------
# Operation counts (additions, multiplications, divisions and square roots, one each)
# ------------------------------------------------------------------------------
def cramer_operations(n: int) -> int:
    """S_n of the book (section 1): A_n = n - 1 + n A_{n-1}, M_n = n + n M_{n-1}, S_n = (n + 1)(A_n + M_n) + n."""
    additions = multiplications = 0
    for m in range(2, n + 1):
        additions, multiplications = m - 1 + m * additions, m + m * multiplications
    return (n + 1) * (additions + multiplications) + n

def elimination_operations(n: int) -> int:
    """G_n of the book's Table 3.1: elimination with its right-hand side and back substitution."""
    return (4 * n ** 3 + 9 * n ** 2 - 7 * n) // 6

def lu_factor_operations(n: int) -> int:
    """PA = LU alone: at stage k, n - k divisions and 2 (n - k)^2 for the updates."""
    return n * (n - 1) // 2 + (n - 1) * n * (2 * n - 1) // 3

def lu_solve_operations(n: int) -> int:
    """Ly = Pb (unit diagonal) and Ux = y."""
    return 2 * n * n - n

def cholesky_factor_operations(n: int) -> int:
    """Column j: n - j entries of 2j + 1 operations each (the diagonal one ends with a square root)."""
    return n * (n + 1) * (2 * n + 1) // 6

def cholesky_solve_operations(n: int) -> int:
    """Ly = b and L^T x = y, both with a diagonal to divide by."""
    return 2 * n * n

# ------------------------------------------------------------------------------
# Gaussian elimination
# ------------------------------------------------------------------------------
GAUSS_COLUMNS = (Column("k", "k"), Column("step", r"\mathrm{step}"), Column("pivot", r"a_{kk}"), Column("p", "p_k"),
                 Column("m", r"m_{ik}"), Column("x", r"x_k"))

def gaussian_elimination(problem: LinearSystemProblem, pivoting: str = "partial") -> MethodResult:
    A, b = _arrays(problem)
    n = problem.n
    try:
        M, history = linear_systems.triangularize(A, b, pivoting)
    except SingularMatrixError:
        return MethodResult("gaussian_elimination", None, IterationTable("Elimination", GAUSS_COLUMNS, ()), StopReason.SINGULAR)
    rows = [(0, "augmented matrix", "", "", "", "")]
    steps = [{"stage": 0, "matrix": history[0][1], "pivot": None, "swap": None, "zeroed": 0, "x": ()}]
    swaps = []
    for k, (p, matrix) in enumerate(history[1:], start=1):
        swaps.append(p)
        rows.append((k, "elimination", matrix[k - 1, k - 1], p + 1, tuple(matrix[i, k - 1] for i in range(k, n)), ""))
        steps.append({"stage": k, "matrix": matrix, "pivot": (k - 1, k - 1), "swap": (k - 1, p) if p != k - 1 else None,
                      "zeroed": k, "x": ()})
    x = linear_systems.back_substitution(M[:, :n], M[:, n])
    for i in range(n - 1, -1, -1):
        rows.append((i + 1, "back substitution", M[i, i], "", "", x[i]))
        steps.append(dict(steps[len(history) - 1], x=tuple((j + 1, x[j]) for j in range(i, n)), pivot=(i, i), swap=None, back=i))
    steps[-1]["det"] = determinant(M, swaps)
    return MethodResult("gaussian_elimination", tuple(x), IterationTable("Elimination", GAUSS_COLUMNS, tuple(rows)),
                        StopReason.COMPLETED, steps=tuple(steps), bounds=_error_bound(problem, x))

# ------------------------------------------------------------------------------
# PA = LU
# ------------------------------------------------------------------------------
LU_COLUMNS = (Column("i", "i"), Column("L", r"\mathrm{row}_i(L)"), Column("U", r"\mathrm{row}_i(U)"), Column("Pb", r"(Pb)_i"),
              Column("y", r"y_i"), Column("x", r"x_i"))

def lu_decomposition(problem: LinearSystemProblem) -> MethodResult:
    A, b = _arrays(problem)
    n = problem.n
    with np.errstate(divide="ignore", invalid="ignore"):
        P, L, U = linear_systems.lu_decomposition(A)
    if any(U[k, k] == 0 for k in range(n)):
        return MethodResult("lu_decomposition", None, IterationTable("PA = LU", LU_COLUMNS, ()), StopReason.SINGULAR)
    Pb = P @ b
    y = linear_systems.forward_substitution(L, Pb)
    x = linear_systems.back_substitution(U, y)
    order = tuple(int(np.argmax(P[i])) + 1 for i in range(n))
    rows = tuple((i + 1, tuple(L[i]), tuple(U[i]), Pb[i], y[i], x[i]) for i in range(n))
    steps = tuple({"L": L, "U": U, "P": order, "row": i} for i in range(n))
    return MethodResult("lu_decomposition", tuple(x), IterationTable("PA = LU", LU_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, bounds=_error_bound(problem, x))

# ------------------------------------------------------------------------------
# Positive definiteness
# ------------------------------------------------------------------------------
def positive_definite(A) -> bool:
    """A symmetric and every pivot of elimination without exchanges positive (Sylvester's criterion)."""
    A = np.array(A, dtype=float)
    n = len(A)
    if not np.array_equal(A, A.T):
        return False
    try:
        M, history = linear_systems.triangularize(A, np.zeros(n), pivoting="none")
    except SingularMatrixError:
        return False
    return all(p == k for k, (p, _) in enumerate(history[1:])) and all(M[k, k] > 0 for k in range(n))

# ------------------------------------------------------------------------------
# Cholesky: A = L L^T
# ------------------------------------------------------------------------------
CHOLESKY_COLUMNS = (Column("i", "i"), Column("L", r"\mathrm{row}_i(L)"), Column("y", r"y_i"), Column("x", r"x_i"))

def cholesky(problem: LinearSystemProblem) -> MethodResult:
    A, b = _arrays(problem)
    n = problem.n
    hypotheses = (HypothesisCheck(r"A = A^T,\ x^T A x > 0", "A symmetric positive definite: every number under a square "
                                  "root is positive (Sylvester's criterion on the pivots)", holds=positive_definite(problem.A)),)
    empty = IterationTable("A = LLᵀ", CHOLESKY_COLUMNS, ())
    if not np.array_equal(A, A.T):
        return MethodResult("cholesky", None, empty, StopReason.NOT_POSITIVE_DEFINITE, hypotheses=hypotheses)
    try:
        with np.errstate(divide="ignore", invalid="ignore"):
            L = linear_systems.cholesky(A)
    except ValueError:
        return MethodResult("cholesky", None, empty, StopReason.NOT_POSITIVE_DEFINITE, hypotheses=hypotheses)
    if any(L[j, j] == 0 for j in range(n)) or not np.all(np.isfinite(L)):
        step = {"L": L, "U": L.T, "names": ("L", "Lᵀ"), "row": n - 1}
        return MethodResult("cholesky", None, empty, StopReason.SINGULAR, steps=(step,), hypotheses=hypotheses)
    y = linear_systems.forward_substitution(L, b)
    x = linear_systems.back_substitution(L.T, y)
    rows = tuple((i + 1, tuple(L[i]), y[i], x[i]) for i in range(n))
    steps = tuple({"L": L, "U": L.T, "names": ("L", "Lᵀ"), "row": i} for i in range(n))
    return MethodResult("cholesky", tuple(x), IterationTable("A = LLᵀ", CHOLESKY_COLUMNS, rows), StopReason.COMPLETED,
                        steps=steps, hypotheses=hypotheses, bounds=_error_bound(problem, x))
