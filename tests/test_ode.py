# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: test_ode.py
# ==============================================================================
import math

import numpy as np
import pytest

from numerical_fundamentals import ode as cores
from numerical_fundamentals.expressions import parse
from numerical_fundamentals.records.ode import euler, heun, runge_kutta4
from numerical_fundamentals.problems import ODEProblem

def ode(F_texts, names, t0, tf, y0, exact=None, eigenvalues=None) -> ODEProblem:
    variables = ("t",) + tuple(names)
    return ODEProblem(tuple(parse(f, variables) for f in F_texts), tuple(names), (float(t0), float(tf)),
                      tuple(map(float, y0)),
                      None if exact is None else tuple(parse(e, ("t",)) for e in exact), eigenvalues)

DECAY = ode(["-t*y"], ["y"], 0, 1, [1], exact=["exp(-t^2/2)"])

def test_book_example_2_1_euler():
    result = euler(DECAY, steps=10)
    assert result.value == pytest.approx(0.62815651, abs=5e-9)
    assert result.table.column("y")[2] == pytest.approx(0.99)                # y_2 = 1 + 0.1 (-0.1 * 1)

def test_book_example_3_1_heun():
    """The book (an HP 9810A calculator) prints 0.606717947; the value is 0.60671794766: within one unit of the last
    printed digit, as if the display chopped it."""
    assert heun(DECAY, steps=10).value == pytest.approx(0.606717947, abs=1e-9)

def test_book_example_3_2_runge_kutta4():
    problem = ode(["-t*y"], ["y"], 0, 0.9, [1])
    assert runge_kutta4(problem, steps=9).value == pytest.approx(0.666976845, abs=5e-10)

@pytest.mark.parametrize("method, order", [(euler, 1), (heun, 2), (runge_kutta4, 4)])
def test_observed_order(method, order):
    errors = [abs(method(DECAY, steps=n).value - math.exp(-0.5)) for n in (20, 40)]
    assert math.log2(errors[0] / errors[1]) == pytest.approx(order, abs=0.15)

def test_a_system_by_runge_kutta4_and_its_errors():
    oscillator = ode(["v", "-u"], ["u", "v"], 0, 2 * math.pi, [1, 0], exact=["cos(t)", "-sin(t)"], eigenvalues=(1j, -1j))
    result = runge_kutta4(oscillator, steps=20)
    u, v = result.value
    assert abs(u - 1) < 1e-3 and abs(v) < 1e-3
    assert len(result.errors) == 21 and result.errors[0] == 0
    assert all(h.holds for h in result.hypotheses)                            # |R(ih)| <= 1 for h = pi/10
    assert result.function_evaluations == 4 * 20

def test_euler_amplifies_an_undamped_oscillation():
    """R(z) = 1 + z and z = +-ih: |R| = sqrt(1 + h^2) > 1, the amplitude grows by that factor at every step."""
    oscillator = ode(["v", "-u"], ["u", "v"], 0, 2 * math.pi, [1, 0], exact=["cos(t)", "-sin(t)"], eigenvalues=(1j, -1j))
    result = euler(oscillator, steps=20)
    u, v = result.value
    h = 2 * math.pi / 20
    assert math.hypot(u, v) == pytest.approx((1 + h * h) ** 10, rel=1e-12)
    assert result.failed and not result.hypotheses[0].holds

def test_the_cores_on_a_plain_right_hand_side():
    solution = cores.euler(lambda t, y: -y, 0.0, [1.0], 0.5, 2)
    assert [t for t, _ in solution] == [0.0, 0.5, 1.0] and solution[-1][1][0] == 0.25
    exponential = cores.runge_kutta4(lambda t, y: y, 0.0, np.array([1.0]), 0.1, 10)
    assert exponential[-1][1][0] == pytest.approx(math.e, abs=3e-6)
