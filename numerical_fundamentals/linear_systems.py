# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                         Title: linear_systems.py
# ==============================================================================
"""
Chapter 3, linear systems Ax = b (Humes et al. 1984, chapter 3): the readable numerical cores. Gaussian elimination
with the multipliers kept below the diagonal (2b), with partial pivoting (4), PA = LU, the Cholesky factorization A = LLᵀ
and the condition number (both beyond the book; Quarteroni 3.1). Each function is
the method as the book states it; the window's tables, checks and pictures are built around them in records.py. NumPy
is only the container of the matrices: no routine of numpy.linalg is used.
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
    L keeps the multipliers, U the triangle, P the row exchanges.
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
    root (math.sqrt raises ValueError) means A is not positive definite; a zero pivot, that A is singular.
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
# Sensitivity: the condition number
# ------------------------------------------------------------------------------
def infinity_norm(A):
    """||A|| = the largest sum of |a_ij| along a row."""
    return max(sum(abs(a) for a in row) for row in A)

def inverse(A):
    """Column j of the inverse solves A x = e_j (Humes 3.7)."""
    n = len(A)
    columns = [gaussian_elimination(A, e) for e in np.eye(n)]
    return np.column_stack(columns)

def condition_number(A):
    """
    kappa(A) = ||A|| ||A^-1|| (Quarteroni 3.1; the book shows the effect in 3.6): a relative change of the data can
    move the solution kappa times as much, whatever the method. About log10(kappa) digits are lost.
    """
    return infinity_norm(A) * infinity_norm(inverse(A))
