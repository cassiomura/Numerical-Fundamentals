# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: linear_systems.py
# ==============================================================================
"""
Chapter 3, linear systems Ax = b (Humes et al. 1984, chapter 3): the readable numerical cores. Gaussian elimination
with the multipliers kept below the diagonal (2b), with partial pivoting (4), PA = LU, the Cholesky factorization A = LLᵀ
and the condition number (both beyond the book; Quarteroni 3.1), and, for sparse matrices, the numbering of the
unknowns (P A Pᵀ), the profile, the fill-in of the Cholesky factor and the reverse Cuthill-McKee ordering (beyond the
book too), and two iterative methods for a symmetric positive definite A, the gradient and the conjugate gradient with
or without the Jacobi preconditioner (beyond the book; Quarteroni 7.2). Each function is the method as the book states it;
the book's tables and the checks are built around them in validation/records. NumPy is only the container of the
matrices: no routine of numpy.linalg is used.
"""
import math

import numpy as np

class SingularMatrixError(ArithmeticError):
    """A zero pivot with only zeros below it: det(A) = 0."""

# ------------------------------------------------------------------------------
# Gaussian elimination
# ------------------------------------------------------------------------------
def triangularize(A, b, pivoting="partial"):
    """
    Elimination (Humes 3.2b and 3.4). At stage k the pivot row p is the one with the largest |a_ik| (partial
    pivoting), or the first with a_ik != 0 (no pivoting); then each row below loses m_ik times the pivot row, which
    does not change the solution. The multiplier m_ik is kept where the zero appears (book (2.11)).
    Returns the augmented matrix [U | c] and its history: the pivot row and the matrix after each stage.
    """
    n = len(b)
    M = np.column_stack([A, b]).astype(float)
    history = [(None, M.copy())]
    for k in range(n - 1):
        if pivoting == "partial":
            p = max(range(k, n), key=lambda i: abs(M[i, k]))
        else:
            p = next((i for i in range(k, n) if M[i, k] != 0), k)
        if M[p, k] == 0:
            raise SingularMatrixError(f"no pivot in column {k + 1}: det(A) = 0")
        M[[k, p]] = M[[p, k]]
        for i in range(k + 1, n):
            m = M[i, k] / M[k, k]
            M[i, k:] = M[i, k:] - m * M[k, k:]
            M[i, k] = m
        history.append((p, M.copy()))
    if M[n - 1, n - 1] == 0:
        raise SingularMatrixError(f"no pivot in column {n}: det(A) = 0")
    return M, history

def back_substitution(U, c):
    """A triangular system, from the last equation up: x_i = (c_i - sum_(j>i) u_ij x_j) / u_ii (Humes 3.2a, (2.2))."""
    n = len(c)
    x = np.zeros(n)
    for i in reversed(range(n)):
        x[i] = (c[i] - sum(U[i, j] * x[j] for j in range(i + 1, n))) / U[i, i]
    return x

def gaussian_elimination(A, b, pivoting="partial"):
    """Ax = b by elimination and back substitution (Humes 3.2 and 3.4): about 2n^3/3 operations."""
    n = len(b)
    M, history = triangularize(A, b, pivoting)
    return back_substitution(M[:, :n], M[:, n])

# ------------------------------------------------------------------------------
# PA = LU
# ------------------------------------------------------------------------------
def lu_decomposition(A):
    """
    PA = LU with partial pivoting (Humes ch. 3, exercises): the same elimination written as a factorization.
    L keeps the multipliers, U the triangle, P the row exchanges. A singular A raises nothing here (triangularize raises
    SingularMatrixError): a column with no non-zero pivot divides 0 by 0, so L and U hold NaN (NumPy warns), and a zero
    last pivot leaves a zero on the diagonal of U.
    """
    n = len(A)
    U = np.array(A, dtype=float)
    L = np.eye(n)
    P = np.eye(n)
    for k in range(n - 1):
        p = max(range(k, n), key=lambda i: abs(U[i, k]))
        U[[k, p]] = U[[p, k]]
        P[[k, p]] = P[[p, k]]
        L[[k, p], :k] = L[[p, k], :k]
        for i in range(k + 1, n):
            L[i, k] = U[i, k] / U[k, k]
            U[i, k + 1:] = U[i, k + 1:] - L[i, k] * U[k, k + 1:]
            U[i, k] = 0.0
    return P, L, U

def forward_substitution(L, b):
    """A lower triangular system, from the first equation down."""
    n = len(b)
    y = np.zeros(n)
    for i in range(n):
        y[i] = (b[i] - sum(L[i, j] * y[j] for j in range(i))) / L[i, i]
    return y

def lu_solve(P, L, U, b):
    """Once A is factored, each right-hand side costs two triangular systems: Ly = Pb, then Ux = y."""
    y = forward_substitution(L, P @ b)
    return back_substitution(U, y)

# ------------------------------------------------------------------------------
# Cholesky: A = L L^T
# ------------------------------------------------------------------------------
def cholesky(A):
    """
    A = L L^T for a symmetric positive definite A (standard result, not in Humes), column by column: each diagonal
    entry is the square root of what the earlier columns leave of a_jj, each entry below it follows by division. No
    pivoting and only the lower half of A is read; about n^3/3 operations, half of PA = LU. A negative number under the
    root (math.sqrt raises ValueError) means A is not positive definite. A zero pivot (A singular) raises nothing: the
    entries below it are divided by zero, so L holds inf or NaN (NumPy warns), and a zero last pivot leaves a zero on
    the diagonal of L.
    """
    n = len(A)
    L = np.zeros((n, n))
    for j in range(n):
        L[j, j] = math.sqrt(A[j, j] - sum(L[j, k] ** 2 for k in range(j)))
        for i in range(j + 1, n):
            L[i, j] = (A[i, j] - sum(L[i, k] * L[j, k] for k in range(j))) / L[j, j]
    return L

def cholesky_solve(L, b):
    """Once A = L L^T, each right-hand side costs two triangular systems: Ly = b, then L^T x = y."""
    y = forward_substitution(L, b)
    return back_substitution(L.T, y)

# ------------------------------------------------------------------------------
# Sparse matrices: fill-in, profile and the numbering of the unknowns
# ------------------------------------------------------------------------------
def reordered(A, order):
    """
    P A P^T: the same system with its unknowns numbered again, rows and columns alike; order[k] is the old index of the
    new k-th unknown. The pattern of non-zeros depends on the numbering, the solution does not (Quarteroni, Numerical
    Models for Differential Problems, 4.5.1 and 8.3).
    """
    return np.array([[A[i, j] for j in order] for i in order], dtype=float)

def envelope(A):
    """
    The profile of a symmetric A (standard result, not in Quarteroni): for each row i of the lower half, the column of
    its first non-zero. Every non-zero of the Cholesky factor L lies between that column and the diagonal.
    """
    return [next(j for j in range(i + 1) if A[i, j] != 0) for i in range(len(A))]

def fill_in(A, L):
    """The fill-in of A = L L^T: the entries below the diagonal that are zero in A and not zero in L."""
    n = len(A)
    filled = []
    for i in range(n):
        for j in range(i):
            if A[i, j] == 0 and L[i, j] != 0:
                filled.append((i, j))
    return filled

def reverse_cuthill_mckee(A):
    """
    A numbering that keeps the non-zeros near the diagonal (Cuthill and McKee's ordering, reversed; standard result,
    not in Quarteroni): start at an unknown with the fewest neighbours, number its neighbours, fewest first, then
    theirs, layer by layer (a new start for each part not reached); then read the list backwards. Only the
    pattern of A is used, never its values.
    """
    n = len(A)
    neighbours = [[j for j in range(n) if j != i and A[i, j] != 0] for i in range(n)]
    degree = [len(neighbours[i]) for i in range(n)]
    order = []
    while len(order) < n:
        order.append(min((i for i in range(n) if i not in order), key=lambda i: degree[i]))
        for i in order:
            for j in sorted(neighbours[i], key=lambda j: degree[j]):
                if j not in order:
                    order.append(j)
    return order[::-1]

# ------------------------------------------------------------------------------
# Iterative methods for a symmetric positive definite A: the gradient and the conjugate gradient
# ------------------------------------------------------------------------------
def jacobi_preconditioner(A):
    """
    The Jacobi preconditioner M = diag(A) (Quarteroni, Numerical Models for Differential Problems, 7.2.1: P = D(A)),
    kept as the vector of the diagonal: solving M z = r is z_i = r_i / a_ii.
    """
    return np.array([A[i, i] for i in range(len(A))], dtype=float)

def steepest_descent(A, b, x0=None, tol=1e-8, max_iterations=None):
    """
    The gradient method (Quarteroni 7.2.2): x = A^-1 b is the minimum of the energy phi(y) = y^T A y / 2 - y^T b, and
    the residual r = b - A x points downhill. Each step goes along r as far as phi decreases. Stops when
    ||r_k|| / ||b|| <= tol, with tol >= 0: a negative tol is never met, and once the residual is exactly zero the
    next step is 0/0 and the iterates are NaN. Returns x, the iterates and the relative residuals.
    """
    n = len(b)
    if norm(b) == 0:
        return np.zeros(n), [np.zeros(n)], [0.0]
    x = np.zeros(n) if x0 is None else np.array(x0, dtype=float)
    r = b - A @ x
    iterates, residuals = [x.copy()], [norm(r) / norm(b)]
    for k in range(max_iterations or 10 * n):
        if residuals[-1] <= tol:
            break
        Ar = A @ r
        alpha = (r @ r) / (r @ Ar)
        x = x + alpha * r
        r = r - alpha * Ar
        iterates.append(x.copy())
        residuals.append(norm(r) / norm(b))
    return x, iterates, residuals

def conjugate_gradient(A, b, M=None, x0=None, tol=1e-8, max_iterations=None):
    """
    The preconditioned conjugate gradient (Quarteroni 7.2.2). Each direction p_k+1 = z_k+1 - beta_k p_k is A-orthogonal
    to the one before, (A p_k)^T p_k+1 = 0, and the step alpha_k is the lowest energy along it: without rounding the
    solution is reached in at most n steps. M is the diagonal of the preconditioner (z = r / M; None: M = I, the plain
    method); the iterations needed grow like the square root of K2(M^-1 A). Stops when ||r_k|| / ||b|| <= tol, with
    tol >= 0: a negative tol is never met, and once the residual is exactly zero the next step is 0/0 and the iterates
    are NaN. Returns x, the iterates and the relative residuals.
    """
    n = len(b)
    if norm(b) == 0:
        return np.zeros(n), [np.zeros(n)], [0.0]
    x = np.zeros(n) if x0 is None else np.array(x0, dtype=float)
    r = b - A @ x
    z = r if M is None else r / M
    p = z.copy()
    iterates, residuals = [x.copy()], [norm(r) / norm(b)]
    for k in range(max_iterations or 10 * n):
        if residuals[-1] <= tol:
            break
        Ap = A @ p
        alpha = (p @ r) / (Ap @ p)
        x = x + alpha * p
        r = r - alpha * Ap
        z = r if M is None else r / M
        beta = (Ap @ z) / (Ap @ p)
        p = z - beta * p
        iterates.append(x.copy())
        residuals.append(norm(r) / norm(b))
    return x, iterates, residuals

# ------------------------------------------------------------------------------
# Sensitivity: singular values, the condition number, the scaled residual
# ------------------------------------------------------------------------------
EPSILON = 2.0 ** -52

def norm(v):
    """||v||_2 = the square root of the sum of the squares."""
    return math.sqrt(sum(x * x for x in v))

def singular_values(A, sweeps=60):
    """
    The singular values of A, largest first, by one-sided Jacobi rotations (Hestenes' method; standard result, not in
    Humes): two columns that are not orthogonal are rotated in their plane until they are. When every pair is
    orthogonal the columns are the principal axes of the image of the unit sphere, and their lengths are the singular
    values. Neither the inverse nor the product A^T A is formed.
    """
    U = np.array(A, dtype=float)
    n = U.shape[1]
    for sweep in range(sweeps):
        rotated = False
        for p in range(n - 1):
            for q in range(p + 1, n):
                alpha = float(U[:, p] @ U[:, p])
                beta = float(U[:, q] @ U[:, q])
                gamma = float(U[:, p] @ U[:, q])
                if abs(gamma) <= EPSILON * math.sqrt(alpha * beta):
                    continue
                zeta = (beta - alpha) / (2 * gamma)
                t = math.copysign(1.0, zeta) / (abs(zeta) + math.hypot(1.0, zeta))
                c = 1 / math.hypot(1.0, t)
                s = c * t
                U[:, p], U[:, q] = c * U[:, p] - s * U[:, q], s * U[:, p] + c * U[:, q]
                rotated = True
        if not rotated:
            break
    return sorted((norm(U[:, j]) for j in range(n)), reverse=True)

def condition_number(A):
    """
    kappa_2(A) = ||A||_2 ||A^-1||_2 = sigma_max / sigma_min (Quarteroni 3.1; the book shows the effect in 3.6): a
    relative change of b can move the solution up to kappa times as much, whatever the method. A singular A has
    sigma_min = 0 and the division raises ZeroDivisionError.
    """
    sigma = singular_values(A)
    return sigma[0] / sigma[-1]

def residual(A, x, b):
    """r = b - A x: what the computed x leaves unsatisfied in each equation."""
    return b - A @ x

def scaled_residual(A, x, b):
    """
    eta = ||b - A x||_2 / (||A||_2 ||x||_2 + ||b||_2): the residual against the sizes of the data and of the solution.
    A small eta says that x solves a system close to the one given; it does not say that x is close to the solution.
    """
    return norm(residual(A, x, b)) / (singular_values(A)[0] * norm(x) + norm(b))
