# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: test_ode.py
# ==============================================================================
import math

import numpy as np
import pytest

from numerical_fundamentals import ode as cores
from numerical_fundamentals.validation.expressions import parse
from numerical_fundamentals.validation.records.ode import euler, heun, runge_kutta4
from numerical_fundamentals.validation.problems import ODEProblem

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
    solution, stages = cores.euler(lambda t, y: -y, 0.0, 1.0, [1.0], 2)
    assert [t for t, _ in solution] == [0.0, 0.5, 1.0] and solution[-1][1][0] == 0.25
    assert [len(step) for step in stages] == [1, 1] and stages[1][0][1][0] == 0.5 and stages[1][0][2][0] == -0.5
    exponential, stages = cores.runge_kutta4(lambda t, y: y, 0.0, 1.0, np.array([1.0]), 10)
    assert exponential[-1][1][0] == pytest.approx(math.e, abs=3e-6) and [len(step) for step in stages] == [4] * 10

def test_the_instants_are_not_a_sum_of_rounded_steps():
    """t_n = t0 + n (tF - t0)/N: the mesh ends exactly at tF, whatever the rounding of h (4/6 is not a double)."""
    for N in (3, 6, 7, 160):
        solution, _stages = cores.euler(lambda t, y: -y, 0.0, 4.0, [1.0], N)
        assert [t for t, _ in solution] == [4.0 * n / N for n in range(N + 1)] and solution[-1][0] == 4.0

def test_a_step_returns_the_stages_it_evaluated():
    """Each stage is (instant, state, slope) with slope = F(instant, state): slopes, not increments. The state of k4 is a
    prediction of the end of the step, different from y_(n+1)."""
    def F(t, y):
        return -t * y
    y, t, h = np.array([0.8]), 0.3, 0.2
    y_next, stages = cores.runge_kutta4_step(F, t, y, h)
    assert [stage[0] for stage in stages] == [t, t + h / 2, t + h / 2, t + h]
    assert all(k[0] == F(instant, state)[0] for instant, state, k in stages)
    (_, _, k1), (_, y2, k2), (_, y3, k3), (_, y4, k4) = stages
    assert y2[0] == (y + h / 2 * k1)[0] and y3[0] == (y + h / 2 * k2)[0] and y4[0] == (y + h * k3)[0]
    assert y2[0] != y3[0]                                                    # the same instant, two different states
    assert y_next[0] == (y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4))[0] and y_next[0] != y4[0]
    y_heun, two = cores.heun_step(F, t, y, h)
    assert len(two) == 2 and two[1][1][0] == (y + h * two[0][2])[0] and y_heun[0] == (y + h / 2 * (two[0][2] + two[1][2]))[0]
    y_euler, one = cores.euler_step(F, t, y, h)
    assert len(one) == 1 and y_euler[0] == (y + h * F(t, y))[0]

def test_a_vector_state_marches_component_by_component():
    def F(t, y):
        return np.array([y[1], -y[0]])
    solution, stages = cores.runge_kutta4(F, 0.0, 2 * math.pi, [1.0, 0.0], 40)
    u, v = solution[-1][1]
    assert abs(u - 1) < 1e-4 and abs(v) < 1e-4 and stages[0][0][1].shape == (2,)

@pytest.mark.parametrize("step, factor, stages", [(cores.euler_step, cores.euler_amplification, 1), (cores.heun_step, cores.heun_amplification, 2),
                                                  (cores.runge_kutta4_step, cores.runge_kutta4_amplification, 4)])
def test_the_amplification_factor_is_what_a_step_does_to_the_test_equation(step, factor, stages):
    """On y' = lambda y a step multiplies y by R(h lambda): the integrator and the formula agree to rounding."""
    for rate, h in ((-1.0, 0.5), (-4.0, 2 / 3), (-4.0, 1.0), (0.7, 0.3)):
        y_next, evaluated = step(lambda t, y, rate=rate: rate * y, 0.0, np.array([1.0]), h)
        assert y_next[0] == pytest.approx(factor(rate * h), rel=1e-14, abs=1e-15) and len(evaluated) == stages

def test_the_implicit_euler_step_solves_its_equation_by_newton():
    """Linear: y_(n+1) = y_n/(1 + lambda h), for any h. Nonlinear (y' = -y^3): the residual of the step's equation vanishes."""
    for rate, h in ((1.0, 0.5), (4.0, 1.0), (50.0, 2.0)):
        y_next, _stage = cores.implicit_euler_step(lambda t, y, rate=rate: -rate * y, lambda t, y, rate=rate: -rate, 0.0,
                                                   np.array([1.0]), h)
        assert y_next[0] == pytest.approx(1 / (1 + rate * h), rel=1e-14)
        assert cores.implicit_euler_amplification(-rate * h) == pytest.approx(1 / (1 + rate * h), rel=1e-15)
    y, h = np.array([2.0]), 0.4
    y_next, stage = cores.implicit_euler_step(lambda t, y: -y ** 3, lambda t, y: -3 * y ** 2, 0.0, y, h)
    assert y_next[0] - y[0] + h * y_next[0] ** 3 == pytest.approx(0, abs=1e-12) and 0 < y_next[0] < y[0]
    assert stage[0][0] == h and stage[0][2][0] == -y_next[0] ** 3                 # the slope at the end of the step
    solution, _stages = cores.implicit_euler(lambda t, y: -4.0 * y, lambda t, y: -4.0, 0.0, 4.0, [1.0], 4)
    assert [float(v[0]) for _, v in solution] == pytest.approx([5.0 ** -n for n in range(5)], rel=1e-13)
