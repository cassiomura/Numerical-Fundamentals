# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: expressions.py
# ==============================================================================
"""
Functions typed as text in the cases ("x^2 - 5", "2*x - cos(x)") turned into
expression trees that can be evaluated in any arithmetic and printed as LaTeX.

Evaluating the tree node by node in the chosen arithmetic rounds every
operation of f(x), as the book does when it computes f(x) with t digits.
Only a small whitelist of Python syntax is accepted: numbers, the declared
variables, + - * / ^, unary minus, parentheses, a few functions and the
constants pi and e. Nothing is ever passed to eval().
"""
import ast
import math
from fractions import Fraction

from numerical_fundamentals.arithmetic import DOUBLE, Arithmetic, DoubleArithmetic, Real

class ExpressionError(ValueError):
    """An expression that cannot be read or evaluated, with the reason."""

FUNCTION_NAMES = ("sin", "cos", "tan", "exp", "ln", "log10", "sqrt", "abs", "sinh", "cosh", "tanh")
CONSTANTS = {"pi": math.pi, "e": math.e}
SYMBOLS = {"pi": r"\pi", "theta": r"\theta", "tau": r"\tau", "phi": r"\varphi", "alpha": r"\alpha"}
OPERATORS = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "^"}
PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "neg": 3, "^": 4}
ATOM = 5

_PLAIN = DoubleArithmetic()       # private: Expression.value() never touches the shared DOUBLE count

MAX_POWER = 100                 # x^n with |n| above this would only slow the t-digit arithmetic down
MAX_DECIMAL_EXPONENT = 400      # beyond 1e308 a double overflows anyway

def integer_exponent(node) -> int | None:
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) \
            and type(node.operand.value) is int:
        return -node.operand.value
    return None

def scientific_latex(literal: str) -> str:
    """A number as written, with 1e-3 shown as 10^{-3} and 2.5e3 as 2.5 \\times 10^{3}."""
    mantissa, _, exponent = literal.lower().partition("e")
    if not exponent:
        return literal
    power = f"10^{{{int(exponent)}}}"
    return power if float(mantissa) == 1 else rf"{mantissa} \times {power}"

def wrap(text: str, needed: bool) -> str:
    return rf"\left({text}\right)" if needed else text

class Expression:
    def __init__(self, text: str, variables: tuple[str, ...], tree: ast.AST, literals: dict[int, tuple[Fraction, str]]):
        self.text, self.variables, self.tree, self.literals = text, variables, tree, literals

    def __repr__(self):
        return f"Expression({self.text!r})"

    # -------------------------------------------------------------- evaluation
    def __call__(self, arithmetic: Arithmetic = DOUBLE, **values) -> Real:
        return self.evaluate(self.tree, arithmetic, values)

    def value(self, **values) -> float:
        return float(self(_PLAIN, **values))

    def at(self, arithmetic: Arithmetic, x) -> Real:
        """Value of a one-variable function at x, whatever the variable is called (x, theta, t...)."""
        return self(arithmetic, **{self.variables[0]: x})

    def value_at(self, x) -> float:
        return float(self.at(_PLAIN, x))

    def evaluate(self, node, arithmetic: Arithmetic, values: dict) -> Real:
        if isinstance(node, ast.BinOp):
            symbol = OPERATORS[type(node.op)]
            left = self.evaluate(node.left, arithmetic, values)
            if symbol == "^":
                return left ** integer_exponent(node.right)
            right = self.evaluate(node.right, arithmetic, values)
            if symbol == "+":
                return left + right
            if symbol == "-":
                return left - right
            return left * right if symbol == "*" else left / right
        if isinstance(node, ast.UnaryOp):
            operand = self.evaluate(node.operand, arithmetic, values)
            return -operand if isinstance(node.op, ast.USub) else operand
        if isinstance(node, ast.Constant):
            return arithmetic.number(self.literals[id(node)][0])
        if isinstance(node, ast.Name):
            if node.id in self.variables:
                if node.id not in values:
                    raise ExpressionError(f"'{self.text}': no value given for the variable {node.id}")
                return arithmetic.number(values[node.id])
            return arithmetic.number(CONSTANTS[node.id])
        argument = self.evaluate(node.args[0], arithmetic, values)        # ast.Call (checked at parse time)
        return abs(argument) if node.func.id == "abs" else arithmetic.function(node.func.id, argument)

    # ------------------------------------------------------------------- LaTeX
    def latex(self) -> str:
        return self.to_latex(self.tree)[0]

    def to_latex(self, node) -> tuple[str, int]:
        """(text, precedence level of its outermost operator) of a node."""
        if isinstance(node, ast.BinOp):
            symbol = OPERATORS[type(node.op)]
            left, left_level = self.to_latex(node.left)
            if symbol == "^":
                base = wrap(left, left_level < ATOM or left.startswith((r"\frac", "10^")) or r"\times" in left)
                return f"{base}^{{{integer_exponent(node.right)}}}", PRECEDENCE["^"]
            right, right_level = self.to_latex(node.right)
            if symbol == "/":
                return rf"\frac{{{left}}}{{{right}}}", ATOM
            level = PRECEDENCE[symbol]
            if symbol in "+-":
                # (a + b) + c needs no parentheses; a + (b + c) keeps them: they show the order of the operations
                return f"{wrap(left, left_level < level)} {symbol} {wrap(right, right_level <= level)}", level
            left_text, right_text = wrap(left, left_level < level), wrap(right, right_level < level)
            # 2x and 2x^{2}: a number followed by a variable or a power of one; a \cdot b otherwise
            implicit = left_text[-1].isdigit() and right_text[0].isalpha() and right_level >= PRECEDENCE["^"]
            return left_text + ("" if implicit else r" \cdot ") + right_text, level
        if isinstance(node, ast.UnaryOp):
            operand, level = self.to_latex(node.operand)
            sign = "-" if isinstance(node.op, ast.USub) else "+"
            return sign + wrap(operand, level < PRECEDENCE["neg"]), PRECEDENCE["neg"]
        if isinstance(node, ast.Constant):
            return scientific_latex(self.literals[id(node)][1]), ATOM
        if isinstance(node, ast.Name):
            return SYMBOLS.get(node.id, node.id), ATOM
        name, argument = node.func.id, self.to_latex(node.args[0])[0]
        if name == "exp":
            return f"e^{{{argument}}}", PRECEDENCE["^"]
        if name == "sqrt":
            return rf"\sqrt{{{argument}}}", ATOM
        if name == "abs":
            return rf"\left|{argument}\right|", ATOM
        command = {"log10": r"\log_{10}", "ln": r"\ln"}.get(name, "\\" + name)
        return rf"{command}\left({argument}\right)", ATOM

def parse(text: str, variables: tuple[str, ...] = ("x",)) -> Expression:
    try:
        return _parse(text, variables)
    except (RecursionError, MemoryError):          # ast and check() recurse once per nesting level
        raise ExpressionError(f"'{text[:40]}...': the expression is too deeply nested") from None

def _parse(text: str, variables: tuple[str, ...]) -> Expression:
    source = text.replace("^", "**")
    try:
        tree = ast.parse(source, mode="eval").body
    except SyntaxError as error:
        raise ExpressionError(f"Cannot read '{text}': {error.msg}") from None
    literals: dict[int, tuple[Fraction, str]] = {}

    def check(node) -> None:
        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            if isinstance(node.op, ast.Pow):
                power = integer_exponent(node.right)
                if power is None:
                    raise ExpressionError(f"'{text}': only integer powers written as a number are allowed, such as x^2 or "
                                          "x^-1 (use sqrt, or exp and ln)")
                if abs(power) > MAX_POWER:      # each power is a chain of rounded products: keep it short
                    raise ExpressionError(f"'{text}': the power {power} is too high (at most {MAX_POWER} in absolute value)")
            check(node.left)
            if not isinstance(node.op, ast.Pow):
                check(node.right)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            check(node.operand)
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
            segment = ast.get_source_segment(source, node)
            mantissa, _, exponent = segment.lower().partition("e")
            if exponent and abs(int(exponent)) > MAX_DECIMAL_EXPONENT:   # Fraction("1e999999999") never finishes
                raise ExpressionError(f"'{text}': the number {segment} is too large or too small to read")
            literals[id(node)] = (Fraction(segment), segment)
        elif isinstance(node, ast.Name):
            if node.id not in variables and node.id not in CONSTANTS:
                raise ExpressionError(f"'{text}': unknown name {node.id} (variables: {', '.join(variables) or 'none'})")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTION_NAMES \
                and len(node.args) == 1 and not node.keywords:
            check(node.args[0])
        else:
            raise ExpressionError(f"'{text}': {type(node).__name__} is not allowed in an expression")

    check(tree)
    return Expression(text, tuple(variables), tree, literals)
