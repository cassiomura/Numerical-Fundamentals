# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: sparse.py
# ==============================================================================
"""
The "How it works" scene of chapter 1's layer apart, fill-in in sparse matrices (the model and its rules: model.py's
docstring). The matrix is the laboratory's 5 x 5 arrow (unknown 1 linked to every other), its graph on the laboratory's
pentagon; what fills in is computed by the course's core (numerical_fundamentals.linear_systems: cholesky, fill_in,
reordered), in the natural numbering and in the reversed one (the linked unknown last). Texts: sparse.json.

fill_in, in four stages: the pattern of A beside its graph; eliminating unknown 1 links its neighbours (each new link a
fill-in, red in the graph and in the grid); numbered again with the linked unknown last (each cell glides to its new
row and column), eliminating the others in turn links nothing; the two numberings side by side.
"""
from numerical_fundamentals import linear_systems as core
from numerical_fundamentals.explorers.linear_systems_fill import arrow_matrix, numbering, positions

from .model import circle, fade, line, rect, steps, text, track

SHOWN = 0.6                                  # seconds: the usual fade in
CELL = 26.0                                  # px: a cell of the grid
GRID = (46.0, 84.0)                          # px: the grid's top-left corner (the reversed numbering's, at stage 4,
RIGHT = 290.0                                # moves to x = RIGHT)
GRAPH, RADIUS, NODE = (356.0, 156.0), 70.0, 13.0   # px: the graph's centre, the pentagon's radius, a node's radius

def appear(start: float, out: float | None = None):
    return fade(start, start + SHOWN, out, None if out is None else out + SHOWN)

def corner(i: int, j: int, left: float = GRID[0]) -> tuple[float, float]:
    return (left + j * CELL, GRID[1] + i * CELL)

def fill_in(say):
    A = arrow_matrix(5)
    n = len(A)
    natural_fill = core.fill_in(A, core.cholesky(A))
    order = numbering("arrow", "reversed", A)                   # order[k]: the old index of the unknown numbered k + 1
    B = core.reordered(A, order)
    assert core.fill_in(B, core.cholesky(B)) == []              # the linked unknown last: nothing fills in
    new = {old: k for k, old in enumerate(order)}               # the new place of each old unknown
    s2, s3, s4, end = 6.0, 14.5, 23.5, 31.5
    nodes = [(GRAPH[0] + RADIUS * x, GRAPH[1] - RADIUS * y) for x, y in positions("arrow")]
    filled = {pair for i, j in natural_fill for pair in ((i, j), (j, i))}
    renumber = (s3 + 1.0, s3 + 3.0)
    away = (s4 + 0.6, s4 + 2.4)
    items = []
    # the grid of A, its non-zeros shaded; each cell glides to its new row and column, then to the right
    for i in range(n):
        for j in range(n):
            place = track((renumber[0], corner(i, j)), (renumber[1], corner(new[i], new[j])),
                          (away[0], corner(new[i], new[j])), (away[1], corner(new[i], new[j], RIGHT)))
            items.append(rect(place, (CELL, CELL), fill="SLATE" if A[i, j] != 0 else None, fill_opacity=0.55,
                              stroke="DARK_GREY", width=1.0))
    # stage 2: the fill-in of the natural numbering
    items += [rect(corner(i, j), (CELL, CELL), fill="RED", fill_opacity=0.7, stroke="RED", width=1.0,
                   opacity=fade(s2 + 2.4, s2 + 3.2, s3, s3 + 0.6), during=(s2 + 2.4, s3 + 0.6)) for i, j in sorted(filled)]
    # stage 1: unknown 1's row and column; stage 2: they are what elimination uses
    lit = fade(1.6, 2.2, s2 + 4.2, s2 + 4.8)
    items += [rect((GRID[0] + 1, GRID[1] + 1), (n * CELL - 2, CELL - 2), stroke=steps((0.0, "TEAL"), (s2, "YELLOW")),
                   width=2.4, radius=3.0, opacity=lit, during=(1.6, s2 + 4.8)),
              rect((GRID[0] + 1, GRID[1] + 1), (CELL - 2, n * CELL - 2), stroke=steps((0.0, "TEAL"), (s2, "YELLOW")),
                   width=2.4, radius=3.0, opacity=lit, during=(1.6, s2 + 4.8))]
    # the rows' numbers: the new numbering is still 1 to 5 from the top
    items += [text((GRID[0] - 14, GRID[1] + (k + 0.5) * CELL), str(k + 1), role="word", align="center",
                   opacity=fade(0.2, 0.8, s4, s4 + 0.6), during=(0.0, s4 + 0.6)) for k in range(n)]
    # the graph: one edge per non-zero, then the fill-in's new links
    gone = (s4, s4 + 0.6)
    for i in range(n):
        for j in range(i):
            if A[i, j] != 0:
                items.append(line(nodes[i], nodes[j], "GREY", width=1.6, opacity=fade(0.4, 1.0, *gone), during=(0.0, gone[1])))
    items += [line(nodes[i], nodes[j], "RED", width=2.2, opacity=fade(s2 + 2.4, s2 + 3.2, s3, s3 + 0.6),
                   during=(s2 + 2.4, s3 + 0.6)) for i, j in natural_fill]
    # the nodes: unknown 1 eliminated at stage 2; at stage 3 the others in turn (the new 1 to 4), linking nothing
    turns = {0: (s2 + 0.8, s3)}
    for k in range(n - 1):
        start = s3 + 3.6 + 0.9 * k
        turns[order[k]] = (start, s4)
    for i, (x, y) in enumerate(nodes):
        start, back = turns[i]
        fill = steps((0.0, "BACKGROUND"), (start, "YELLOW"), (start + 0.9, "BACKGROUND"))
        stroke = steps((0.0, "TEAL" if i == 0 else "SLATE"), (start, "YELLOW"), (start + 0.9, "DARK_GREY"), (back, "SLATE"))
        items.append(circle((x, y), NODE, fill=fill, stroke=stroke, width=2.0, opacity=fade(0.4, 1.0, *gone),
                            during=(0.0, gone[1])))
        ink = steps((0.0, "WHITE"), (start, "BACKGROUND"), (start + 0.9, "GREY"), (back, "WHITE"))
        label = steps((0.0, str(i + 1)), (renumber[1], str(new[i] + 1)))
        items.append(text((x, y), label, color=ink, align="center", halo=False, opacity=fade(0.4, 1.0, *gone),
                          during=(0.0, gone[1])))
    # stage 4: the natural numbering again at the left, its fill-in kept; the names of the two
    back = (away[1] + 0.2, away[1] + 0.8)
    for i in range(n):
        for j in range(n):
            red = (i, j) in filled
            items.append(rect(corner(i, j), (CELL, CELL), fill="RED" if red else "SLATE" if A[i, j] != 0 else None,
                              fill_opacity=0.7 if red else 0.55, stroke="RED" if red else "DARK_GREY", width=1.0,
                              opacity=fade(*back), during=(back[0], None)))
    middle = GRID[0] + n * CELL / 2
    items += [text((middle, GRID[1] - 20), say.tag("A"), color="MUTED", align="center", opacity=fade(*back),
                   during=(back[0], None)),
              text((RIGHT + n * CELL / 2, GRID[1] - 20), say.tag("PAPT"), color="MUTED", align="center", opacity=fade(*back),
                   during=(back[0], None)),
              text((middle, GRID[1] + n * CELL + 24), say.tag("hub_first"), role="word", align="center",
                   opacity=fade(back[1], back[1] + 0.6), during=(back[1], None)),
              text((RIGHT + n * CELL / 2, GRID[1] + n * CELL + 24), say.tag("hub_last"), role="word", align="center",
                   opacity=fade(back[1], back[1] + 0.6), during=(back[1], None)),
              text((middle, GRID[1] + n * CELL + 52), say.tag("fill"), color="RED", align="center",
                   opacity=fade(back[1] + 0.4, back[1] + 1.0), during=(back[1] + 0.4, None)),
              text((RIGHT + n * CELL / 2, GRID[1] + n * CELL + 52), say.tag("no_fill"), color="TEAL", align="center",
                   opacity=fade(back[1] + 0.4, back[1] + 1.0), during=(back[1] + 0.4, None))]
    # stage 2: the words of what happens, under the graph
    items += [text((GRAPH[0], GRAPH[1] + RADIUS + 44), say.tag("new_links"), color="RED", align="center",
                   opacity=fade(s2 + 3.2, s2 + 3.8, s3, s3 + 0.6), during=(s2 + 3.2, s3 + 0.6)),
              text((GRAPH[0], GRAPH[1] + RADIUS + 44), say.tag("no_links"), color="TEAL", align="center",
                   opacity=fade(s3 + 7.4, s3 + 8.0, s4, s4 + 0.6), during=(s3 + 7.4, s4 + 0.6))]
    return say.scene(end, (0.0, s2, s3, s4), items)

SCENES = {"fill_in": fill_in}
