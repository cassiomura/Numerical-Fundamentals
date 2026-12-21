# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                              Title: prose.py
# ==============================================================================
"""
The explanations as a reader expects them: the plain-text notation written in the
data (x_n, x_{n+1}, h^(n+1), K_T, phi, f', x-bar) becomes subscripts,
superscripts, primes and Greek letters, a function of the code (legendre_rule(n)) is set as code, and the
paragraph gets the line height of a book. Rich text (HTML) for the page; no Qt here.
"""
import html
import re

LINE_HEIGHT = 135            # percent: a book's leading, not a dialog's
GREEK = {"phi": "φ", "kappa": "κ", "lambda": "λ", "epsilon": "ε", "delta": "δ", "omega": "ω", "rho": "ρ", "xi": "ξ"}

SYMBOLS = {"x-bar": "x̄", "->": "→", "<=": "≤", ">=": "≥"}
CODE_NAME = re.compile(r"\b([a-z]{2,}(?:_[a-z0-9]+)+)\(")                  # legendre_rule( : a function of the code
PRIME = re.compile(r"(?<![A-Za-z])([A-Za-zα-ωΑ-Ω])('{1,2})(?=[\s(),;.:=/]|$)")  # f', y'' (never the apostrophe of book's)
BRACED = re.compile(r"(?<![A-Za-z])([A-Za-zα-ωΑ-Ω\]\)])([_^])\{([^{}]+)\}")   # x_{n+1}, x^{(k)}
PARENTHESIZED_POWER = re.compile(r"(?<![A-Za-z])([A-Za-zα-ωΑ-Ω\]\)])\^\(([^()]+)\)")  # h^(n+1)
SIMPLE = re.compile(r"(?<![A-Za-z])([A-Za-zα-ωΑ-Ω\]\)])([_^])([A-Za-z0-9\u00C0-\u00FF]+)")     # x_n, K_T, f_int, h^2; an
                                                                             # accented word of another language too
GREEK_WORD = re.compile(r"\b(" + "|".join(GREEK) + r")\b")

def prose_html(text: str) -> str:
    """One paragraph of an explanation as rich text."""
    for plain, symbol in SYMBOLS.items():
        text = text.replace(plain, symbol)
    text = GREEK_WORD.sub(lambda m: GREEK[m.group(1)], text)
    text = PRIME.sub(lambda m: m.group(1) + ("″" if len(m.group(2)) == 2 else "′"), text)
    body = html.escape(text, quote=False)
    body = CODE_NAME.sub(lambda m: f"<code>{m.group(1)}</code>(", body)
    body = BRACED.sub(lambda m: m.group(1) + _script(m.group(2), m.group(3)), body)
    body = PARENTHESIZED_POWER.sub(lambda m: m.group(1) + _script("^", m.group(2)), body)
    body = _outside_code(body, lambda part: SIMPLE.sub(lambda m: m.group(1) + _script(m.group(2), m.group(3)), part))
    return f'<p style="line-height:{LINE_HEIGHT}%; margin:0;">{body}</p>'

def _script(mark: str, content: str) -> str:
    tag = "sub" if mark == "_" else "sup"
    return f"<{tag}>{content}</{tag}>"

def _outside_code(body: str, change) -> str:
    """Apply change to the text between <code> spans only (snake_case names keep their underscores)."""
    parts = re.split(r"(<code>.*?</code>)", body)
    return "".join(part if part.startswith("<code>") else change(part) for part in parts)
