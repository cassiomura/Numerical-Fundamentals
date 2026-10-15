# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                           Title: test_merge.py
# ==============================================================================
"""The wing inside the CAE repository: the package the tests load is this one, the book's cases are where the code looks
for them, and the hooks of this wing touch only its own tests."""
from pathlib import Path

import numerical_fundamentals

ROOT = Path(__file__).resolve().parents[2]

def test_the_package_tested_is_the_one_of_this_repository():
    """The machine may hold an older editable install of the standalone project: the tests must read this copy."""
    assert Path(numerical_fundamentals.__file__).resolve().parent == ROOT / "numerical_fundamentals"

def test_the_book_cases_are_found_beside_the_ansys_ones():
    from numerical_fundamentals.validation.cases import CASES_DIR
    assert Path(CASES_DIR) == ROOT / "benchmarks" / "humes"
    assert len(list(Path(CASES_DIR).glob("*/*/case.toml"))) == 29
    assert len(list(Path(CASES_DIR).glob("*/chapter.toml"))) == 6

def test_the_hooks_of_this_wing_leave_the_other_tests_alone(request):
    """pytest gives every conftest the items of the whole session: the gui marker of this wing goes to its tests only."""
    own = [item for item in request.session.items if ROOT / "tests" / "numerical" in Path(item.path).resolve().parents]
    assert own and all(item.get_closest_marker("numerical_wing") for item in own)
    other = [item for item in request.session.items if Path(item.path).resolve().parent == ROOT / "tests"]
    assert all(item.get_closest_marker("numerical_wing") is None for item in other)   # empty when run alone
