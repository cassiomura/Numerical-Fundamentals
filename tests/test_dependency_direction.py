# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                     Title: test_dependency_direction.py
# ==============================================================================
"""
The dependency goes one way (user's decision, 2026-10-29): CAE Fundamentals, another repository, uses this one; this
one never names it, and fundamentals_ui, the look both share, uses nothing of the application.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAE = ("cae_fundamentals", "cae_lab")

def imports(package: str) -> set[tuple[str, str]]:
    """(file, module) of every import in the package, those inside functions included."""
    found = set()
    for path in (ROOT / package).rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names = [node.module]
            else:
                continue
            found |= {(path.relative_to(ROOT).as_posix(), name) for name in names}
    return found

def test_the_shared_look_uses_nothing_of_the_application() -> None:
    assert not [(path, name) for path, name in imports("fundamentals_ui")
                if name.split(".")[0] in (*CAE, "numerical_fundamentals")]

def test_the_application_never_names_cae_fundamentals() -> None:
    assert not [(path, name) for path, name in imports("numerical_fundamentals") if name.split(".")[0] in CAE]
