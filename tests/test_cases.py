# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: test_cases.py
# ==============================================================================
from pathlib import Path

import pytest

from numerical_fundamentals.chapters import CHAPTERS
from numerical_fundamentals.validation.cases import CaseError, load_cases, load_topics, number, read_case
from numerical_fundamentals.validation.problems import LinearSystemProblem, NonlinearSystemProblem, RootProblem

def test_every_case_of_the_built_chapters_loads():
    for chapter in CHAPTERS:
        cases = load_cases(chapter)
        assert cases, f"no cases in chapter {chapter}"
        assert [c.order for c in cases] == sorted(c.order for c in cases)
        assert len({c.name for c in cases}) == len(cases)

def test_problem_kinds():
    assert all(isinstance(c.problem, (RootProblem, NonlinearSystemProblem)) for c in load_cases(2))
    assert all(isinstance(c.problem, LinearSystemProblem) for c in load_cases(3))
    assert set(CHAPTERS) == {2, 3, 4, 5, 6, 7}

def test_floating_point_is_not_in_the_app():
    """The user removed the floating point appendix (2026-10-03): no folder, no method, no problem kind."""
    from numerical_fundamentals.validation.cases import CASES_DIR, METHOD_PROBLEMS, PROBLEM_KEYS
    assert not (CASES_DIR / "ch1_floating_point").exists()
    assert not {"represent_in_base", "exponential_series"} & set(METHOD_PROBLEMS)
    assert not {"representation", "series"} & set(PROBLEM_KEYS)

def test_numbers_may_be_written_as_expressions():
    assert number("pi/4") == pytest.approx(0.7853981633974483)
    assert number(2) == 2.0

GOOD = '''
order = 1
title = "t"
[problem]
kind = "root"
f = "x^2 - 5"
df = "2*x"
x0 = 2
[method]
name = "newton"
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
    assert case.name == "Case_A" and case.parameters == {"precision": 0.01}

@pytest.mark.parametrize("change, message", [
    (("order = 1", "ordr = 1"), "ordr"),                                  # unknown key
    (('name = "newton"', 'name = "newtn"'), "newtn"),                     # unknown method
    (('kind = "root"', 'kind = "integration"'), "integration"),               # method / problem mismatch
    (("precision = 0.01", "precison = 0.01"), "precison"),                # unknown parameter
    (('kind = "verified"', 'kind = "ok"'), "ok"),                         # unknown note kind
    (('f = "x^2 - 5"', 'f = "x^0.5"'), "integer powers"),                 # bad expression
    (("[note]", '[answer_key]\ncolumns = ["a", "x"]\nrows = [[0, 2.5], [1]]\n[note]'), "row 2 has 1 value"),  # short key row
    (("x0 = 2", 'x0 = 2\nexact = "1/0"'), "ZeroDivisionError"),                           # a value that cannot be computed
    (('f = "x^2 - 5"', 'f = "' + "-" * 3000 + 'x"'), "too deeply nested"),             # an expression too deep to read
    (("x0 = 2\n", ""), "x0"),                                                           # newton without its start
    (("precision = 0.01\n", ""), "precision"),                                           # a required parameter missing
    (('df = "2*x"\n', ""), "df"),                                                         # newton without f'
    (("[note]", "[arithmetic]\ndigits = 3\n[note]"), "arithmetic"),                       # no arithmetic any more: IEEE double
    (("precision = 0.01", "precision = 0"), "positive"),                                 # a precision that never stops
])
def test_typos_are_refused_with_the_path(tmp_path, change, message):
    path = write(tmp_path, GOOD.replace(*change))
    with pytest.raises(CaseError) as error:
        read_case(path, chapter=2)
    assert str(path) in str(error.value) and message in str(error.value)

def test_a_problem_that_is_not_a_table_is_refused(tmp_path):
    path = write(tmp_path, GOOD.replace('[problem]\nkind = "root"\nf = "x^2 - 5"\ndf = "2*x"\nx0 = 2\n', 'problem = "root"\n'))
    with pytest.raises(CaseError, match="problem"):
        read_case(path, chapter=2)

def test_load_cases_can_collect_errors(tmp_path):
    folder = tmp_path / "ch2_roots"
    (folder / "Bad").mkdir(parents=True)
    (folder / "Bad" / "case.toml").write_text("order = ", encoding="utf-8")
    errors = []
    assert load_cases(2, root=tmp_path, errors=errors) == []
    assert len(errors) == 1

TOPICS = '''
title = "Roots"
[[topics]]
name = "newton"
example = "Case_A"
variants = []
'''

def test_topics_name_the_cases_of_their_chapter(tmp_path):
    folder = tmp_path / "ch2_roots"
    (folder / "Case_A").mkdir(parents=True)
    (folder / "Case_A" / "case.toml").write_text(GOOD, encoding="utf-8")
    (folder / "chapter.toml").write_text(TOPICS, encoding="utf-8")
    topics = load_topics(2, root=tmp_path)
    assert [(t.name, t.example, t.variants) for t in topics] == [("newton", "Case_A", ())]
    (folder / "chapter.toml").write_text(TOPICS.replace('example = "Case_A"', 'example = "Case_B"'), encoding="utf-8")
    with pytest.raises(CaseError, match="Case_B"):
        load_topics(2, root=tmp_path)
    (folder / "chapter.toml").write_text(TOPICS.replace('example = "Case_A"\n', ""), encoding="utf-8")
    with pytest.raises(CaseError, match="example"):
        load_topics(2, root=tmp_path)
    (folder / "chapter.toml").write_text(TOPICS.replace('variants = []', 'title = "Newton"'), encoding="utf-8")
    with pytest.raises(CaseError, match="title"):                   # a key that names nothing is refused
        load_topics(2, root=tmp_path)

def test_every_chapter_has_topics_and_every_case_belongs_to_one():
    """Each case is the example or a variant of exactly one topic: no case validates a core without belonging to a
    page, and no chapter keeps more than five."""
    for chapter in CHAPTERS:
        cases = load_cases(chapter)
        topics = load_topics(chapter, cases=cases)
        assert topics, f"chapter {chapter} has no topics"
        assert len(cases) <= 5, chapter
        shown = [name for t in topics for name in (t.example, *t.variants)]
        assert sorted(shown) == sorted(c.name for c in cases), chapter
        assert len({t.name for t in topics}) == len(topics)

def test_topics_left_out_by_the_user_stay_out():
    """Splines (removed 2026-10-03: a finite element solver uses piecewise C0 bases) and the iterative solvers (moved to
    the Quarteroni app) are not topics of this app."""
    assert "splines" not in {t.name for t in load_topics(5)}
    assert not {"gauss_seidel", "conjugate_gradients"} & {t.name for t in load_topics(3)}

def test_notes_name_only_existing_cases():
    """A note may point to another case by its folder name; after pruning, that case must still exist."""
    import re
    from pathlib import Path

    from numerical_fundamentals.validation.cases import CASES_DIR
    names = {p.parent.name for p in Path(CASES_DIR).glob("*/*/case.toml")}
    for path in Path(CASES_DIR).glob("*/*/case.toml"):
        for name in re.findall(r"\b([A-Z][a-z]+(?:_[A-Za-z0-9]+)+)\b", path.read_text(encoding="utf-8")):
            assert name in names, f"{path.parent.name} names {name}"


def test_the_chapters_tell_the_story_in_order():
    """Linear systems first, then Newton (the tool used later), then least squares, interpolation, integration, ODEs."""
    assert [(c.folder, c.label) for c in CHAPTERS.values()] == [
        ("ch3_linear_systems", "1"), ("ch2_roots", "2"), ("ch4_least_squares", "3"),
        ("ch5_interpolation", "4"), ("ch6_integration", "5"), ("ch7_ode", "6")]

def test_integration_tells_its_story_in_order():
    """Chapter 5 of the story: the intuitive rules first (one topic), Gauss-Legendre last."""
    topics = load_topics(6)
    assert [t.name for t in topics][0] == "newton_cotes" and [t.name for t in topics][-1] == "gauss_legendre"
    assert topics[0].example == "Trapezoids_log10" and topics[0].variants == ("Simpson_log10",)
    assert len(load_cases(6)) <= 5


LEGENDRE = '''
order = 1
title = "t"
[problem]
kind = "legendre"
degree = 4
[method]
name = "legendre_roots"
[note]
kind = "verified"
summary = "s"
'''

@pytest.mark.parametrize("degree", ["1", "0", "2.5", "true"])
def test_a_legendre_degree_below_two_is_refused(tmp_path, degree):
    with pytest.raises(CaseError, match="degree"):
        read_case(write(tmp_path, LEGENDRE.replace("degree = 4", f"degree = {degree}")), chapter=6)

def test_a_legendre_case_reads(tmp_path):
    assert read_case(write(tmp_path, LEGENDRE), chapter=6).problem.degree == 4
