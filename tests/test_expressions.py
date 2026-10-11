# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_expressions.py
# ==============================================================================
import math

import pytest

from numerical_fundamentals.validation.expressions import ExpressionError, parse

def test_double_value():
    assert parse("x^2 - 5").value(x=3) == 4.0
    assert parse("2*x - cos(x)").value(x=0.5) == pytest.approx(1 - math.cos(0.5))

def test_order_of_operations_follows_the_parentheses():
    assert parse("(0.1 + 0.2) + 0.3", variables=()).value() == (0.1 + 0.2) + 0.3
    assert parse("0.1 + (0.2 + 0.3)", variables=()).value() == 0.1 + (0.2 + 0.3)

def test_constants_and_functions():
    assert parse("sqrt(5)", variables=()).value() == pytest.approx(math.sqrt(5))
    assert parse("ln(e) + log10(100) + abs(-2)", variables=()).value() == pytest.approx(5)
    assert parse("theta - sin(theta)*cos(theta) - pi/4", variables=("theta",)).value(theta=0) == pytest.approx(-math.pi / 4)

@pytest.mark.parametrize("text", ["__import__('os')", "x.real", "open(x)", "x^0.5", "x^y", "sin(x, x)", "lambda: 1",
                                  "[x]", "x if x else 1", "sin(x=1)", "2 < x", "True"])
def test_forbidden_content_is_refused(text):
    with pytest.raises(ExpressionError):
        parse(text, variables=("x",))

def test_unknown_variable_and_missing_value():
    with pytest.raises(ExpressionError, match="y"):
        parse("x + y")
    with pytest.raises(ExpressionError, match="x"):
        parse("x + 1").value()

def test_one_variable_functions_whatever_the_name():
    g = parse("theta - sin(theta)*cos(theta)", variables=("theta",))
    assert g.value_at(0.0) == 0.0
    assert g.value_at(1.0) == pytest.approx(1 - math.sin(1) * math.cos(1))

@pytest.mark.parametrize("text, latex", [
    ("x^2 - 5", "x^{2} - 5"),
    ("(4.26 + 9.24) + 5.04", "4.26 + 9.24 + 5.04"),
    ("4.26 + (9.24 + 5.04)", r"4.26 + \left(9.24 + 5.04\right)"),
    ("2.08/(x + 0.96)", r"\frac{2.08}{x + 0.96}"),
    ("2*x - cos(x)", r"2x - \cos\left(x\right)"),
    ("exp(-x) - 2*x^2 - 0.5", r"e^{-x} - 2x^{2} - 0.5"),
    ("sqrt(2.08 - 0.96*x)", r"\sqrt{2.08 - 0.96x}"),
    ("2*3", r"2 \cdot 3"),
    ("-(x + 1)", r"-\left(x + 1\right)"),
])
def test_latex(text, latex):
    assert parse(text, variables=("x",)).latex() == latex

def test_every_latex_renders_with_mathtext():
    from matplotlib.mathtext import MathTextParser
    parser = MathTextParser("agg")
    for text in ("x^2 - 5", "2.08/(x + 0.96)", "theta - sin(theta)*cos(theta) - pi/4", "ln(x)*x - 3.2", "abs(x)"):
        parser.parse("$" + parse(text, variables=("x", "theta")).latex() + "$")

@pytest.mark.parametrize("text, message", [
    ("x^1000000000", "at most 100"),        # almost certainly a typing mistake
    ("1e999999999", "too large"),           # would build a number with a billion digits
    ("2^3^2", "integer"),                   # a power of a power: the message must still be readable
])
def test_expressions_that_would_hang_are_refused(text, message):
    with pytest.raises(ExpressionError, match=message):
        parse(text)

def test_latex_of_scientific_numbers_and_powers_of_fractions():
    assert parse("1e-3*x").latex() == r"10^{-3} \cdot x"
    assert parse("2.5e3*x").latex() == r"2.5 \times 10^{3} \cdot x"
    assert parse("(x/2)^2").latex() == r"\left(\frac{x}{2}\right)^{2}"
