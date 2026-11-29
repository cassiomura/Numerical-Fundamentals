# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: linear_systems_fill.py
# ==============================================================================
"""
Chapter 1, Linear systems: the fill-in laboratory, opened from the Cholesky case of the Overview in a window of its own
(gui/lab_window.py). Without Qt (explorers/lab.py).

FillInLab: a sparse symmetric positive definite A, its unknowns numbered in one of four orders, factored A = L L^T by
the core column by column. Three pictures of one computation:

    graph of A (the numbering)      P A P^T, its profile shaded      L, column by column: fill-in in gold

- The graph: one node per unknown, one edge per non-zero a_ij (i != j), each node labelled with its number in the
  order chosen. A fill-in l_ij appears as a new edge, dashed, when column j is computed: eliminating an unknown links
  the neighbours it still has.
- P A P^T (linear_systems.reordered): the same system numbered again. The lower half is what Cholesky reads; its
  profile (linear_systems.envelope: from the first non-zero of each row to the diagonal) is shaded.
- L: the columns already computed. Left-looking Cholesky computes column j from columns 1 .. j-1 only, so the first
  j columns of the complete factor are exactly what the factorization has after j columns: a frame shows that stage,
  never a value nobody computed. A fill-in (linear_systems.fill_in) is an entry zero in P A P^T and not zero in L,
  in double precision; under the mouse an entry of L shows how it was computed and, for a fill-in, the earlier
  columns k whose products l_ik l_jk made it.

Two matrices: an arrow 5 x 5 (one unknown linked to all the others) and the 4 x 4 grid (each unknown linked to its
neighbours on a 4 x 4 grid, 16 unknowns). Four numberings: natural, reversed, a fixed shuffle (written below, not
random) and the reverse Cuthill-McKee ordering, computed from the pattern of A only. No pivoting is needed (A is
symmetric positive definite), so the numbering is fixed before the factorization and the room L needs, the profile,
is known before a single number is computed.
"""
import math
from dataclasses import dataclass

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle

from numerical_fundamentals import linear_systems
from numerical_fundamentals.explorers.base import Control
from numerical_fundamentals.explorers.integration import HOVER_BOX
from numerical_fundamentals.explorers.lab import PHONE, Action, Lab, Metric, lab_axes, page_link, phone, size
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, SLATE, TEAL, WHITE, YELLOW

MATRICES = ("arrow", "grid")
ORDERS = ("natural", "reversed", "shuffled", "rcm")
SIDE = 4                                    # the grid: SIDE x SIDE unknowns
SHUFFLED = {"arrow": (2, 4, 0, 3, 1),       # fixed numberings (old indices, 0-based), not drawn at random
            "grid": (3, 10, 6, 8, 1, 14, 0, 7, 4, 13, 15, 2, 12, 5, 9, 11)}
NUMBERS_UP_TO = 5                           # the values of the entries are written in the cells up to this size
FRAME_MS = 700
WIDE = 760                                  # pixels: narrower, the graph goes above the two matrices
TITLE_PAD = 20                              # points: room for the numbers of the columns under a title
SPECIAL = ("natural", "reversed")       # the arrow's two extremes have a sentence of their own
SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

def sub(i: int) -> str:
    return str(i).translate(SUBSCRIPTS)

def pair(n: int, i: int, j: int) -> str:
    """The subscripts of the entry (i, j), counted from 1; a comma between them once an index can have two digits."""
    return f"{sub(i + 1)},{sub(j + 1)}" if n > 9 else f"{sub(i + 1)}{sub(j + 1)}"

def arrow_matrix(n: int = 5) -> np.ndarray:
    """4 on the diagonal, 1 between the first unknown and every other: symmetric, strictly diagonally dominant."""
    A = 4.0 * np.eye(n)
    A[0, 1:] = A[1:, 0] = 1.0
    return A

def grid_matrix(m: int = SIDE) -> np.ndarray:
    """4 on the diagonal, -1 between neighbours on an m x m grid (row by row): symmetric positive definite."""
    n = m * m
    A = 4.0 * np.eye(n)
    for r in range(m):
        for c in range(m):
            for rr, cc in ((r + 1, c), (r, c + 1)):
                if rr < m and cc < m:
                    A[r * m + c, rr * m + cc] = A[rr * m + cc, r * m + c] = -1.0
    return A

def positions(matrix: str) -> list[tuple[float, float]]:
    """Where the graph draws each unknown (by its old index): the arrow on a pentagon, the linked unknown at the top (no
    three nodes in a line, so no edge passes over a node); the grid as a grid."""
    if matrix == "arrow":
        return [(math.sin(2 * math.pi * k / 5), math.cos(2 * math.pi * k / 5)) for k in range(5)]
    return [(float(k % SIDE), -float(k // SIDE)) for k in range(SIDE * SIDE)]

MATRIX = {"arrow": arrow_matrix, "grid": grid_matrix}

PHONE_LEFT, PHONE_RIGHT = 30, 14            # pixels: a phone's margins (lab.phone), the numbers of the rows at the left
PHONE_TITLE, PHONE_GAP, PHONE_BOTTOM = 52, 14, 44   # a title with the numbers of the columns, between panels, under L
PHONE_MOST = 330                            # pixels: the widest matrix of a phone

def phone_layout(width: float) -> tuple[float, float, int]:
    """A phone's three panels stacked: the side of each matrix, the side of the graph, and the figure's height."""
    side = min(width - PHONE_LEFT - PHONE_RIGHT, PHONE_MOST)
    graph = round(0.72 * side)
    return side, graph, int(PHONE_BOTTOM + 2 * (side + PHONE_TITLE + PHONE_GAP) + graph + PHONE_TITLE + 8)

def numbering(matrix: str, order: str, A: np.ndarray) -> list[int]:
    n = len(A)
    if order == "natural":
        return list(range(n))
    if order == "reversed":
        return list(range(n))[::-1]
    if order == "shuffled":
        return list(SHUFFLED[matrix])
    return linear_systems.reverse_cuthill_mckee(A)

def lower_nonzeros(M, columns: int | None = None) -> int:
    """The entries of the lower half (the diagonal included) different from 0.0, in the first `columns` columns."""
    n = len(M)
    last = n if columns is None else columns
    return sum(1 for i in range(n) for j in range(min(i + 1, last)) if M[i, j] != 0)

@dataclass(frozen=True)
class FillState:
    matrix: str
    order_key: str
    order: tuple[int, ...]                  # order[k]: the old index of the unknown numbered k + 1
    A: np.ndarray                           # P A P^T
    L: np.ndarray                           # its complete Cholesky factor (the core's)
    step: int                               # the columns of L computed so far
    fill: tuple[tuple[int, int], ...]       # every fill-in of the complete factor
    first: tuple[int, ...]                  # the profile: the first non-zero column of each row of P A P^T
    check: float                            # max |P A P^T - L L^T|

    @property
    def n(self) -> int:
        return len(self.A)

    @property
    def done(self) -> bool:
        return self.step >= self.n

    @property
    def fill_now(self) -> tuple[tuple[int, int], ...]:
        return tuple((i, j) for i, j in self.fill if j < self.step)

    @property
    def profile(self) -> int:
        return sum(i - self.first[i] + 1 for i in range(self.n))

    @property
    def outside(self) -> int:
        return sum(1 for i in range(self.n) for j in range(self.first[i]) if self.L[i, j] != 0)

    @property
    def band(self) -> int:
        return max(i - self.first[i] for i in range(self.n))

    def products(self, i: int, j: int) -> list[int]:
        """The earlier columns k whose product l_ik l_jk is not zero: what l_ij takes from them."""
        return [k for k in range(j) if self.L[i, k] != 0 and self.L[j, k] != 0]

class FillInLab(Lab):
    """Where the non-zeros of L appear when A is sparse, and how the numbering of the unknowns moves them."""

    def __init__(self):
        self.controls = (
            Control("matrix", "", MATRICES, 0, names=tuple(get_text(f"lab.fill.matrix.{m}") for m in MATRICES)),
            Control("order", "", ORDERS, 0, names=tuple(get_text(f"lab.fill.order.{o}") for o in ORDERS),
                    tip=get_text("lab.fill.order_tip")))
        self.actions = (
            Action("next", get_text("lab.fill.next"), get_text("lab.fill.next_tip"), primary=True),
            Action("run", get_text("lab.fill.run"), get_text("lab.fill.run_tip"), motion="run",
                   playing_label=get_text("lab.fill.pause")),
            page_link())
        self.data = {"step": 0}
        self.height = 470
        self.commands_below = True
        self.frame_ms = FRAME_MS
        self.cells: dict = {}

    def height_for(self, width: int) -> int:
        if width < PHONE:
            return phone_layout(width)[2]
        return self.height if width >= WIDE else 780

    # ------------------------------------------------------------------ the state
    def state(self, settings: dict) -> FillState:
        matrix, order_key = settings["matrix"], settings["order"]
        A0 = MATRIX[matrix]()
        order = numbering(matrix, order_key, A0)
        A = linear_systems.reordered(A0, order)
        L = linear_systems.cholesky(A)
        step = min(max(settings["step"], 0), len(A))
        return FillState(matrix, order_key, tuple(order), A, L, step, tuple(linear_systems.fill_in(A, L)),
                         tuple(linear_systems.envelope(A)), float(np.max(np.abs(A - L @ L.T))))

    def adjust(self, settings: dict, key: str, old) -> dict:
        return settings | {"step": 0}

    def act(self, key: str, s: FillState, settings: dict) -> dict:
        if key == "next":
            return settings | {"step": min(s.step + 1, s.n)}
        return settings

    def enabled(self, key: str, s: FillState) -> bool:
        return not s.done if key == "next" else True

    def rewind(self, key: str, s: FillState, settings: dict) -> dict:
        return settings | {"step": 0} if s.done else settings

    def advance(self, s: FillState, settings: dict) -> dict | None:
        return None if s.done else settings | {"step": s.step + 1}

    def naming(self, key: str, s: FillState) -> str:
        if key == "next":
            return get_text("lab.fill.next.done") if s.done else get_text("lab.fill.next.column", j=s.step + 1)
        if key == "run" and s.done:
            return get_text("lab.fill.run_again")
        return ""

    def press(self, key: str, s: FillState, settings: dict) -> dict | None:
        if key in ("right", "up"):
            return settings | {"step": min(s.step + 1, s.n)}
        if key in ("left", "down"):
            return settings | {"step": max(s.step - 1, 0)}
        return None

    # ------------------------------------------------------------------ the mouse
    def hit(self, figure, s: FillState, event):
        if event is None or event.inaxes is None or len(figure.axes) < 3 or event.xdata is None:
            return None
        ax = figure.axes[2]
        if event.inaxes is not ax:
            return None
        i, j = int(round(event.ydata)), int(round(event.xdata))
        if 0 <= j <= i < s.n and j < s.step:
            return ("L", i, j)
        return None

    # ------------------------------------------------------------------ drawing
    def boxes(self, figure) -> list[tuple[float, float, float, float]]:
        """Three square panels in a row; in a narrow figure the graph above and the two matrices under it."""
        width, height = size(figure)
        top, bottom, gap = 52, 40, 30
        if phone(figure):                                           # one above the other, each as wide as the screen allows
            side, graph, _tall = phone_layout(width)
            left = PHONE_LEFT + (width - PHONE_LEFT - PHONE_RIGHT - side) / 2
            step = side + PHONE_TITLE + PHONE_GAP
            return [((width - graph) / 2 / width, (PHONE_BOTTOM + 2 * step) / height, graph / width, graph / height),
                    (left / width, (PHONE_BOTTOM + step) / height, side / width, side / height),
                    (left / width, PHONE_BOTTOM / height, side / width, side / height)]
        if width >= WIDE:
            side = min((width - 4 * gap) / 3, height - top - bottom)
            left = (width - 3 * side - 2 * gap) / 2
            low = bottom + (height - top - bottom - side) / 2              # centred in the height left
            return [((left + k * (side + gap)) / width, low / height, side / width, side / height) for k in range(3)]
        side = min((width - 3 * gap) / 2, (height - 2 * top - 2 * bottom) / 2)
        upper = (height - top - side) / height
        left = (width - 2 * side - gap) / 2
        return [((width - side) / 2 / width, upper, side / width, side / height),
                (left / width, bottom / height, side / width, side / height),
                ((left + side + gap) / width, bottom / height, side / width, side / height)]

    def draw(self, figure, s: FillState, hovered) -> None:
        graph, a_panel, l_panel = lab_axes(figure, self.boxes(figure), CARD)
        chosen = hovered if isinstance(hovered, tuple) and hovered[0] == "L" else None
        self.graph(graph, s)
        self.pattern(a_panel, s, s.A, get_text("lab.fill.title.a"), lower_only=False)
        self.pattern(l_panel, s, s.L, get_text("lab.fill.title.l", done=s.step, n=s.n), lower_only=True, chosen=chosen)
        if chosen is not None:
            l_panel.text(0.0, -0.035, self.entry_text(s, chosen[1], chosen[2]), transform=l_panel.transAxes, ha="left",
                         va="top", color=YELLOW, fontsize=10, bbox=HOVER_BOX, zorder=10)

    def graph(self, ax, s: FillState) -> None:
        ax.set_axis_off()
        where = positions(s.matrix)
        new = {old: k for k, old in enumerate(s.order)}
        xs, ys = zip(*where)
        margin = 0.45
        ax.set_xlim(min(xs) - margin, max(xs) + margin)
        ax.set_ylim(min(ys) - margin, max(ys) + margin)
        ax.set_aspect("equal")
        ax.set_title(get_text("lab.fill.title.graph"), color=WHITE, fontsize=11, loc="left", pad=TITLE_PAD)
        n = s.n
        for i in range(n):
            for j in range(i):
                if s.A[i, j] != 0:
                    (x1, y1), (x2, y2) = where[s.order[i]], where[s.order[j]]
                    ax.plot([x1, x2], [y1, y2], color=SLATE, lw=1.6, alpha=0.55, zorder=1)
        for i, j in s.fill_now:                                 # a new edge bends: it never hides an edge of A
            ax.add_patch(FancyArrowPatch(where[s.order[j]], where[s.order[i]], arrowstyle="-", color=GOLD, lw=2.0,
                                         ls=(0, (4, 3)), connectionstyle="arc3,rad=0.22", shrinkA=0, shrinkB=0, zorder=2))
        radius = 0.2 if s.matrix == "grid" else 0.24
        for old, (x, y) in enumerate(where):
            k = new[old]
            eliminated = k < s.step
            current = k == s.step - 1 and not s.done
            face = DARK_GREY if eliminated and not current else BLUE
            ax.add_patch(Circle((x, y), radius, facecolor=face, edgecolor=YELLOW if current else CARD, linewidth=2.0,
                                zorder=4))
            ax.text(x, y, str(k + 1), ha="center", va="center", color=WHITE if eliminated and not current else CARD,
                    fontsize=10, weight="bold", zorder=5)

    def pattern(self, ax, s: FillState, M, title: str, lower_only: bool, chosen=None) -> None:
        n = s.n
        ax.set_xlim(-0.5, n - 0.5)
        ax.set_ylim(n - 0.5, -0.5)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.set_title(title, color=WHITE, fontsize=11, loc="left", pad=TITLE_PAD)
        for i in range(n):                                      # the profile of P A P^T, in both panels
            ax.add_patch(Rectangle((s.first[i] - 0.5, i - 0.5), i - s.first[i] + 1, 1, facecolor=TEAL, alpha=0.13,
                                   edgecolor="none", zorder=0))
        fill = set(s.fill)
        ring = set()
        if chosen is not None:
            _name, ci, cj = chosen
            ring = {(ci, cj)} | {(ci, k) for k in s.products(ci, cj)} | {(cj, k) for k in s.products(ci, cj)}
        gap = 0.08
        for i in range(n):
            for j in range(n):
                if lower_only and (j > i or j >= s.step):
                    continue
                if M[i, j] == 0:
                    continue
                upper = j > i
                color = GOLD if (i, j) in fill else SLATE
                ax.add_patch(Rectangle((j - 0.5 + gap, i - 0.5 + gap), 1 - 2 * gap, 1 - 2 * gap, facecolor=color,
                                       alpha=0.35 if upper else 0.95, edgecolor=YELLOW if (i, j) in ring else "none",
                                       linewidth=2.0, zorder=2))
                if n <= NUMBERS_UP_TO:
                    ax.text(j, i, short(M[i, j]), ha="center", va="center", color=CARD, fontsize=9, zorder=3)
        if lower_only and 0 < s.step <= n and not s.done:          # the column computed last
            j = s.step - 1
            ax.add_patch(Rectangle((j - 0.5, j - 0.5), 1, n - j, facecolor="none", edgecolor=YELLOW, linewidth=1.4,
                                   zorder=4))
        for k in range(n):                                      # the numbers of the unknowns along the edges
            ax.text(k, -0.62, str(k + 1), ha="center", va="bottom", color=GREY, fontsize=8)
            ax.text(-0.62, k, str(k + 1), ha="right", va="center", color=GREY, fontsize=8)

    @staticmethod
    def entry_text(s: FillState, i: int, j: int) -> str:
        value = short(s.L[i, j])
        name, a_name = f"l{pair(s.n, i, j)}", f"a{pair(s.n, i, j)}"
        if (i, j) not in set(s.fill):
            return get_text("lab.fill.entry.kept", name=name, value=value, a_name=a_name, a=short(s.A[i, j]))
        terms = " + ".join(f"l{pair(s.n, i, k)} l{pair(s.n, j, k)}" for k in s.products(i, j))
        return get_text("lab.fill.entry.fill", name=name, value=value, a_name=a_name, terms=terms)

    # ------------------------------------------------------------------ what to read
    def lead(self, s: FillState) -> str:
        return get_text("lab.fill.lead")

    def metrics(self, s: FillState) -> list[Metric]:
        fill = len(s.fill_now)
        return [
            Metric(get_text("lab.fill.metric.a"), str(lower_nonzeros(s.A)), tip=get_text("lab.fill.metric.a_tip"), color=SLATE),
            Metric(get_text("lab.fill.metric.l"), str(lower_nonzeros(s.L, s.step)), tip=get_text("lab.fill.metric.l_tip")),
            Metric(get_text("lab.fill.metric.fill"), str(fill), "accent", get_text("lab.fill.metric.fill_tip"), GOLD,
                   detail=get_text("lab.fill.metric.outside", count=s.outside) if s.done else "",
                   detail_kind="ok" if s.outside == 0 else "warning"),
            Metric(get_text("lab.fill.metric.profile"), get_text("lab.fill.metric.profile_value", profile=s.profile,
                                                                 dense=s.n * (s.n + 1) // 2),
                   tip=get_text("lab.fill.metric.profile_tip"), color=TEAL),
            Metric(get_text("lab.fill.metric.band"), str(s.band), tip=get_text("lab.fill.metric.band_tip")),
        ]

    def note(self, s: FillState) -> str:
        if s.step == 0:
            return get_text("lab.fill.note.start")
        if not s.done:
            return get_text("lab.fill.note.column", j=s.step)
        special = get_text(f"lab.fill.note.end.{s.order_key}") if s.matrix == "arrow" and s.order_key in SPECIAL else ""
        general = get_text("lab.fill.note.end", fill=len(s.fill), profile=s.profile, check=f"{s.check:.1e}")
        return f"{special} {general}".strip()

    def caption(self, s: FillState) -> str:
        return get_text("lab.fill.caption")

def short(value: float) -> str:
    """A value in a cell or a sentence: three significant digits, the minus sign typeset."""
    return f"{value:.3g}".replace("-", "−")
