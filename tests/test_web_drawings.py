# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: test_web_drawings.py
# ==============================================================================
"""
The cover's six drawings (web/shell/drawings.js) against the course's own cores. The cover stands before Python has
started, so the page computes these few numbers in JavaScript: here the file itself runs in Node, over the still setting
and the settings a mouse asks for from corner to corner, and the crossing of the lines, Newton's iterates, the line of least squares,
the polynomial, the trapezoids and Euler's steps are compared with linear_systems, roots, least_squares,
interpolation, integration and ode. Where Node is missing the tests are skipped, but never on GitHub Actions.
"""
import json
import math
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from numerical_fundamentals.integration import trapezoidal
from numerical_fundamentals.interpolation import lagrange
from numerical_fundamentals.least_squares import discrete_inner_product, normal_equations
from numerical_fundamentals.linear_systems import gaussian_elimination
from numerical_fundamentals.ode import euler
from numerical_fundamentals.roots import newton_iteration

DRAWINGS = Path(__file__).resolve().parents[1] / "web" / "shell" / "drawings.js"
CLOSE = {"rel": 1e-9, "abs": 1e-9}
# every drawing at rest, then under a pointer over a grid that goes past the box (the panel is larger than it)
RUN = """
const fs = require("node:fs");
globalThis.window = { NF: {} };
(0, eval)(fs.readFileSync(process.argv[1], "utf8"));
const answer = window.NF.drawings.all.map((drawing) => {
  const settings = [drawing.still];
  for (let i = 0; i <= 12; i++) for (let j = 0; j <= 6; j++) {
    settings.push(drawing.held(drawing.plane.from([-60 + 520 * i / 12, -60 + 320 * j / 6]), i / 12));
  }
  return settings.map((setting) => ({ setting, numbers: drawing.compute(setting) }));
});
process.stdout.write(JSON.stringify(answer));
"""

@pytest.fixture(scope="module")
def drawn() -> list:
    """For each drawing, [{setting, numbers}], the still one first."""
    node = shutil.which("node")
    if node is None:
        if os.environ.get("GITHUB_ACTIONS"):
            pytest.fail("Node is missing on GitHub Actions: the cover's drawings were compared with nothing")
        pytest.skip("Node is not installed")
    run = subprocess.run([node, "-e", RUN, str(DRAWINGS)], capture_output=True, encoding="utf-8", timeout=60)
    assert run.returncode == 0, run.stderr
    answer = json.loads(run.stdout)
    assert len(answer) == 6 and all(len(cases) == 92 for cases in answer)
    return answer

def test_the_lines_cross_where_elimination_says(drawn) -> None:
    for case in drawn[0]:
        b, numbers = case["setting"]["b"], case["numbers"]
        x = gaussian_elimination(np.array([[1.0, 0.5], [0.5, 1.0]]), np.array([b, 1.5]))
        x = x[0] if isinstance(x, tuple) else x
        assert numbers["crossing"] == pytest.approx(list(x), **CLOSE)
        for px, py in (numbers["hand"], *numbers["first"]):                      # the line the hand moves, E1
            assert px + 0.5 * py == pytest.approx(b, **CLOSE)
        for px, py in numbers["second"]:                                         # the line that stays, E2
            assert 0.5 * px + py == pytest.approx(1.5, **CLOSE)

def test_newton_goes_from_any_first_guess_to_the_root(drawn) -> None:
    def f(x):
        return x ** 3 - 2 * x - 5
    for case in drawn[1]:
        numbers = case["numbers"]
        iterates = newton_iteration(f, lambda x: 3 * x ** 2 - 2, case["setting"]["start"], 0.0, max_iterations=5)
        assert numbers["iterates"][:len(iterates)] == pytest.approx(iterates, **CLOSE)
        assert numbers["values"] == pytest.approx([f(x) for x in numbers["iterates"]], **CLOSE)
        assert numbers["iterates"][-1] == pytest.approx(2.0945514815423265, abs=5e-3)   # the ring stands on the root

def test_the_line_is_the_one_of_least_squares(drawn) -> None:
    for case in drawn[2]:
        points, numbers = case["setting"]["points"], case["numbers"]
        table = dict(points)
        a, b = normal_equations([lambda x: 1.0, lambda x: x], table.__getitem__, discrete_inner_product(list(table)))
        assert (numbers["a"], numbers["b"]) == pytest.approx((a, b), **CLOSE)
        assert numbers["residuals"] == pytest.approx([y - (a + b * x) for x, y in points], **CLOSE)

def test_the_polynomial_is_lagranges_by_the_five_points(drawn) -> None:
    for case in drawn[3]:
        inner, numbers = case["setting"]["inner"], case["numbers"]
        nodes = [-1.0, -inner, 0.0, inner, 1.0]
        values = [1 / (1 + 25 * x ** 2) for x in nodes]
        assert numbers["nodes"] == nodes and numbers["values"] == pytest.approx(values, **CLOSE)
        assert numbers["curve"][0][0] == -1 and numbers["curve"][-1][0] == 1
        for x, y in numbers["curve"]:
            assert y == pytest.approx(lagrange(nodes, values, x), **CLOSE)

def test_the_trapezoids_are_the_composite_rule(drawn) -> None:
    def f(x):
        return 0.35 + 2.4 * math.exp(-((x - 0.62) ** 2) / 0.07)
    for case in drawn[4]:
        n, numbers = case["setting"]["n"], case["numbers"]
        assert len(numbers["points"]) == n + 1
        assert numbers["area"] == pytest.approx(trapezoidal(f, 0.0, 1.0, n), **CLOSE)
        for i, (x, y) in enumerate(numbers["points"]):
            assert (x, y) == pytest.approx((i / n, f(i / n)), **CLOSE)
    assert {case["setting"]["n"] for case in drawn[4]} == set(range(1, 13))      # the mouse reaches every number, 1 to 12

def test_eulers_steps_are_the_cores(drawn) -> None:
    for case in drawn[5]:
        h, steps = case["setting"]["h"], case["numbers"]["steps"]
        N = len(steps) - 1
        solution, _ = euler(lambda t, y: -2 * y, 0.0, N * h, 1.0, N)
        for (t, y), (t_n, y_n) in zip(steps, solution, strict=True):
            assert (t, y) == pytest.approx((t_n, float(y_n)), **CLOSE)
