# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_library.py
# ==============================================================================
import pytest

from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.validation.cases import load_cases
from numerical_fundamentals.validation.library import SAME, library_check

ALL_CASES = [case for chapter in CHAPTERS for case in load_cases(chapter)]
CHECKED = [case for case in ALL_CASES if library_check(case) is not None]

def test_most_cases_have_a_library_counterpart():
    assert len(CHECKED) >= 0.75 * len(ALL_CASES)
    assert {case.chapter for case in CHECKED} >= {2, 3, 4, 5, 6, 7}

@pytest.mark.parametrize("case", CHECKED, ids=[c.name for c in CHECKED])
def test_our_algorithm_agrees_with_the_library(case):
    """The validation of every method: in IEEE double, ours and the library's must agree to rounding (same algorithm)
    or differ by our method's own error, which the check states (a reference solution)."""
    check = library_check(case)
    assert check.function and check.explanation
    if check.kind == SAME:
        assert check.difference <= max(1e-9 * max(1.0, check.scale), check.allowance), (check.difference, check.allowance)
    else:
        assert check.difference == pytest.approx(check.expected_difference, rel=0.05, abs=1e-15)

def test_euler_against_a_reference_solution_measures_its_own_error():
    case = next(c for c in ALL_CASES if c.name == "Euler_decay")
    check = library_check(case)
    assert check.kind != SAME and check.function.startswith("scipy.integrate.solve_ivp")
    assert 0.02 < check.difference < 0.023                      # Euler's error at t = 1 with h = 0.1

def test_gauss_legendre_points_agree_with_numpy():
    case = next(c for c in ALL_CASES if c.name == "Gauss_four_points_exp")
    check = library_check(case)
    assert check.function.startswith("numpy.polynomial.legendre.leggauss") and check.difference < 1e-14

def test_library_linear_solve_and_the_allowance_of_an_ill_conditioned_matrix():
    import numpy as np

    from numerical_fundamentals.validation.library import linear_solve
    H = np.array([[1 / (i + j + 1) for j in range(8)] for i in range(8)])
    assert linear_solve(H, H @ np.ones(8)) == pytest.approx(np.ones(8), abs=1e-5)

def test_a_method_that_stopped_has_nothing_to_compare():
    case = next(c for c in ALL_CASES if c.name == "Cholesky_free_ends")
    assert library_check(case) is None

def test_the_ill_conditioned_case_states_its_allowance():
    from numerical_fundamentals.validation.library import describe
    case = next(c for c in ALL_CASES if c.name == "Hilbert_eight")
    check = library_check(case)
    assert check.allowance > 1e-9 and check.difference <= check.allowance
    assert "n κ u" in dict(describe(check))["Ours − library"]

