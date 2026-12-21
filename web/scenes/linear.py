# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                            Title: linear.py
# ==============================================================================
"""
The "How it works" scenes of chapter 1, linear systems (the model and its rules: model.py's docstring). Every place is
computed by the course's core (numerical_fundamentals.linear_systems) on the laboratory's own examples: the lines of a
system and their crossing, the multipliers and the factors, the conjugate gradient's and the gradient's iterates, the
condition number and the perturbed solution. Texts: linear.json.

- elimination: 2x + y = 3 and x + 2y = 3 (the laboratory's A(1/2), times 2: its lines and x* = (1, 1)). E2 - alpha E1
  is drawn frame by frame for alpha from 0 to the multiplier (each frame a real equivalent system, its crossing solved
  again), then back substitution turns E1 the same way into x = 1.
- lu: the same system. The multiplier travels from A into L, U is what elimination leaves, P = I; the rows of L are
  lit top-down and those of U bottom-up; new right-hand sides slide the lines parallel while the factors stay.
- cholesky: A = [4 2; 2 5], L = [2 0; 1 2] by the core, entry by entry, then L^T its mirror.
- cg: the laboratory's A(1/2), b = A x*, from its CG_START: the energy's level curves (the laboratory's level_curve,
  through the gradient's first iterates), the two steps of the conjugate gradient, then the gradient's zigzag.
- conditioning: the laboratory's family A(eps), x* = (1, 1), b = A x*, one push on b along (1, -1); eps from 1/2 to
  1/20 frame by frame, each frame solved again; the relative changes of b and x as two bars (their ratio is kappa).
"""
import math

import numpy as np

from numerical_fundamentals import linear_systems as core
from numerical_fundamentals.explorers.linear_systems import CG_START, CG_TOL, EPS, REFERENCE, family, level_curve

from .model import Plot, axes, circle, fade, line, mark, polyline, rect, steps, text, track

WINDOW = (-0.5, 2.5)                         # the laboratory's window: x* = (1, 1) +- 1.5, both axes
FRAMES = 12                                  # the computed frames of a line that turns (the laboratory's FRAMES)
SYSTEM = (np.array([[2.0, 1.0], [1.0, 2.0]]), np.array([3.0, 3.0]))   # 2x + y = 3, x + 2y = 3: A(1/2) times 2
LINE_INKS = ("SLATE", "GOLD")                # E1, E2: the laboratory's LINE_COLORS
SHOWN = 0.6                                  # seconds: the usual fade in

def appear(start: float, out: float | None = None, gone: float | None = None):
    """An opacity that rises from `start` in SHOWN seconds and, given out, falls to 0 from out to gone (out + SHOWN)."""
    return fade(start, start + SHOWN, out, None if out is None else (gone if gone is not None else out + SHOWN))

def entry(value: float) -> str:
    """A small entry as written in a scene: an integer, or one of the halves the examples hold."""
    written = {0.5: "½", 1.5: "3/2"}
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    for number, said in written.items():
        if abs(value - number) < 1e-9:
            return said
    raise ValueError(f"{value} is not an entry a scene writes")

def segment(row, plot: Plot) -> tuple:
    """The visible part of the line a1 x + a2 y = c (row = (a1, a2, c)) in the plot's window, as two px points."""
    a1, a2, c = (float(v) for v in row)
    (x0, x1), (y0, y1) = plot.xs, plot.ys
    found = []
    if abs(a2) > 1e-12:
        found += [(x, (c - a1 * x) / a2) for x in (x0, x1)]
    if abs(a1) > 1e-12:
        found += [((c - a2 * y) / a1, y) for y in (y0, y1)]
    inside = [(x, y) for x, y in found if x0 - 1e-9 <= x <= x1 + 1e-9 and y0 - 1e-9 <= y <= y1 + 1e-9]
    a, b = max(((p, q) for p in inside for q in inside), key=lambda pq: math.dist(*pq))
    if (a[0], -a[1]) > (b[0], -b[1]):        # always from the left (or the top) end: a step track keeps its ends apart
        a, b = b, a
    return plot.at(a), plot.at(b)

def line_track(rows, times, plot: Plot):
    """The ends of a line that changes: a step track of the computed rows at `times` (first time, then one per frame)."""
    ends = [segment(row, plot) for row in rows]
    return (steps(*((t, e[0]) for t, e in zip(times, ends, strict=True))),
            steps(*((t, e[1]) for t, e in zip(times, ends, strict=True))))

def frames(start: float, end: float, count: int = FRAMES) -> list[float]:
    """count + 1 times from start to end: the first value's and one per computed frame."""
    return [start + (end - start) * k / count for k in range(count + 1)]

def cells(corner, values, size: float, ink: str, opacity, during=None, strings=None, stroke="DARK_GREY") -> list:
    """A small matrix as a grid of cells, each with its entry (a tag) at its centre; corner the top-left (px)."""
    x0, y0 = corner
    items = []
    rows, columns = len(values), len(values[0])
    for i in range(rows):
        for j in range(columns):
            items.append(rect((x0 + j * size, y0 + i * size), (size, size), fill=None, stroke=stroke, width=1.0,
                              opacity=opacity, during=during))
    for i in range(rows):
        for j in range(columns):
            said = strings[i][j] if strings else entry(values[i][j])
            items.append(text((x0 + (j + 0.5) * size, y0 + (i + 0.5) * size), said, color=ink, align="center",
                              opacity=opacity, during=during))
    return items

def centre(corner, size: float, i: int, j: int) -> tuple[float, float]:
    return (corner[0] + (j + 0.5) * size, corner[1] + (i + 0.5) * size)

def outline(corner, size: float, i: int, j: int, color: str, opacity, during=None, rows: int = 1, columns: int = 1,
            width: float = 2.5) -> object:
    """A lit cell (or block of cells): a rounded stroke over the grid."""
    return rect((corner[0] + j * size + 2, corner[1] + i * size + 2), (columns * size - 4, rows * size - 4), stroke=color,
                width=width, radius=4.0, opacity=opacity, during=during)

# ------------------------------------------------------------------------------ elimination
ELIMINATION_PLOT = Plot((40.0, 34.0, 250.0, 250.0), WINDOW, WINDOW)

def elimination(say):
    p = ELIMINATION_PLOT
    A, b = SYSTEM
    M, _history = core.triangularize(A, b)
    m = M[1, 0]                                                   # the multiplier, kept where the zero appeared
    u12, u22, c2 = M[0, 1], M[1, 1], M[1, 2]
    y = c2 / u22
    E1, E2 = np.array([*A[0], b[0]]), np.array([*A[1], b[1]])
    s2, s3, s4, end = 6.0, 14.0, 21.0, 29.5
    turn = frames(s2 + 1.0, s2 + 5.5)                            # E2 - alpha E1, alpha from 0 to m
    rows2 = [E2 - m * k / FRAMES * E1 for k in range(FRAMES + 1)]
    crossings = [core.gaussian_elimination(np.array([E1[:2], row[:2]]), np.array([E1[2], row[2]])) for row in rows2]
    reduced = rows2[-1]                                           # 0 x + u22 y = c2
    back = frames(s4 + 0.8, s4 + 4.8)                            # E1 - beta (u12 / u22) E2', beta from 0 to 1
    rows1 = [E1 - (u12 / u22) * k / FRAMES * reduced for k in range(FRAMES + 1)]
    solution = core.back_substitution(M[:, :2], M[:, 2])
    for crossing in crossings:                                    # every frame is the same system: the point stays
        assert np.allclose(crossing, solution)
    items = [*axes(p, (say.tag("x"), say.tag("y")))]
    # the lines as they were, faint, once they start to move
    items += [polyline(segment(E2, p), "GOLD", width=1.5, dash=(5, 4), opacity=fade(turn[0], turn[0] + 0.6, high=0.4),
                       during=(turn[0], None)),
              polyline(segment(E1, p), "SLATE", width=1.5, dash=(5, 4), opacity=fade(back[0], back[0] + 0.6, high=0.4),
                       during=(back[0], None))]
    a1, b1 = line_track(rows1, back, p)
    a2, b2 = line_track(rows2, turn, p)
    items += [line(a1, b1, steps((0.0, "SLATE"), (back[0], "YELLOW")), width=2.6,
                   opacity=appear(0.3)),
              line(a2, b2, steps((0.0, "GOLD"), (turn[0], "YELLOW"), (s4, "GOLD")), width=2.6, opacity=appear(0.9))]
    # the names of the lines, then what they become
    e1_end, e2_end = segment(E1, p)[1], segment(E2, p)[0]
    items += [text((e1_end[0] + 10, e1_end[1] - 14), say.tag("E1"), color="SLATE", opacity=appear(0.6)),
              text((e2_end[0] + 12, e2_end[1] - 16), say.tag("E2"), color="GOLD", opacity=appear(1.2))]
    flat = segment(reduced, p)[1]
    upright = segment(rows1[-1], p)[0]                             # its top end
    items += [text((flat[0] - 4, flat[1] - 16), say.tag("y_known"), color="YELLOW", align="right",
                   opacity=appear(s3 + 0.8), during=(s3 + 0.8, None)),
              text((upright[0] + 10, upright[1] + 16), say.tag("x_known"), color="YELLOW",
                   opacity=appear(back[-1] + 0.2), during=(back[-1] + 0.2, None))]
    # the solution: the one point on both
    items.append(circle(p.at(solution), 6.0, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=appear(2.2)))
    # the system beside the picture, as it stands
    left, row1, row2, op = 322.0, 92.0, 128.0, 186.0
    items += [text((left, row1), say.tag("E1"), color="SLATE", opacity=appear(0.6)),
              text((left, row2), say.tag("E2"), color="GOLD", opacity=appear(1.2)),
              text((left + 30, row1), steps((0.0, say.tag("e1")), (s4, say.tag("e1_substituted"))), role="formula",
                   color=steps((0.0, "WHITE"), (s4, "YELLOW")), opacity=appear(0.6)),
              text((left + 30, row2), steps((0.0, say.tag("e2")), (s3, say.tag("e2_reduced"))), role="formula",
                   color=steps((0.0, "WHITE"), (s3, "YELLOW"), (s4, "WHITE")), opacity=appear(1.2)),
              text((left, op), say.tag("operation", m=entry(m)), role="formula",
                   color=steps((s2, "YELLOW"), (s3, "MUTED")), opacity=appear(s2 + 0.2), during=(s2 + 0.2, None))]
    assert abs(y - solution[1]) < 1e-12
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ PA = LU
LU_PLOT = Plot((44.0, 142.0, 156.0, 156.0), WINDOW, WINDOW)
LU_CELL = 32.0
LU_TOP = 42.0
LU_SLOTS = {"P": 96.0, "A": 176.0, "L": 284.0, "U": 364.0}   # the left edge of each grid

def lu(say):
    p, size = LU_PLOT, LU_CELL
    A, b = SYSTEM
    P, L, U = core.lu_decomposition(A)
    corner = {name: (x, LU_TOP) for name, x in LU_SLOTS.items()}
    s2, s3, s4, end = 8.5, 12.5, 21.0, 34.0
    items = [*axes(p, (say.tag("x"), say.tag("y")))]
    # the grids: A from the start, L and U as elimination fills them, P at stage 2
    named = {"P": appear(s2 + 0.2), "A": appear(0.0), "L": appear(0.8), "U": appear(0.8)}
    for name, opacity in named.items():
        x0 = corner[name][0]
        items.append(text((x0 + size, LU_TOP - 16), say.tag(name), color="MUTED" if name == "A" else "WHITE",
                          align="center", opacity=opacity, during=(s2 + 0.2, None) if name == "P" else None))
    items += [text((LU_SLOTS["L"] - 24, LU_TOP + size), say.tag("equals"), role="formula", align="center",
                   opacity=appear(0.8))]
    for i in range(2):
        for j in range(2):
            items.append(rect((corner["A"][0] + j * size, LU_TOP + i * size), (size, size), stroke="DARK_GREY", width=1.0))
            for name in ("L", "U"):
                items.append(rect((corner[name][0] + j * size, LU_TOP + i * size), (size, size), stroke="DARK_GREY",
                                  width=1.0, opacity=appear(0.8)))
            items.append(rect((corner["P"][0] + j * size, LU_TOP + i * size), (size, size), stroke="DARK_GREY", width=1.0,
                              opacity=appear(s2 + 0.2), during=(s2 + 0.2, None)))
    for i in range(2):
        for j in range(2):
            items.append(text(centre(corner["A"], size, i, j), entry(A[i, j]), color="MUTED", align="center"))
    # stage 1: U's first row is A's; the multiplier leaves a21's place for L; what remains is U's second row
    moving = (3.4, 5.4)
    items += [text(centre(corner["U"], size, 0, j), entry(U[0, j]), align="center", opacity=appear(2.0)) for j in range(2)]
    items += [outline(corner["A"], size, 1, 0, "YELLOW", fade(2.8, 3.2, moving[0], moving[0] + 0.4), during=(2.8, moving[0] + 0.4)),
              text(track((moving[0], centre(corner["A"], size, 1, 0)), (moving[1], centre(corner["L"], size, 1, 0))),
                   entry(L[1, 0]), color=steps((2.8, "YELLOW"), (s2, "WHITE")), align="center", opacity=appear(2.8),
                   during=(2.8, None))]
    items += [text(centre(corner["U"], size, 1, j), entry(U[1, j]), align="center", opacity=appear(moving[1] + 0.4))
              for j in range(2)]
    items += [text(centre(corner["L"], size, i, j), entry(L[i, j]), align="center", opacity=appear(moving[1] + 1.0))
              for i, j in ((0, 0), (0, 1), (1, 1))]
    # stage 2: P records the row swaps; none here
    items += [text(centre(corner["P"], size, i, j), entry(P[i, j]), color="TEAL", align="center",
                   opacity=appear(s2 + 0.8), during=(s2 + 0.8, None)) for i in range(2) for j in range(2)]
    items.append(text((corner["P"][0] + size, LU_TOP + 2 * size + 18), say.tag("identity"), color="TEAL", align="center",
                      opacity=appear(s2 + 1.6), during=(s2 + 1.6, None)))
    # stage 3: L c = P b top-down, then U x = c bottom-up; repeated at stage 4 for each new b
    rounds = [(s3 + 1.0, 1.5), (s4 + 3.6, 0.9), (s4 + 9.0, 0.9)]
    for start, each in rounds:
        lit = [("L", 0), ("L", 1), ("U", 1), ("U", 0)]
        for k, (name, i) in enumerate(lit):
            t = start + k * each
            items.append(outline(corner[name], size, i, 0, "YELLOW", fade(t, t + 0.2, t + each - 0.1, t + each),
                                 during=(t, t + each), columns=2))
    formula_x, statement_row, c_row, x_row, said_x = 262.0, 158.0, 206.0, 246.0, 372.0
    items.append(text((formula_x, statement_row), steps((0.0, say.tag("plain")), (s2 + 1.6, say.tag("pivoted"))), role="formula",
                      color=steps((0.0, "WHITE"), (s3, "MUTED")), opacity=appear(moving[1] + 1.4), during=(moving[1] + 1.4, None)))
    first = rounds[0][0]
    items += [text((formula_x, c_row), say.tag("forward"), role="formula", opacity=appear(s3 + 0.2), during=(s3 + 0.2, None)),
              text((formula_x, x_row), say.tag("backward"), role="formula", opacity=appear(first + 2 * rounds[0][1]),
                   during=(first + 2 * rounds[0][1], None)),
              text((said_x, c_row), say.tag("c_order"), color="YELLOW", opacity=appear(first), during=(first, None)),
              text((said_x, x_row), say.tag("x_order"), color="YELLOW", opacity=appear(first + 2 * rounds[0][1]),
                   during=(first + 2 * rounds[0][1], None))]
    # stage 4: the factors stay (kept), the lines slide with b, the substitutions repeat
    items += [outline(corner[name], size, 0, 0, "TEAL", appear(s4 + 0.4), during=(s4 + 0.4, None), rows=2, columns=2,
                      width=2.0) for name in ("L", "U")]
    items.append(text(((LU_SLOTS["L"] + LU_SLOTS["U"]) / 2 + size, LU_TOP + 2 * size + 18), say.tag("kept"), color="TEAL",
                      align="center", opacity=appear(s4 + 0.8), during=(s4 + 0.8, None)))
    # each new b, solved again by the same factors; a line's ends stay on the same edges of the window, so that they
    # glide straight from one computed place to the next
    rights = [b, A @ np.array([1.5, 0.5]), A @ np.array([0.5, 1.5])]
    glides = [(s4 + 1.2, s4 + 3.2), (s4 + 6.6, s4 + 8.6)]
    solutions = [core.lu_solve(P, L, U, each) for each in rights]
    for i in range(2):
        rows = [np.array([*A[i], each[i]]) for each in rights]
        ends = [segment(row, p) for row in rows]
        keys_a = [(0.0, ends[0][0]), (glides[0][0], ends[0][0]), (glides[0][1], ends[1][0]), (glides[1][0], ends[1][0]),
                  (glides[1][1], ends[2][0])]
        keys_b = [(0.0, ends[0][1]), (glides[0][0], ends[0][1]), (glides[0][1], ends[1][1]), (glides[1][0], ends[1][1]),
                  (glides[1][1], ends[2][1])]
        items.append(line(track(*keys_a, mode="linear"), track(*keys_b, mode="linear"), LINE_INKS[i], width=2.4))
    dots = [(0.0, p.at(solutions[0])), (glides[0][0], p.at(solutions[0])), (glides[0][1], p.at(solutions[1])),
            (glides[1][0], p.at(solutions[1])), (glides[1][1], p.at(solutions[2]))]
    items.append(circle(track(*dots, mode="linear"), 5.5, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=appear(0.4)))
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ Cholesky
CHOLESKY = np.array([[4.0, 2.0], [2.0, 5.0]])
CHOLESKY_CELL = 46.0
CHOLESKY_TOP = 58.0
CHOLESKY_SLOTS = {"A": 46.0, "L": 194.0, "LT": 342.0}

def cholesky(say):
    size, top = CHOLESKY_CELL, CHOLESKY_TOP
    A = CHOLESKY
    L = core.cholesky(A)
    corner = {name: (x, top) for name, x in CHOLESKY_SLOTS.items()}
    s2, s3, s4, end = 6.5, 14.5, 21.0, 29.0
    formula, second = (240.0, 222.0), (240.0, 258.0)
    middle = (CHOLESKY_SLOTS["L"], top)                           # stage 1: A alone, in the middle
    slide = (s2 + 0.3, s2 + 1.3)                                  # then it moves to its place at the left

    def in_a(dx: float, dy: float):
        """A point of A's grid (dx, dy from its corner) as A moves from the middle to the left."""
        return track((slide[0], (middle[0] + dx, top + dy)), (slide[1], (corner["A"][0] + dx, top + dy)))

    items = []
    # A: its name, its cells and entries; the upper entry dims once only the lower half is read
    items.append(text(in_a(size, -18), say.tag("A"), color="MUTED", align="center"))
    for i in range(2):
        for j in range(2):
            items.append(rect(in_a(j * size, i * size), (size, size), stroke="DARK_GREY", width=1.0))
    dim = track((3.4, 1.0), (4.0, 0.3))
    for i in range(2):
        for j in range(2):
            items.append(text(in_a((j + 0.5) * size, (i + 0.5) * size), entry(A[i, j]), color="MUTED", align="center",
                              opacity=dim if j > i else 1.0))
    # stage 1: the mirrored pair, then the lower half that is enough
    gone = (s2, s2 + 0.3)
    items += [outline(middle, size, 0, 1, "YELLOW", fade(1.0, 1.6, 3.4, 4.0), during=(1.0, 4.0)),
              outline(middle, size, 1, 0, "YELLOW", fade(1.0, 1.6, *gone), during=(1.0, gone[1])),
              text(formula, say.tag("symmetric"), role="formula", align="center", opacity=fade(1.8, 2.4, *gone),
                   during=(1.8, gone[1]))]
    items += [rect((middle[0] + j * size + 2, top + i * size + 2), (size - 4, size - 4), fill="TEAL", fill_opacity=0.2,
                   radius=4.0, opacity=fade(3.6, 4.2, *gone), during=(3.6, gone[1])) for i, j in ((0, 0), (1, 0), (1, 1))]
    # L and, at stage 4, L^T: their names and cells
    shown = {"L": (slide[1], None), "LT": (s4 + 0.6, None)}
    for name, during in shown.items():
        opacity = appear(during[0])
        items.append(text((corner[name][0] + size, top - 18), say.tag(name), align="center", opacity=opacity, during=during))
        for i in range(2):
            for j in range(2):
                items.append(rect((corner[name][0] + j * size, top + i * size), (size, size), stroke="DARK_GREY", width=1.0,
                                  opacity=opacity, during=during))
    items.append(text((CHOLESKY_SLOTS["L"] - 30, top + size), say.tag("equals"), role="formula", align="center",
                      opacity=appear(slide[1]), during=(slide[1], None)))
    # L, entry by entry: l11 and l21 (stage 2), l22 (stage 3); each formula in symbols, then with the example's numbers
    values = {"l11_value": {"a": entry(A[0, 0]), "l": entry(L[0, 0])},
              "l21_value": {"a": entry(A[1, 0]), "d": entry(L[0, 0]), "l": entry(L[1, 0])},
              "l22_value": {"a": entry(A[1, 1]), "s": entry(L[1, 0] ** 2), "l": entry(L[1, 1])}}
    entries = [((0, 0), slide[1] + 0.3, "l11", "l11_value"), ((1, 0), s2 + 4.6, "l21", "l21_value"),
               ((1, 1), s3 + 0.6, "l22", "l22_value")]
    sources = {(0, 0): [], (1, 0): [(0, 0)], (1, 1): [(1, 0)]}   # the entries of L each one uses
    for k, ((i, j), start, said, value) in enumerate(entries):
        stop = entries[k + 1][1] if k + 1 < len(entries) else s4
        lit = fade(start, start + 0.4, stop, stop + 0.4)
        items.append(outline(corner["A"], size, i, j, "YELLOW", lit, during=(start, stop + 0.4)))
        items += [outline(corner["L"], size, li, lj, "TEAL", lit, during=(start, stop + 0.4)) for li, lj in sources[(i, j)]]
        items += [text(formula, say.tag(said), role="formula", align="center", opacity=lit, during=(start, stop + 0.4)),
                  text(second, say.tag(value, **values[value]), role="formula", color="YELLOW", align="center",
                       opacity=fade(start + 1.0, start + 1.6, stop, stop + 0.4), during=(start + 1.0, stop + 0.4)),
                  text(centre(corner["L"], size, i, j), entry(L[i, j]), color=steps((start + 1.4, "YELLOW"), (stop, "WHITE")),
                       align="center", opacity=appear(start + 1.4), during=(start + 1.4, None))]
    items.append(text(centre(corner["L"], size, 0, 1), entry(L[0, 1]), color="GREY", align="center",
                      opacity=appear(slide[1]), during=(slide[1], None)))
    # stage 4: L^T is L mirrored; A = L L^T
    mirror = (s4 + 0.8, s4 + 2.8)
    for i in range(2):
        for j in range(2):
            items.append(text(track((mirror[0], centre(corner["L"], size, i, j)), (mirror[1], centre(corner["LT"], size, j, i))),
                              entry(L[i, j]), color="GREY" if j > i else "WHITE", align="center", opacity=appear(mirror[0]),
                              during=(mirror[0], None)))
    items.append(text(formula, say.tag("product"), role="formula", align="center", opacity=appear(mirror[1] + 0.4),
                      during=(mirror[1] + 0.4, None)))
    assert np.allclose(L @ L.T, A)
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ the conjugate gradient
CG_PLOT = Plot((36.0, 22.0, 262.0, 262.0), (0.0, 1.6), (0.75, 2.35))   # around x0 and x*: the steps large enough to read
ZIGZAG = 6                                   # the gradient's iterates drawn (the later ones fall inside the dot of x*)
RESIDUAL_LENGTH = 0.32                       # the residual's arrow, in units of x: its direction is what it shows
PANEL = 316.0                                # px: the left edge of the words beside the plot

def cg(say):
    p = CG_PLOT
    A = family(EPS)
    b = A @ np.array(REFERENCE)
    x0 = np.array(CG_START)
    _x, iterates, _r = core.conjugate_gradient(A, b, x0=x0, tol=CG_TOL)
    _x, descent, _r = core.steepest_descent(A, b, x0=x0, tol=CG_TOL)
    star = core.gaussian_elimination(A, b)
    x1, x2 = iterates[1], iterates[2]

    def energy(x) -> float:
        e = np.asarray(x) - star
        return float(e @ A @ e) / 2

    def ellipse(c: float) -> tuple:
        xs, ys = level_curve(EPS, c, star, samples=121)
        return p.points(zip(xs, ys, strict=True))

    s2, s3, s4, end = 6.0, 14.0, 20.5, 29.0
    levels = [energy(x) for x in descent[:3]]                      # the levels through the gradient's first iterates
    items = [*axes(p, (say.tag("x"), say.tag("y")))]
    items += [polyline(ellipse(c), "SLATE", width=1.2, closed=True, clip=p.box, opacity=fade(0.3 + 0.4 * k, 1.0 + 0.4 * k, high=0.5))
              for k, c in enumerate(levels)]
    items.append(text((PANEL, 60.0), say.tag("energy"), role="word", opacity=fade(2.2, 2.8, s2, s2 + 0.6), during=(0.0, s2 + 0.6)))
    # stage 2: from x0 the residual points downhill; walk along it to the lowest level on that line
    r0 = b - A @ x0
    head = x0 + RESIDUAL_LENGTH * r0 / core.norm(r0)
    walk = (s2 + 2.6, s2 + 5.0)
    shown = fade(s2 + 1.0, s2 + 1.6, walk[0], walk[0] + 0.6)
    items += [polyline(ellipse(energy(x1)), "YELLOW", width=1.8, closed=True, clip=p.box,
                       opacity=fade(walk[1], walk[1] + 0.6, s3, s3 + 0.6), during=(walk[1], s3 + 0.6)),
              line(p.at(x0), track((walk[0], p.at(x0)), (walk[1], p.at(x1)), mode="linear"), "BLUE", width=2.8,
                   during=(walk[0], None)),
              line(p.at(x0), p.at(head), "YELLOW", width=2.4, opacity=shown, during=(s2 + 1.0, walk[0] + 0.6)),
              mark(p.at(head), "triangle", 7.0, fill="YELLOW", opacity=shown, during=(s2 + 1.0, walk[0] + 0.6),
                   angle=math.atan2(-(head[1] - x0[1]), head[0] - x0[0])),
              text((p.px(head[0]) + 12, p.py(head[1])), say.tag("residual"), color="YELLOW", opacity=shown,
                   during=(s2 + 1.0, walk[0] + 0.6))]
    # stage 3: the second, A-conjugate direction goes to the bottom
    second = (s3 + 1.0, s3 + 3.2)
    items += [line(p.at(x1), track((second[0], p.at(x1)), (second[1], p.at(x2)), mode="linear"), "BLUE", width=2.8,
                   during=(second[0], None)),
              text((PANEL, 112.0), say.tag("conjugate"), role="formula", color="BLUE", opacity=appear(second[0] + 0.4),
                   during=(second[0] + 0.4, None)),
              text((PANEL, 146.0), say.tag("x2"), role="formula", color="BLUE", opacity=appear(second[1] + 0.2),
                   during=(second[1] + 0.2, None))]
    # stage 4: the steepest way, from the same x0, zigzags
    path = [p.at(x) for x in descent[:ZIGZAG + 1]]
    reveal = frames(s4 + 0.8, s4 + 5.6, ZIGZAG)
    items.append(polyline(steps(*((t, tuple(path[:k + 2])) for k, t in enumerate(reveal[:-1]))), "SLATE", width=1.8,
                          dash=(5, 3), during=(reveal[0], None)))
    items += [circle(path[k], 3.2, fill="SLATE", opacity=appear(reveal[k - 1] + 0.1), during=(reveal[k - 1] + 0.1, None))
              for k in range(2, ZIGZAG + 1)]
    items.append(text((PANEL, 196.0), say.tag("descent"), role="word", color="SLATE", opacity=appear(s4 + 0.8),
                      during=(s4 + 0.8, None)))
    # the points and their names
    items += [circle(p.at(x1), 5.0, fill="BLUE", stroke="BACKGROUND", width=2.0, opacity=appear(walk[1]), during=(walk[1], None)),
              text((p.px(x1[0]) - 12, p.py(x1[1]) + 4), say.tag("x1"), color="BLUE", align="right",
                   opacity=appear(walk[1] + 0.2), during=(walk[1] + 0.2, None)),
              circle(p.at(x0), 6.0, fill="BLUE", stroke="BACKGROUND", width=2.0, opacity=appear(s2 + 0.2),
                     during=(s2 + 0.2, None)),
              text((p.px(x0[0]) + 14, p.py(x0[1]) + 18), say.tag("x0"), color="BLUE", opacity=appear(s2 + 0.4),
                   during=(s2 + 0.4, None)),
              circle(p.at(star), 6.0, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=appear(1.4)),
              text((p.px(star[0]) + 10, p.py(star[1]) + 14), say.tag("star"), opacity=appear(1.6))]
    assert np.allclose(x2, star)
    return say.scene(end, (0.0, s2, s3, s4), items)

# ------------------------------------------------------------------------------ conditioning
CONDITIONING_PLOT = Plot((40.0, 34.0, 250.0, 250.0), WINDOW, WINDOW)
PUSH = 0.053                                 # ||Δb||: one small push along (1, -1) / sqrt 2, the same for every eps
WIDE_EPS, NARROW_EPS = 0.5, 0.05             # the lines wide apart (the laboratory's "less"), then nearly together
BAR_MOST = 130.0                             # px: the longest bar (x's relative change at the smallest eps)

def conditioning(say):
    p = CONDITIONING_PLOT
    star = np.array(REFERENCE)
    push = PUSH * np.array([1.0, -1.0]) / math.sqrt(2.0)
    s2, s3, s4, end = 6.0, 14.5, 21.0, 29.0
    shrink = frames(s2 + 1.0, s2 + 6.0)
    epsilons = [WIDE_EPS * (NARROW_EPS / WIDE_EPS) ** (k / FRAMES) for k in range(FRAMES + 1)]
    states = []
    for eps in epsilons:
        A = family(eps)
        b = A @ star
        x = core.gaussian_elimination(A, b)
        x_tilde = core.gaussian_elimination(A, b + push)
        states.append((A, b, x, x_tilde))
    items = [*axes(p, (say.tag("x"), say.tag("y")))]
    times = [0.0] + shrink[1:]
    for i in range(2):
        rows = [np.array([*A[i], b[i]]) for A, b, _x, _t in states]
        moved = [np.array([*A[i], b[i] + push[i]]) for A, b, _x, _t in states]
        a, z = line_track(rows, times, p)
        items.append(line(a, z, LINE_INKS[i], width=2.4, opacity=appear(0.2 + 0.5 * i)))
        a, z = line_track(moved, times, p)
        items.append(line(a, z, "RED", width=1.4, dash=(5, 4), opacity=fade(1.6, 2.2, s4 + 1.0, s4 + 1.8),
                          during=(1.6, s4 + 1.8)))
    # the crossing x~ of the pushed lines, and the arrow from x*
    tilde = steps(*((t, p.at(state[3])) for t, state in zip(times, states, strict=True)))
    items += [line(p.at(star), tilde, "RED", width=3.0, opacity=appear(2.6), during=(2.6, None)),
              circle(p.at(star), 5.5, fill="WHITE", stroke="BACKGROUND", width=2.0, opacity=appear(1.0)),
              circle(tilde, 4.5, fill="RED", stroke="BACKGROUND", width=1.5, opacity=appear(2.6), during=(2.6, None)),
              text((p.px(star[0]) + 10, p.py(star[1]) - 16), say.tag("star"), opacity=appear(1.2))]
    far = p.at(states[-1][3])
    items.append(text((far[0] + 10, far[1] - 16), say.tag("tilde"), color="RED", opacity=appear(shrink[-1] + 0.2),
                      during=(shrink[-1] + 0.2, None)))
    # eps, beside the picture
    left = 324.0
    items += [text((left, 60.0), say.tag("eps_wide"), opacity=fade(0.4, 1.0, shrink[0], shrink[0] + 0.4),
                   during=(0.0, shrink[0] + 0.4)),
              text((left, 60.0), say.tag("eps_narrow"), opacity=appear(shrink[-1]), during=(shrink[-1], None)),
              text((left, 96.0), say.tag("push"), role="word", color="RED", opacity=appear(1.8, s3), during=(1.8, s3 + SHOWN))]
    # stage 3: the relative changes of b and of x as bars; stage 4: the same bars read as residual and error
    _A, b, _x, x_tilde = states[-1]
    data = core.norm(push) / core.norm(b)
    change = core.norm(x_tilde - star) / core.norm(star)
    kappa = core.condition_number(family(epsilons[-1]))
    assert abs(change / data - kappa) < 1e-6 * kappa              # along (1, -1) the magnification is kappa itself
    residual = core.norm(core.residual(family(epsilons[-1]), x_tilde, b)) / core.norm(b)
    assert abs(residual - data) < 1e-9 * data                     # the residual of x~ is the push itself
    unit = BAR_MOST / change
    small_bar, long_bar = (left, 150.0), (left, 214.0)
    rise = (s3 + 1.0, s3 + 2.6)
    items += [rect(small_bar, (max(unit * data, 3.0), 10.0), fill=steps((0.0, "WHITE"), (s4, "YELLOW")), fill_opacity=0.9, opacity=appear(s3 + 0.6),
                   during=(s3 + 0.6, None)),
              rect(long_bar, track((rise[0], (3.0, 10.0)), (rise[1], (unit * change, 10.0))), fill="RED", fill_opacity=0.9,
                   opacity=appear(rise[0]), during=(rise[0], None)),
              text((left, small_bar[1] - 14), say.tag("delta"), opacity=fade(s3 + 0.6, s3 + 1.2, s4, s4 + 0.4),
                   during=(s3 + 0.6, s4 + 0.4)),
              text((left, long_bar[1] - 14), say.tag("kappa_delta"), color="RED", opacity=fade(rise[1], rise[1] + 0.6, s4, s4 + 0.4),
                   during=(rise[1], s4 + 0.4)),
              text((left, small_bar[1] - 14), say.tag("residual"), color="YELLOW", opacity=appear(s4 + 0.4),
                   during=(s4 + 0.4, None)),
              text((left, long_bar[1] - 14), say.tag("error"), color="RED", opacity=appear(s4 + 0.4), during=(s4 + 0.4, None))]
    return say.scene(end, (0.0, s2, s3, s4), items)

SCENES = {"elimination": elimination, "lu": lu, "cholesky": cholesky, "cg": cg, "conditioning": conditioning}
