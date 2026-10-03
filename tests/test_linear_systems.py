# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                        Title: test_linear_systems.py
# ==============================================================================
from fractions import Fraction as F

import numpy as np
import pytest

from numerical_fundamentals.arithmetic import DoubleArithmetic, ExactArithmetic, FloatingPointSystem
from numerical_fundamentals.linear_systems import gaussian_elimination
from numerical_fundamentals.problems import LinearSystemProblem
from numerical_fundamentals.results import StopReason

def system(A, b, exact=None, x0=None) -> LinearSystemProblem:
    return LinearSystemProblem(tuple(tuple(F(str(v)) for v in row) for row in A), tuple(F(str(v)) for v in b), exact, x0)

EX_2_1 = system([[3, -2, 5], [6, -9, 12], [-5, 0, 2]], [20, 51, 1], (1, -1, 3))
EX_2_2 = system([[2, -1, 3, 5], [6, -3, 12, 11], [4, -1, 10, 8], [0, -2, -8, 10]], [-7, 4, 4, -60], (1, -2, 3, -4))
EX_2_3 = system([[3, -2, 5, 1], [-6, 4, -8, 1], [9, -6, 19, 1], [6, -4, -6, 15]], [7, -9, 23, 11])
EX_4_1 = system([[1, 4, 52], [27, 110, -3], [22, 2, 14]], [57, 134, 38], (1, 1, 1))
EX_4_3 = system([[270, 1100, -30], [0.22, 0.02, 0.14], [1000, 4000, 52000]], [1340, 0.38, 57000], (1, 1, 1))

def values(vector) -> list[F]:
    return [v.fraction() for v in vector]

def test_book_example_2_1_with_fractions():
    result = gaussian_elimination(EX_2_1, ExactArithmetic())
    assert values(result.value) == [1, -1, 3]
    assert result.steps[-1]["det"] == -135          # 3 * (-5) * 9: Gauss gives det(A) on the way (book section 9)

def test_book_example_2_2_zero_pivot_swaps_with_the_first_nonzero_row_below():
    result = gaussian_elimination(EX_2_2, ExactArithmetic())
    assert values(result.value) == [1, -2, 3, -4]
    assert result.table.column("p")[:4] == ["", 1, 3, 3]          # stage 2: row 2 swapped with row 3 (book p. 47)

def test_book_example_2_3_singular_stops():
    result = gaussian_elimination(EX_2_3, ExactArithmetic())
    assert result.stop_reason is StopReason.SINGULAR and result.value is None and result.failed

def test_book_example_4_1_three_digits_without_pivoting():
    result = gaussian_elimination(EX_4_1, FloatingPointSystem(digits=3))
    assert values(result.value) == [F("4.5"), 0, F("1.01")]
    after_stage_2 = result.steps[2]["matrix"]
    assert [after_stage_2[2][2].fraction(), after_stage_2[2][3].fraction()] == [-61300, -61800]
    assert [after_stage_2[1][2].fraction(), after_stage_2[1][3].fraction()] == [-1400, -1410]

def test_book_example_4_2_partial_pivoting():
    result = gaussian_elimination(EX_4_1, FloatingPointSystem(digits=3), pivoting="partial")
    assert values(result.value) == [1, F("0.998"), 1]
    assert result.table.column("p")[1:3] == [2, 3]
    final = result.steps[2]["matrix"]
    assert [final[1][0].fraction(), final[2][0].fraction(), final[2][1].fraction()] == [F("0.815"), F("0.037"), F("0.000798")]

def test_book_example_4_3_scaling_defeats_pivoting():
    three = FloatingPointSystem(digits=3)
    assert values(gaussian_elimination(EX_4_3, three, pivoting="partial").value) == [F("4.5"), 0, F("1.01")]
    assert values(gaussian_elimination(EX_4_3, three).value) == [1, F("0.998"), 1]

@pytest.mark.parametrize("n, a_n, d_n, g_n", [(2, 2, 1, 9), (3, 8, 3, 28), (4, 20, 6, 62), (5, 40, 10, 115), (6, 70, 15, 191),
                                              (7, 112, 21, 294), (8, 168, 28, 428), (9, 240, 36, 597), (10, 330, 45, 805),
                                              (20, 2660, 190, 5910)])
def test_operation_counts_are_table_3_1(n, a_n, d_n, g_n):
    """A_n = M_n additions and multiplications to triangularize; D_n = A'_n = M'_n; D'_n = n (book section 3)."""
    A = [[n + 1 if i == j else 1 for j in range(n)] for i in range(n)]
    for pivoting in ("none", "partial"):
        count = gaussian_elimination(system(A, [1] * n), DoubleArithmetic(), pivoting=pivoting).operations
        assert (count.additions, count.multiplications, count.divisions) == (a_n + d_n, a_n + d_n, d_n + n)
        assert count.total == g_n

def test_agrees_with_numpy_in_double():
    rng = np.random.default_rng(3)
    A, b = rng.uniform(-5, 5, (6, 6)), rng.uniform(-5, 5, 6)
    result = gaussian_elimination(system(A.tolist(), b.tolist()), DoubleArithmetic(), pivoting="partial")
    assert np.allclose([float(v) for v in result.value], np.linalg.solve(A, b), rtol=1e-12, atol=1e-12)

LU_EXAMPLE = system([[4, 2, 3], [4, 3, 1], [2, 5, 1]], [9, 8, 8], (1, 1, 1))

def test_pa_equals_lu_from_the_multipliers():
    """P exchanges rows 2 and 3; L holds the multipliers; Ly = Pb, then Ux = y."""
    from numerical_fundamentals.linear_systems import lu_decomposition
    result = lu_decomposition(LU_EXAMPLE, ExactArithmetic())
    last = result.steps[-1]
    assert [[v.fraction() for v in row] for row in last["L"]] == [[1, 0, 0], [F("0.5"), 1, 0], [1, F("0.25"), 1]]
    assert [[v.fraction() for v in row] for row in last["U"]] == [[4, 2, 3], [0, 4, F("-0.5")], [0, 0, F("-1.875")]]
    assert last["P"] == (1, 3, 2) and values(result.value) == [1, 1, 1]
    two_digits = lu_decomposition(LU_EXAMPLE, FloatingPointSystem(digits=2))
    assert two_digits.steps[-1]["U"][2][2].fraction() == F("-1.9")           # -1.875 rounded to 2 digits

EX_5_2 = system([[0.47, 0.27], [0.89, 0.52]], [0.20, 0.37], (1, -1))

def vec(*texts):
    return [F(t) for t in texts]

def test_book_example_5_1_refinement_three_digits():
    """The residual of (1.0, 0.998, 1.0) in double precision (6 digits) is (0.008, 0.22, 0.004); one correction
    reaches the exact solution (book pp. 56-58)."""
    from numerical_fundamentals.linear_systems import iterative_refinement
    result = iterative_refinement(EX_4_1, FloatingPointSystem(digits=3), precision=0.01)
    k, r, c, x, var = result.table.rows[1]
    assert values(r) == vec("0.008", "0.22", "0.004") and values(c) == vec("0", "0.002", "0") and values(x) == [1, 1, 1]
    assert result.stop_reason is StopReason.PRECISION_REACHED

def test_book_table_5_1_two_digits():
    from numerical_fundamentals.linear_systems import iterative_refinement
    result = iterative_refinement(EX_5_2, FloatingPointSystem(digits=2), precision=0.01)
    book = [  # k, r^(k-1), c^(k-1), x^(k), Var^(k)   (pages 60-61)
        (1, ("0.0026", "-0.0038"), ("0.27", "-0.46"), ("0.69", "-0.46"), "1.0"),
        (2, ("-0.0001", "-0.0049"), ("0.15", "-0.25"), ("0.84", "-0.71"), "0.35"),
        (3, ("-0.0031", "-0.0084"), ("0.073", "-0.14"), ("0.91", "-0.85"), "0.16"),
        (4, ("0.0018", "0.0021"), ("0.043", "-0.07"), ("0.95", "-0.92"), "0.076"),
        (5, ("0.0019", "0.0029"), ("0.027", "-0.04"), ("0.98", "-0.96"), "0.042"),
        (6, ("-0.0014", "-0.0030"), ("0.0079", "-0.02"), ("0.99", "-0.98"), "0.02"),
        (7, ("-0.0007", "-0.0015"), ("0.0042", "-0.01"), ("0.99", "-0.99"), "0.01")]
    assert values(result.table.rows[0][3]) == vec("0.42", "0")
    computed = [(k, tuple(map(str, values(r))), tuple(map(str, values(c))), tuple(map(str, values(x))), var.fraction())
                for k, r, c, x, var in result.table.rows[1:]]
    expected = [(k, tuple(str(F(v)) for v in r), tuple(str(F(v)) for v in c), tuple(str(F(v)) for v in x), F(var))
                for k, r, c, x, var in book]
    assert computed == expected
    assert result.stop_reason is StopReason.PRECISION_REACHED

def test_book_example_7_1_inverse_three_digits():
    from numerical_fundamentals.linear_systems import inverse
    A = LinearSystemProblem(((F(2), F(-1), F(-1)), (F(3), F(4), F(-2)), (F(3), F(-2), F(4))))
    result = inverse(A, FloatingPointSystem(digits=3))
    assert [values(row) for row in result.value] == [vec("0.197", "0.1", "0.0997"), vec("-0.298", "0.183", "0.0167"),
                                                     vec("-0.299", "0.0165", "0.183")]
    assert result.table.column("p")[1:3] == [2, 3]

EX_8_1 = system([[4, 1, 1], [-2, 5, 1], [3, 1, 6]], [5, 0, -6.5], (1.5, 1, -2))
EX_8_2 = system([[5, 3], [-4, 10]], [15, 19], (1.5, 2.5))

def rows_of(result):
    return [(k, values(x), None if isinstance(var, str) else var.fraction()) for k, x, var in result.table.rows]

def test_book_table_8_1_three_digits():
    """Book p. 68. The book prints Var(3) = 0.464; |1.51 - 1.58| / 1.51 = 0.0464 (a misprint that does not change the stop)."""
    from numerical_fundamentals.linear_systems import gauss_seidel
    result = gauss_seidel(EX_8_1, FloatingPointSystem(digits=3), precision=0.01, max_iterations=5)
    assert rows_of(result) == [(0, [0, 0, 0], None), (1, vec("1.25", "0.5", "-1.8"), 1), (2, vec("1.58", "0.992", "-2.03"), F("0.496")),
                               (3, vec("1.51", "1.01", "-2.0"), F("0.0464")), (4, vec("1.5", "1.0", "-2.0"), F("0.01"))]
    assert result.stop_reason is StopReason.PRECISION_REACHED and not result.failed

def test_book_table_8_2_four_digits():
    from numerical_fundamentals.linear_systems import gauss_seidel
    result = gauss_seidel(EX_8_2, FloatingPointSystem(digits=4), precision=0.005, max_iterations=10)
    expected = [(1, ("3.0", "3.1"), "1"), (2, ("1.14", "2.356"), "1.632"), (3, ("1.586", "2.534"), "0.2812"),
                (4, ("1.480", "2.492"), "0.07162"), (5, ("1.505", "2.502"), "0.01661"), (6, ("1.499", "2.5"), "0.004003")]
    assert rows_of(result)[1:] == [(k, vec(*x), F(var)) for k, x, var in expected]

def test_proposition_8_1_the_swapped_system_diverges():
    from numerical_fundamentals.linear_systems import gauss_seidel
    swapped = system([[-4, 10], [5, 3]], [19, 15], (1.5, 2.5))
    result = gauss_seidel(swapped, DoubleArithmetic(), precision=1e-6, max_iterations=50)
    assert result.failed and result.stop_reason is StopReason.DIVERGED
    ratio = next(h for h in result.hypotheses if "8.1" in h.description)
    assert not ratio.holds and not ratio.informative                     # necessary and sufficient for order 2

def test_sassenfeld_example_8_3():
    from numerical_fundamentals.linear_systems import sassenfeld
    A = system([[2, 1, -0.2, 0.2], [0.6, 3, -0.6, -0.3], [-0.1, -0.2, 1, 0.2], [0.4, 1.2, 0.8, 4]], [0.4, -7.8, 1, -10])
    result = sassenfeld(A)
    assert [row[1] for row in result.table.rows] == vec("0.7", "0.44", "0.358", "0.2736") and result.value == F("0.7")

def test_example_8_4_fails_sassenfeld_and_converges():
    from numerical_fundamentals.linear_systems import gauss_seidel
    result = gauss_seidel(system([[2, 4], [1, 5]], [14, 11], (13 / 3, 4 / 3)), DoubleArithmetic(), precision=1e-8, max_iterations=100)
    sassenfeld_check = next(h for h in result.hypotheses if "Sassenfeld" in h.description)
    assert not sassenfeld_check.holds and sassenfeld_check.informative
    assert result.stop_reason is StopReason.PRECISION_REACHED and not result.failed

def test_example_8_5_sassenfeld_without_the_row_criterion():
    from numerical_fundamentals.linear_systems import sassenfeld
    result = sassenfeld(system([[10, 1], [6, 2]], [23, 18]))
    assert [row[1] for row in result.table.rows] == [F(1, 10), F(3, 10)]
    rows_check = next(h for h in result.hypotheses if "row criterion" in h.description.lower())
    assert not rows_check.holds

def test_example_8_6_b_variation_tends_to_one_half_without_convergence():
    from numerical_fundamentals.linear_systems import gauss_seidel
    b = system([[1, 1, 1], [2, 2, 2], [2, 1, 1]], [1, 2, 0])
    result = gauss_seidel(b, ExactArithmetic(), precision=0.4, max_iterations=5)
    assert rows_of(result)[1:] == [(1, [1, 0, -2], 1), (2, [3, 0, -6], F(2, 3)), (3, [7, 0, -14], F(4, 7)),
                                   (4, [15, 0, -30], F(8, 15)), (5, [31, 0, -62], F(16, 31))]
    assert result.stop_reason is StopReason.MAX_ITERATIONS

def test_two_by_two_iterates_and_the_bounds():
    """x1 uses x2 of the previous iterate, x2 already uses the new x1 (8.2): from 0, (3, 5/4), not the Jacobi (3, 7/2)."""
    from numerical_fundamentals.linear_systems import gauss_seidel
    result = gauss_seidel(system([[2, 1], [3, 4]], [6, 14], (2, 2)), ExactArithmetic(), precision=1e-6, max_iterations=60)
    assert rows_of(result)[1][1] == [3, F(5, 4)] and rows_of(result)[2][1] == [F(19, 8), F(55, 32)]
    assert result.bounds and all(bound.satisfied for bound in result.bounds)

def test_back_substitution_steps_announce_no_exchange():
    from numerical_fundamentals.linear_systems import inverse
    A = LinearSystemProblem(((F(2), F(-1), F(-1)), (F(3), F(4), F(-2)), (F(3), F(-2), F(4))))
    steps = inverse(A, FloatingPointSystem(digits=3)).steps
    assert all(step["swap"] is None for step in steps if "column" in step)

# ------------------------------------------------------------------------------
# Beyond the book: Jacobi, the condition number, symmetric positive definite matrices
# ------------------------------------------------------------------------------
EX_8_2 = system([[5, 3], [-4, 10]], [15, 19], (1.5, 2.5))
SPD = system([[1, 0.6, 0.6], [0.6, 1, 0.6], [0.6, 0.6, 1]], [2.2, 2.2, 2.2], (1, 1, 1))

def test_jacobi_uses_only_the_previous_iterate():
    from numerical_fundamentals.linear_systems import jacobi
    result = jacobi(EX_8_2, ExactArithmetic(), precision=1e-3)
    first = [v.fraction() for v in result.table.rows[1][1]]
    assert first == [3, F("1.9")]                      # (15 - 3*0)/5, (19 + 4*0)/10: no new value used at once
    assert result.stop_reason is StopReason.PRECISION_REACHED
    assert max(abs(float(v) - e) for v, e in zip(result.value, (1.5, 2.5), strict=True)) < 1e-2

def test_jacobi_needs_about_twice_the_gauss_seidel_iterations_for_order_2():
    """For order 2 both converge iff |a12 a21 / (a11 a22)| < 1; Jacobi's rate is the square root of Gauss-Seidel's."""
    from numerical_fundamentals.linear_systems import gauss_seidel, jacobi
    seidel = len(gauss_seidel(EX_8_2, DoubleArithmetic(), precision=1e-10).table.rows)
    jac = len(jacobi(EX_8_2, DoubleArithmetic(), precision=1e-10).table.rows)
    assert 1.6 * seidel < jac < 2.4 * seidel

def test_jacobi_diverges_on_a_positive_definite_matrix_where_gauss_seidel_converges():
    from numerical_fundamentals.linear_systems import gauss_seidel, jacobi
    assert jacobi(SPD, DoubleArithmetic(), precision=1e-6, max_iterations=40).failed
    seidel = gauss_seidel(SPD, DoubleArithmetic(), precision=1e-10, max_iterations=200)
    assert not seidel.failed and max(abs(float(v) - 1) for v in seidel.value) < 1e-8

def test_jacobi_hypotheses_omit_sassenfeld():
    from numerical_fundamentals.linear_systems import jacobi
    descriptions = " ".join(h.description for h in jacobi(EX_8_2, DoubleArithmetic(), precision=1e-3).hypotheses)
    assert "Sassenfeld" not in descriptions and "Row criterion" in descriptions

def test_positive_definite_hypothesis_for_gauss_seidel():
    from numerical_fundamentals.linear_systems import criteria, positive_definite
    assert positive_definite(SPD.A) and not positive_definite(EX_8_2.A)
    assert not positive_definite(((F(1), F(2)), (F(2), F(1))))         # symmetric, indefinite
    spd_check = next(h for h in criteria(SPD.A) if "positive definite" in h.description)
    assert spd_check.holds and spd_check.informative

def test_condition_number_infinity_norm():
    from numerical_fundamentals.linear_systems import condition_number
    assert condition_number(((F(1), F("0.98")), (F(1), F(1)))) == 200        # ||A|| = 2, ||A^-1|| = 2 / 0.02
    hilbert = tuple(tuple(F(1, i + j + 1) for j in range(4)) for i in range(4))
    assert condition_number(hilbert) == 28375
    assert condition_number(EX_2_3.A) is None                                # singular
