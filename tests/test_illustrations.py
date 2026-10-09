# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: test_illustrations.py
# ==============================================================================
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from numerical_fundamentals.cases import CHAPTERS, load_topics
from numerical_fundamentals.gui.chapter_pages import CHAPTER_DESIGNS
from numerical_fundamentals.gui.code_notes import METHOD_CODE, python_tokens, readable_source
from numerical_fundamentals.illustrations import ILLUSTRATIONS, draw_illustration

# a redesigned chapter's topics are pages with their own laboratories, not still pictures (tests/test_labs.py)
ALL_TOPICS = [topic.name for chapter in CHAPTERS if chapter not in CHAPTER_DESIGNS for topic in load_topics(chapter)]

def test_every_topic_has_a_picture_planned_ones_too():
    assert set(ILLUSTRATIONS) == set(ALL_TOPICS)

@pytest.mark.parametrize("topic", ALL_TOPICS)
def test_every_picture_draws(topic):
    figure = Figure(figsize=(4.4, 3.3))
    FigureCanvasAgg(figure)
    draw_illustration(figure, topic)
    figure.canvas.draw()                    # mathtext of the title and the caption parsed, nothing raised
    assert len(figure.axes) == 1 and len(figure.texts) == 2

def test_the_code_tokens_follow_vs_code():
    source = "def f(x, n):\n    for k in range(n):\n        x = abs(x) * 2.5\n    return np.sqrt(x)"
    lines = source.splitlines()
    kinds = {lines[line][column:column + length]: kind for line, column, length, kind in python_tokens(source)}
    assert kinds["def"] == "keyword" and kinds["for"] == kinds["in"] == kinds["return"] == "control"
    assert kinds["f"] == kinds["abs"] == kinds["sqrt"] == "function"
    assert kinds["range"] == kinds["np"] == "class" and kinds["x"] == kinds["k"] == "variable"
    assert kinds["2.5"] == "number"

def test_every_core_tokenizes():
    for name, code in METHOD_CODE.items():
        assert python_tokens(readable_source(code)), name
