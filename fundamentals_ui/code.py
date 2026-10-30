# ==============================================================================
#                        CASSIO MURAKAMI - FEM SOLVER
#                          Project: Fundamentals UI
#                              Title: code.py
# ==============================================================================
"""
Python source as both applications show it: the colours of VS Code's Dark+ theme (CODE_COLORS), the coloured tokens
of a source (python_tokens) and the QSyntaxHighlighter that paints them (PythonHighlighter). Shared since 2026-10-30:
CAE Fundamentals' code sheet and Numerical Fundamentals' code panel read the same colours and the same tokens.
"""
from PySide6.QtGui import QColor, QSyntaxHighlighter, QTextCharFormat

CODE_COLORS = {"background": "#1E1E1E", "default": "#D4D4D4", "keyword": "#569CD6", "control": "#C586C0",
               "function": "#DCDCAA", "class": "#4EC9B0", "variable": "#9CDCFE", "number": "#B5CEA8",
               "string": "#CE9178", "comment": "#6A9955", "line": "#2a3a40"}   # VS Code's Dark+ (Pylance's semantic colours)

# The token kinds of VS Code's Dark+ theme with Pylance's semantic colours: def, lambda, None and the logical operators
# are "keyword"; the words that change the flow are "control"; names are a function (defined, called or built in), a
# class or module, or a variable.
KEYWORDS = {"def", "lambda", "None", "True", "False", "and", "or", "not", "is", "class", "global", "nonlocal"}
CONTROL = {"for", "in", "if", "elif", "else", "while", "return", "break", "continue", "raise", "try", "except", "finally",
           "with", "as", "import", "from", "pass", "yield"}
MODULES = {"np", "numpy", "math"}

def python_tokens(source: str) -> list[tuple[int, int, int, str]]:
    """(line, column, length, kind) of each coloured token of the source, lines 0-based; operators are left plain."""
    import builtins
    import io
    import keyword
    import tokenize

    tokens = [t for t in tokenize.generate_tokens(io.StringIO(source).readline)
              if t.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER)]
    result = []
    lines = source.splitlines()
    for index, token in enumerate(tokens):
        previous = tokens[index - 1].string if index > 0 else ""
        following = tokens[index + 1].string if index + 1 < len(tokens) else ""
        if token.type == tokenize.NAME:
            name = token.string
            built_in = getattr(builtins, name, None) if previous not in (".", "def") else None
            if name in CONTROL:
                kind = "control"
            elif name in KEYWORDS or keyword.iskeyword(name):
                kind = "keyword"
            elif isinstance(built_in, type):
                kind = "class"                       # range, zip, float are classes; abs, max are functions
            elif built_in is not None and following == "(":
                kind = "function"
            elif name in MODULES or name.endswith("Error") or previous in ("raise", "except"):
                kind = "class"
            elif previous == "def" or following == "(":
                kind = "function"
            else:
                kind = "variable"
        elif token.type == tokenize.NUMBER:
            kind = "number"
        elif token.type == tokenize.STRING:
            kind = "string"
        elif token.type == tokenize.COMMENT:
            kind = "comment"
        else:
            continue
        (line, column), (end_line, end_column) = token.start, token.end
        for row in range(line, end_line + 1):
            start = column if row == line else 0
            end = end_column if row == end_line else len(lines[row - 1])
            result.append((row - 1, start, end - start, kind))
    return result

class PythonHighlighter(QSyntaxHighlighter):
    """The colours of VS Code's Dark+ theme on the code of a method (tokens from python_tokens)."""

    def __init__(self, document, source: str):
        super().__init__(document)
        self.formats = {}
        for kind, color in CODE_COLORS.items():
            text_format = QTextCharFormat()
            text_format.setForeground(QColor(color))
            self.formats[kind] = text_format
        self.tokens: dict[int, list] = {}
        for line, column, length, kind in python_tokens(source):
            self.tokens.setdefault(line, []).append((column, length, kind))
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        for column, length, kind in self.tokens.get(self.currentBlock().blockNumber(), ()):
            self.setFormat(column, length, self.formats[kind])
