# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_linear_systems.py
# ==============================================================================
import math

import numpy as np
import pytest

from numerical_fundamentals import linear_systems
from numerical_fundamentals.linear_systems import SingularMatrixError
from numerical_fundamentals.validation.problems import LinearSystemProblem
from numerical_fundamentals.validation.records.linear_systems import cholesky as cholesky_record
from numerical_fundamentals.validation.records.linear_systems import (cholesky_factor_operations, cholesky_solve_operations,
                                                           elimination_operations, gaussian_elimination, lu_decomposition,
                                                           lu_factor_operations, lu_solve_operations, positive_definite)
from numerical_fundamentals.validation.results import StopReason

def system(A, b, exact=None, x0=None) -> LinearSystemProblem:
    return LinearSystemProblem(tuple(tuple(float(v) for v in row) for row in A), tuple(float(v) for v in b), exact, x0)

EX_2_1 = system([[3, -2, 5], [6, -9, 12], [-5, 0, 2]], [20, 51, 1], (1, -1, 3))
EX_2_2 = system([[2, -1, 3, 5], [6, -3, 12, 11], [4, -1, 10, 8], [0, -2, -8, 10]], [-7, 4, 4, -60], (1, -2, 3, -4))
EX_2_3 = system([[3, -2, 5, 1], [-6, 4, -8, 1], [9, -6, 19, 1], [6, -4, -6, 15]], [7, -9, 23, 11])
EX_4_1 = system([[1, 4, 52], [27, 110, -3], [22, 2, 14]], [57, 134, 38], (1, 1, 1))

def test_the_cores_on_plain_arrays():
    A, b = np.array([[2.0, 1.0], [1.0, 3.0]]), np.array([3.0, 4.0])
    assert list(linear_systems.gaussian_elimination(A, b)) == [1.0, 1.0]
    P, L, U = linear_systems.lu_decomposition(A)
    assert np.allclose(P @ A, L @ U) and list(linear_systems.lu_solve(P, L, U, b)) == pytest.approx([1.0, 1.0])
    with pytest.raises(SingularMatrixError):
        linear_systems.gaussian_elimination(np.array(EX_2_3.A), np.array(EX_2_3.b))

def test_book_example_2_1():
    result = gaussian_elimination(EX_2_1, pivoting="none")
    assert result.value == pytest.approx((1, -1, 3))
    assert result.steps[-1]["det"] == pytest.approx(-135)          # 3 * (-5) * 9: Gauss gives det(A) on the way (book section 9)

def test_book_example_2_2_zero_pivot_swaps_with_the_first_nonzero_row_below():
    result = gaussian_elimination(EX_2_2, pivoting="none")
    assert result.value == pytest.approx((1, -2, 3, -4))
    assert result.table.column("p")[:4] == ["", 1, 3, 3]          # stage 2: row 2 swapped with row 3 (book p. 47)

def test_book_example_2_3_singular_stops():
    result = gaussian_elimination(EX_2_3)
    assert result.stop_reason is StopReason.SINGULAR and result.value is None and result.failed

def test_book_example_4_2_partial_pivoting():
    """Humes 3.4, Example 4.2: p1 = 2, p2 = 3, multipliers 0.815, 0.037 and 0.000798. The book computed with 3 digits:
    the third multiplier, built from entries already rounded twice, is 0.000845 in double."""
    result = gaussian_elimination(EX_4_1, pivoting="partial")
    assert result.value == pytest.approx((1, 1, 1), abs=1e-14)
    assert result.table.column("p")[1:3] == [2, 3]
    final = result.steps[2]["matrix"]
    assert [final[1][0], final[2][0], final[2][1]] == pytest.approx([0.815, 0.037, 0.000845], rel=2e-3)

def test_a_tiny_pivot_without_pivoting():
    """The double version of Example 4.1: a pivot of 1e-17 makes the multiplier 1e17 and wipes out the second row."""
    tiny = system([[1e-17, 1], [1, 1]], [1, 2], (1, 1))
    assert gaussian_elimination(tiny, pivoting="none").value[0] == 0.0
    assert gaussian_elimination(tiny, pivoting="partial").value == pytest.approx((1, 1))

def test_agrees_with_numpy():
    rng = np.random.default_rng(3)
    A, b = rng.uniform(-5, 5, (6, 6)), rng.uniform(-5, 5, 6)
    result = gaussian_elimination(system(A.tolist(), b.tolist()), pivoting="partial")
    assert np.allclose(result.value, np.linalg.solve(A, b), rtol=1e-12, atol=1e-12)

LU_EXAMPLE = system([[4, 2, 3], [4, 3, 1], [2, 5, 1]], [9, 8, 8], (1, 1, 1))

def test_pa_equals_lu_from_the_multipliers():
    """P exchanges rows 2 and 3; L holds the multipliers; Ly = Pb, then Ux = y."""
    result = lu_decomposition(LU_EXAMPLE)
    last = result.steps[-1]
    assert last["L"].tolist() == [[1, 0, 0], [0.5, 1, 0], [1, 0.25, 1]]
    assert last["U"].tolist() == [[4, 2, 3], [0, 4, -0.5], [0, 0, -1.875]]
    assert last["P"] == (1, 3, 2) and result.value == (1, 1, 1)

def test_singular_values_agree_with_numpy():
    rng = np.random.default_rng(7)
    for n in (2, 3, 6, 10):
        A = rng.normal(size=(n, n))
        assert linear_systems.singular_values(A) == pytest.approx(np.linalg.svd(A, compute_uv=False), rel=1e-13)
    assert linear_systems.singular_values(np.eye(3)) == [1.0, 1.0, 1.0]
    assert linear_systems.singular_values(np.array([[3.0, 0.0], [0.0, -4.0]])) == [4.0, 3.0]
    assert linear_systems.singular_values(np.array([[1.0, 1.0], [1.0, 1.0]]))[1] == pytest.approx(0.0, abs=1e-15)   # singular

def test_condition_number_is_the_ratio_of_the_singular_values_and_forms_no_inverse():
    import inspect
    for eps in (1.0, 0.5, 0.01, 1e-4):                                   # the chapter's family: kappa_2 = (2 - eps) / eps
        A = np.array([[1.0, 1.0 - eps], [1.0 - eps, 1.0]])
        assert linear_systems.condition_number(A) == pytest.approx((2 - eps) / eps, rel=1e-9)
    hilbert = np.array([[1 / (i + j + 1) for j in range(4)] for i in range(4)])
    assert linear_systems.condition_number(hilbert) == pytest.approx(np.linalg.cond(hilbert), rel=1e-9)
    assert linear_systems.condition_number(hilbert) == pytest.approx(15513.738739, rel=1e-9)
    source = inspect.getsource(linear_systems)
    assert "def inverse" not in source and "linalg" not in source.split('"""', 2)[2]
    with pytest.raises(ZeroDivisionError):
        linear_systems.condition_number(np.zeros((2, 2)))

def test_the_scaled_residual_is_small_for_a_solution_and_is_not_the_error():
    A, b = np.array([[1.0, 0.99], [0.99, 1.0]]), np.array([1.99, 1.99])
    x = np.array([1.0, 1.0])
    assert linear_systems.scaled_residual(A, x, b) == 0.0
    wrong = np.array([2.0, 0.0])                                         # far from x, yet it nearly satisfies the equations
    eta = linear_systems.scaled_residual(A, wrong, b)
    expected = np.linalg.norm(b - A @ wrong) / (np.linalg.norm(A, 2) * np.linalg.norm(wrong) + np.linalg.norm(b))
    assert eta == pytest.approx(expected, rel=1e-13) and eta < 3e-3
    assert linear_systems.norm(wrong - x) / linear_systems.norm(x) == pytest.approx(1.0)

def test_positive_definite():
    SPD = ((1.0, 0.6, 0.6), (0.6, 1.0, 0.6), (0.6, 0.6, 1.0))
    assert positive_definite(SPD) and positive_definite(SECOND_DIFFERENCE.tolist())
    assert not positive_definite(((5.0, 3.0), (-4.0, 10.0)))          # not symmetric
    assert not positive_definite(((1.0, 2.0), (2.0, 1.0)))            # symmetric, indefinite

SECOND_DIFFERENCE = np.array([[2.0, -1, 0, 0], [-1, 2, -1, 0], [0, -1, 2, -1], [0, 0, -1, 2]])

def test_cholesky_of_the_second_difference_matrix():
    """l_jj = sqrt((j + 1)/j), l_(j+1)j = -sqrt(j/(j + 1)): A = L L^T, and L y = b, L^T x = y give (1, 1, 1, 1)."""
    L = linear_systems.cholesky(SECOND_DIFFERENCE)
    for j in range(1, 5):
        assert L[j - 1, j - 1] == pytest.approx(math.sqrt((j + 1) / j), rel=1e-15)
    for j in range(1, 4):
        assert L[j, j - 1] == pytest.approx(-math.sqrt(j / (j + 1)), rel=1e-15)
    assert np.allclose(np.triu(L, 1), 0) and np.allclose(L @ L.T, SECOND_DIFFERENCE, rtol=0, atol=1e-15)
    assert linear_systems.cholesky_solve(L, np.array([1.0, 0, 0, 1])) == pytest.approx([1, 1, 1, 1], abs=1e-15)

def test_cholesky_agrees_with_numpy():
    rng = np.random.default_rng(5)
    B = rng.uniform(-1, 1, (6, 6))
    A = B @ B.T + 6 * np.eye(6)
    assert np.allclose(linear_systems.cholesky(A), np.linalg.cholesky(A), rtol=1e-13, atol=1e-13)

def test_cholesky_stops_on_an_indefinite_matrix():
    with pytest.raises(ValueError):
        linear_systems.cholesky(np.array([[1.0, 2.0], [2.0, 1.0]]))

def test_cholesky_without_supports_ends_with_a_zero_pivot():
    """Free ends: every row sums to zero, K (1, 1, 1, 1) = 0, and the last pivot is sqrt(1 - 1) = 0 exactly."""
    free = np.array([[1.0, -1, 0, 0], [-1, 2, -1, 0], [0, -1, 2, -1], [0, 0, -1, 1]])
    L = linear_systems.cholesky(free)
    assert L[3, 3] == 0.0 and [L[j, j] for j in range(3)] == [1.0, 1.0, 1.0]

def test_operation_counts():
    """Elimination with its right-hand side = the factorization PA = LU + one pair of triangular solves; Cholesky
    needs about half of the factorization."""
    for n in range(1, 31):
        assert elimination_operations(n) == lu_factor_operations(n) + lu_solve_operations(n)
    assert (lu_factor_operations(3), lu_solve_operations(3)) == (13, 15)
    assert [cholesky_factor_operations(n) for n in (1, 2, 3, 4)] == [1, 5, 14, 30]
    assert cholesky_solve_operations(4) == 32
    assert cholesky_factor_operations(1000) / lu_factor_operations(1000) == pytest.approx(0.5, rel=0.01)

def test_the_cholesky_record():
    result = cholesky_record(system(SECOND_DIFFERENCE.tolist(), [1, 0, 0, 1], (1, 1, 1, 1)))
    assert result.stop_reason is StopReason.COMPLETED and result.value == pytest.approx((1, 1, 1, 1), abs=1e-15)
    assert result.hypotheses[0].holds and result.steps[-1]["names"] == ("L", "Lᵀ")
    assert result.table.column("L")[0] == pytest.approx((math.sqrt(2), 0, 0, 0))

def test_cholesky_record_stops_instead_of_raising():
    free = system([[1, -1, 0, 0], [-1, 2, -1, 0], [0, -1, 2, -1], [0, 0, -1, 1]], [-1, 0, 0, 1])
    assert cholesky_record(free).stop_reason is StopReason.SINGULAR and cholesky_record(free).value is None
    indefinite = system([[1, 2], [2, 1]], [3, 3], (1, 1))
    assert cholesky_record(indefinite).stop_reason is StopReason.NOT_POSITIVE_DEFINITE
    not_symmetric = system([[5, 3], [-4, 10]], [15, 19], (1.5, 2.5))
    assert cholesky_record(not_symmetric).stop_reason is StopReason.NOT_POSITIVE_DEFINITE
