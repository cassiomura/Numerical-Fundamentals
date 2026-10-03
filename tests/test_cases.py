# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: test_cases.py
# ==============================================================================
from pathlib import Path

import pytest

from numerical_fundamentals.cases import CHAPTERS, CaseError, load_cases, number, read_case
from numerical_fundamentals.problems import ExpressionProblem, LinearSystemProblem, NonlinearSystemProblem, RootProblem

def test_every_case_of_the_built_chapters_loads():
    for chapter in (1, 2, 3, 4, 5, 6, 7):
        cases = load_cases(chapter)
        assert cases, f"no cases in chapter {chapter}"
        assert [c.order for c in cases] == sorted(c.order for c in cases)
        assert len({c.name for c in cases}) == len(cases)

def test_problem_kinds():
    assert all(isinstance(c.problem, ExpressionProblem) for c in load_cases(1) if c.method == "evaluate_stepwise")
    assert all(isinstance(c.problem, (RootProblem, NonlinearSystemProblem)) for c in load_cases(2))
    assert all(isinstance(c.problem, LinearSystemProblem) for c in load_cases(3))
    assert set(CHAPTERS) == {1, 2, 3, 4, 5, 6, 7}

def test_numbers_may_be_written_as_expressions():
    assert number("pi/4") == pytest.approx(0.7853981633974483)
    assert number(2) == 2.0

GOOD = '''
order = 1
title = "t"
[problem]
kind = "root"
f = "x^2 - 5"
interval = [2, 3]
[method]
name = "bisection"
precision = 0.01
[note]
kind = "verified"
summary = "s"
'''

def write(tmp_path: Path, text: str) -> Path:
    folder = tmp_path / "Case_A"
    folder.mkdir(exist_ok=True)
    (folder / "case.toml").write_text(text, encoding="utf-8")
    return folder / "case.toml"

def test_a_good_file(tmp_path):
    case = read_case(write(tmp_path, GOOD), chapter=2)
    assert case.name == "Case_A" and case.parameters == {"precision": 0.01} and case.arithmetic is None

@pytest.mark.parametrize("change, message", [
    (("order = 1", "ordr = 1"), "ordr"),                                  # unknown key
    (('name = "bisection"', 'name = "bisect"'), "bisect"),                # unknown method
    (('kind = "root"', 'kind = "expression"'), "expression"),             # method / problem mismatch
    (("precision = 0.01", "precison = 0.01"), "precison"),                # unknown parameter
    (('kind = "verified"', 'kind = "ok"'), "ok"),                         # unknown note kind
    (('f = "x^2 - 5"', 'f = "x^0.5"'), "integer powers"),                 # bad expression
    (("[note]", '[answer_key]\ncolumns = ["a", "x"]\nrows = [[0, 2.5], [1]]\n[note]'), "row 2 has 1 value"),  # short key row
    (("interval = [2, 3]", 'interval = [2, 3]\nexact = "1/0"'), "ZeroDivisionError"),      # a value that cannot be computed
    (('f = "x^2 - 5"', 'f = "' + "-" * 3000 + 'x"'), "too deeply nested"),             # an expression too deep to read
    (("interval = [2, 3]\n", ""), "interval"),                                           # bisection without its interval
    (("precision = 0.01\n", ""), "precision"),                                           # a required parameter missing
    (('name = "bisection"', 'name = "newton"'), "df"),                                   # newton without f'
    (("[note]", '[arithmetic]\nrounding = "chop"\n[note]'), "digits"),                   # t-digit arithmetic without t
    (("[note]", "[arithmetic]\ndigits = 0\n[note]"), "digits"),                          # t < 1
    (("precision = 0.01", "precision = 0"), "positive"),                                 # a precision that never stops
])
def test_typos_are_refused_with_the_path(tmp_path, change, message):
    path = write(tmp_path, GOOD.replace(*change))
    with pytest.raises(CaseError) as error:
        read_case(path, chapter=2)
    assert str(path) in str(error.value) and message in str(error.value)

def test_a_problem_that_is_not_a_table_is_refused(tmp_path):
    path = write(tmp_path, GOOD.replace('[problem]\nkind = "root"\nf = "x^2 - 5"\ninterval = [2, 3]\n', 'problem = "root"\n'))
    with pytest.raises(CaseError, match="problem"):
        read_case(path, chapter=2)

def test_load_cases_can_collect_errors(tmp_path):
    folder = tmp_path / "ch2_roots"
    (folder / "Bad").mkdir(parents=True)
    (folder / "Bad" / "case.toml").write_text("order = ", encoding="utf-8")
    errors = []
    assert load_cases(2, root=tmp_path, errors=errors) == []
    assert len(errors) == 1

def test_exact_arithmetic_takes_no_digits(tmp_path):
    exact = GOOD.replace("[note]", "[arithmetic]\nexact = true\n[note]")
    assert read_case(write(tmp_path, exact), chapter=2).arithmetic == {"exact": True}
    with pytest.raises(CaseError, match="exact"):
        read_case(write(tmp_path, GOOD.replace("[note]", "[arithmetic]\nexact = true\ndigits = 3\n[note]")), chapter=2)

def test_notes_name_only_existing_cases():
    """A note may point to another case by its folder name; after pruning, that case must still exist."""
    import re
    from pathlib import Path

    from numerical_fundamentals.cases import CASES_DIR
    names = {p.parent.name for p in Path(CASES_DIR).glob("*/*/case.toml")}
    for path in Path(CASES_DIR).glob("*/*/case.toml"):
        for name in re.findall(r"\b([A-Z][a-z]+(?:_[A-Za-z0-9]+)+)\b", path.read_text(encoding="utf-8")):
            assert name in names, f"{path.parent.name} names {name}"
