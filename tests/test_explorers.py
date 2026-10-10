# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_explorers.py
# ==============================================================================
"""The interactive views compute what the method computes, and find the piece under the mouse."""

from matplotlib.figure import Figure


def test_every_topic_has_an_interactive_view_that_computes_for_all_its_choices():
    from numerical_fundamentals.cases import CHAPTERS, load_cases, load_topics
    from numerical_fundamentals.explorers import exploration_for
    from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
    for chapter in CHAPTERS:
        if chapter in CHAPTER_DESIGNS:                     # a redesigned chapter's topics are pages with labs (test_labs.py)
            continue
        cases = {c.name: c for c in load_cases(chapter)}
        for topic in load_topics(chapter, cases=list(cases.values())):
            if topic.planned:
                continue
            for name in (topic.example, *topic.variants):
                view = exploration_for(topic.name, cases[name])
                assert view is not None, name
                settings = view.settings()
                for control in view.controls:
                    for value in control.values[::7]:
                        state = view.state(settings | {control.key: value})
                        view.readouts(state)
                        view.note(state)
                state, figure = view.state(settings), Figure()
                view.draw(figure, state, None)
                view.draw(figure, state, 0)
                view.chosen(state, 0)
                view.draw_detail(figure, state, 0)

def test_pa_equals_lu_after_every_stage_and_the_end_is_the_core():
    import numpy as np

    from numerical_fundamentals import linear_systems
    from numerical_fundamentals.explorers.linear_systems_pages import packed_factors
    A = np.array([[4.0, 2, 3], [4, 3, 1], [2, 5, 1]])
    history = linear_systems.triangularize(A, np.array([9.0, 8, 8]), "partial")[1]
    for stage in range(len(history)):
        P, L, U, order = packed_factors(history, stage)
        assert np.allclose(P @ A, L @ U, rtol=0, atol=1e-14), stage
    core = linear_systems.lu_decomposition(A)
    for ours, theirs in zip(packed_factors(history, len(history) - 1)[:3], core, strict=True):
        assert np.array_equal(ours, theirs)
    assert packed_factors(history, 2)[3] == [0, 2, 1]                 # rows 2 and 3 exchanged at stage 2
