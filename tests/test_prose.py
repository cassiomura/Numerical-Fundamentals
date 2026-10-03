# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: test_prose.py
# ==============================================================================
"""The plain-text notation of the explanations becomes typeset rich text, and nothing else changes."""
from numerical_fundamentals.gui.prose import prose_html

def body(text: str) -> str:
    html = prose_html(text)
    return html[html.index(">") + 1:-len("</p>")]

def test_subscripts_and_superscripts():
    assert body("x_n and x_{n+1}") == "x<sub>n</sub> and x<sub>n+1</sub>"
    assert body("h^(n+1), h^2 and x^{(k)}") == "h<sup>n+1</sup>, h<sup>2</sup> and x<sup>(k)</sup>"
    assert body("[K_T] and f_int(u)") == "[K<sub>T</sub>] and f<sub>int</sub>(u)"

def test_greek_primes_and_symbols():
    assert body("phi'(x-bar) = 0") == "φ′(x̄) = 0"
    assert body("y'' and f'(x) <= 1") == "y″ and f′(x) ≤ 1"
    assert body("the book's table") == "the book's table"            # an apostrophe is not a prime

def test_code_names_keep_their_underscores():
    assert body("legendre_rule(n) gives") == "<code>legendre_rule</code>(n) gives"

def test_plain_words_and_html_are_safe():
    assert body("Gauss-Seidel converges when k < 1") == "Gauss-Seidel converges when k &lt; 1"
