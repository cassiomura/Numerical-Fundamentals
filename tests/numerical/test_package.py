# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: test_package.py
# ==============================================================================
import ast
from pathlib import Path

import numerical_fundamentals

def test_the_application_has_a_version_of_its_own():
    """An application of its own since 2026-10-29: its version lives in numerical_fundamentals/__init__.py."""
    import re
    assert re.fullmatch(r"\d+\.\d+\.\d+", numerical_fundamentals.__version__)

# ------------------------------------------------------------------------------ the architecture, kept by tests
PACKAGE = Path(numerical_fundamentals.__file__).resolve().parent
CORES = ("roots", "linear_systems", "interpolation", "integration", "least_squares", "ode")

def imports_of(path: Path) -> set[str]:
    found = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found |= {node.module} | {f"{node.module}.{alias.name}" for alias in node.names}
    return found

def test_only_the_gui_imports_qt():
    for path in PACKAGE.rglob("*.py"):
        if "gui" not in path.relative_to(PACKAGE).parts:
            assert not any(name.startswith("PySide6") for name in imports_of(path)), path

def test_the_cores_depend_on_nothing_but_each_other():
    """A core is plain numerical code: NumPy as a container, the standard library, and other cores."""
    allowed = {"math", "numpy"} | {f"numerical_fundamentals.{core}" for core in CORES}
    for core in CORES:
        for name in imports_of(PACKAGE / f"{core}.py"):
            assert name in allowed or name.rpartition(".")[0] in allowed, (core, name)

def test_the_laboratories_never_load_the_window():
    """gui -> explorers -> cores, one way: a laboratory computes and draws without knowing who shows it."""
    for path in (PACKAGE / "explorers").rglob("*.py"):
        assert not any(name.startswith("numerical_fundamentals.gui") for name in imports_of(path)), path

def test_no_library_routine_replaces_a_method():
    """No black boxes: outside validation/library.py (the independent check) NumPy is a container. Its linear algebra,
    its polynomials, its interpolation and its quadrature are never called, and SciPy is never imported."""
    routines = {"linalg", "polynomial", "polyfit", "polyval", "poly1d", "vander", "interp", "trapz", "trapezoid", "roots"}
    for path in PACKAGE.rglob("*.py"):
        if path.relative_to(PACKAGE).as_posix() == "validation/library.py":
            continue
        assert not any(name.split(".")[0] == "scipy" for name in imports_of(path)), path
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in ("np", "numpy"):
                assert node.attr not in routines, f"{path}:{node.lineno}: numpy.{node.attr}"

def test_what_the_site_shows_never_loads_the_validation_of_the_cores():
    """Two halves: what the site shows (cores, laboratories, the chapters' data) and what checks the cores (validation/)."""
    for folder in ("gui", "explorers", "i18n"):
        for path in (PACKAGE / folder).rglob("*.py"):
            assert not any("numerical_fundamentals.validation" in name for name in imports_of(path)), path
    for path in PACKAGE.glob("*.py"):
        assert not any("numerical_fundamentals.validation" in name for name in imports_of(path)), path
    for path in (PACKAGE / "validation").rglob("*.py"):
        used = imports_of(path)
        assert not any(name.startswith(("numerical_fundamentals.gui", "numerical_fundamentals.explorers")) for name in used), path
