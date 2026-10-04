# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: linear_systems.py
# ==============================================================================
"""
Chapter 3 explored, the direct solvers of A x = b. PA = LU: a slider walks the stages with P, A, L and U side by side
(PA = LU holds after every stage), then the two triangular solves, and the cost of many right-hand sides. Cholesky: L
column by column, the mouse on an entry shows the root or the division that made it. Conditioning: the Hilbert matrices
H_2 to H_14 solved by LU, Cholesky and numpy.linalg.solve, the error against κ u. Elimination alone remains for the
book's example of partial pivoting.
"""
import math
import re
from dataclasses import dataclass

import numpy as np
from matplotlib.patches import FancyBboxPatch

from numerical_fundamentals import library, linear_systems
from numerical_fundamentals.cases import Case
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, new_axes, number, sci,
                                                   style_axes, term, vector)
from numerical_fundamentals.palette import BACKGROUND, BLUE, DARK_GREY, GOLD, GREY, PURPLE, RED, TEAL, WHITE, YELLOW
from numerical_fundamentals.records.linear_systems import (cholesky_factor_operations, elimination_operations,
                                                           lu_factor_operations, lu_solve_operations)

CELL = 1.0                                   # data units between two entries of a drawn matrix
GAP = 1.2                                    # between two matrices (room for · or =)

def failure_column(message: str) -> int:
    """The column of a SingularMatrixError ("no pivot in column 3: det(A) = 0"), to write it in the language chosen."""
    match = re.search(r"column (\d+)", message)
    return int(match.group(1)) if match else 0

def failure_note(message: str) -> str:
    return get_text("explorer.linear.failure", column=failure_column(message))

def entry_text(value: float) -> str:
    return "0" if value == 0 else f"{value:.3g}".replace("-", "−")

def entry_size(ax, matrices) -> float:
    """The font size (points) at which the widest entry of the matrices fits in one CELL of the axes as they are now:
    set the limits of the axes first."""
    low, high = ax.get_xlim()
    points_per_unit = ax.get_window_extent().width * 72 / ax.figure.dpi / (high - low)
    widest = max(len(entry_text(v)) for M in matrices for row in M for v in row)
    return max(6.0, min(15.0, 0.85 * points_per_unit * CELL / (0.6 * widest)))

def draw_matrix(ax, M, left: float, label: str, colour_of, chosen: tuple[int, int] | None = None,
                hidden=lambda i, j: False, size: float = 12.0) -> float:
    """M as text in brackets from x = left; colour_of(i, j) per entry; hidden entries drawn as a dot (not computed
    yet). Returns the x where the next matrix may start."""
    n = len(M)
    for i in range(n):
        for j in range(n):
            x, y = left + j * CELL, -i
            if chosen == (i, j):
                ax.add_patch(FancyBboxPatch((x - 0.45, y - 0.33), 0.9, 0.66, boxstyle="round,pad=0.02", facecolor=YELLOW,
                                            alpha=0.18, edgecolor="none"))
            text = "·" if hidden(i, j) else entry_text(M[i][j])
            ax.text(x, y, text, ha="center", va="center", fontsize=size, color=colour_of(i, j), family="serif")
    right = left + (n - 1) * CELL
    for side in (left - 0.55, right + 0.55):
        ax.plot([side] * 2, [0.45, -n + 0.55], color=GREY, linewidth=1.2)
    ax.text((left + right) / 2, 0.8, label, ha="center", va="bottom", color=WHITE, fontsize=14, family="serif")
    return right + 0.55 + GAP

def matrix_lefts(n: int, count: int) -> list[float]:
    """Where each of `count` side-by-side n x n matrices starts (the same numbers for draw and hit)."""
    return [k * ((n - 1) * CELL + 1.1 + GAP) for k in range(count)]

def matrix_cells(n: int, count: int) -> list[tuple[float, float]]:
    """The centre of every entry, matrix by matrix, row by row: index = block n² + i n + j."""
    return [(left + j * CELL, -i) for left in matrix_lefts(n, count) for i in range(n) for j in range(n)]

# ------------------------------------------------------------------------------
# Gaussian elimination and PA = LU
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class EliminationState:
    stage: int                               # 0: the data; s: after stage s (column s - 1 eliminated)
    pivoting: str
    history: tuple                           # (pivot row or None, the matrix after each stage)
    solution: tuple[float, ...] | None       # x by back substitution, once the triangle is complete
    failure: str = ""

    @property
    def matrix(self) -> np.ndarray:
        return self.history[self.stage][1]

    @property
    def n(self) -> int:
        return self.matrix.shape[0]

    def before(self, stage: int) -> np.ndarray:
        """The matrix at the start of a stage, after its row exchange."""
        M = self.history[stage - 1][1].copy()
        p, k = self.history[stage][0], stage - 1
        M[[k, p]] = M[[p, k]]
        return M

    def multipliers(self) -> list[float]:
        return [self.matrix[i, k] for k in range(self.stage) for i in range(k + 1, self.n)]

class EliminationExploration(Exploration):
    """The stages of elimination on [A | b]; partial pivoting or none."""

    def __init__(self, case: Case):
        p = case.problem
        self.A, self.b, self.exact = np.array(p.A, dtype=float), np.array(p.b, dtype=float), p.exact
        n = p.n
        book_pivoting = case.parameters.get("pivoting", "partial")
        choices = ("partial", "none")
        super().__init__(
            formula="$a_{ij} \\leftarrow a_{ij} - m_{ik}\\,a_{kj},\\quad m_{ik} = \\frac{a_{ik}}{a_{kk}}$",
            controls=(Control("stage", get_text("explorer.linear.stage"), tuple(range(n)), n - 1,
                              lambda s: get_text("explorer.linear.elimination.stage_data") if s == 0
                              else get_text("explorer.linear.stage_after", stage=s, total=n - 1)),
                      Control("pivoting", get_text("explorer.linear.elimination.pivot"), choices, choices.index(book_pivoting),
                              names=(get_text("explorer.linear.elimination.pivot_largest"),
                                     get_text("explorer.linear.elimination.pivot_first")))),
            hint=get_text("explorer.linear.elimination.hint"),
            hint_detail=get_text("explorer.linear.elimination.hint_detail"),
            detail=None)

    def state(self, settings: dict) -> EliminationState:
        try:
            M, history = linear_systems.triangularize(self.A, self.b, settings["pivoting"])
        except linear_systems.SingularMatrixError as error:
            return EliminationState(0, settings["pivoting"], ((None, np.column_stack([self.A, self.b])),), None,
                                    str(error))
        stage = min(settings["stage"], len(history) - 1)
        solution = None
        if stage == len(history) - 1:
            n = len(self.b)
            solution = tuple(linear_systems.back_substitution(M[:, :n], M[:, n]))
        return EliminationState(stage, settings["pivoting"], tuple(history), solution)

    def role(self, s: EliminationState, i: int, j: int) -> str:
        """multiplier (stored below the staircase), pivot, updated (this stage), done, or data."""
        if s.stage == 0:
            return "data"
        k = s.stage - 1
        if j < s.stage and i > j:
            return "multiplier" if j == k else "old multiplier"
        if i == k and j == k:
            return "pivot"
        if i > k and j > k:
            return "updated"
        return "done"

    def draw(self, figure, s: EliminationState, chosen: int | None) -> None:
        ax = new_axes(figure, (0.02, 0.02, 0.96, 0.94), labels=False)
        n, M = s.n, s.matrix
        width = n + 1
        colours = {"data": WHITE, "multiplier": GOLD, "old multiplier": GOLD, "pivot": YELLOW, "updated": WHITE,
                   "done": GREY}
        for i in range(n):
            for j in range(width):
                role = self.role(s, i, j)
                x, y = j + (0.35 if j == n else 0), -i
                if role == "pivot":
                    ax.add_patch(FancyBboxPatch((x - 0.42, y - 0.3), 0.84, 0.6, boxstyle="round,pad=0.02",
                                                facecolor="none", edgecolor=YELLOW, linewidth=1.8))
                if chosen == i * width + j:
                    ax.add_patch(FancyBboxPatch((x - 0.45, y - 0.33), 0.9, 0.66, boxstyle="round,pad=0.02",
                                                facecolor=YELLOW, alpha=0.18, edgecolor="none"))
                value = M[i, j]
                text = f"{value:.6g}".replace("-", "−")
                ax.text(x, y, text, ha="center", va="center", fontsize=15 if n <= 4 else 11, color=colours[role],
                        alpha=0.75 if role == "old multiplier" else 1.0,
                        style="italic" if "multiplier" in role else "normal", family="serif")
        ax.plot([n - 0.5 + 0.17] * 2, [0.45, -n + 0.55], color=DARK_GREY, linewidth=1.5)
        for side in (-0.55, width - 0.45 + 0.35):
            ax.plot([side] * 2, [0.45, -n + 0.55], color=GREY, linewidth=1.2)
        if s.stage > 0:
            p, k = s.history[s.stage][0], s.stage - 1
            if p != k:
                ax.annotate("", xy=(-0.75, -k), xytext=(-0.75, -p), arrowprops=dict(arrowstyle="<->", color=YELLOW,
                                                                                 linewidth=1.4))
                ax.text(-0.95, -(k + p) / 2, get_text("explorer.linear.rows_exchange", k=k + 1, p=p + 1), ha="right",
                        va="center", color=YELLOW, fontsize=10)
        if s.solution is not None:
            ax.text(width / 2 - 0.3, -n - 0.1, "x = " + vector(s.solution, 10), ha="center", va="center", color=TEAL,
                    fontsize=14, family="serif")
        ax.set_xlim(-2.6, width + 0.6)
        ax.set_ylim(-n - 0.6, 0.9)

    def hit(self, figure, s: EliminationState, event):
        n, width = s.n, s.n + 1
        cells = [(j + (0.35 if j == n else 0), -i) for i in range(n) for j in range(width)]
        return nearest(figure.axes[0], cells, event, radius=34)

    def readouts(self, s: EliminationState) -> list[Readout]:
        items = []
        if s.stage > 0:
            k = s.stage - 1
            items.append(Readout(get_text("explorer.linear.elimination.pivot_title", stage=s.stage,
                                          row=s.history[s.stage][0] + 1), number(s.matrix[k, k], 8), "chosen"))
        multipliers = s.multipliers()
        if multipliers:
            items.append(Readout(get_text("explorer.linear.elimination.largest_multiplier"),
                                 f"{max(abs(m) for m in multipliers):.6g}", "plain"))
        if s.solution is not None:
            items.append(Readout(get_text("explorer.linear.elimination.x"), vector(s.solution, 12), "rule"))
            if self.exact is not None:
                items.append(Readout(get_text("explorer.linear.elimination.error"), f"max |x<sub>i</sub> − x̄<sub>i</sub>| = "
                                              f"{sci(max(abs(a - b) for a, b in zip(s.solution, self.exact)))}", "error"))
        return items

    def note(self, s: EliminationState) -> str:
        if s.failure:
            return failure_note(s.failure)
        multipliers = s.multipliers()
        largest = max((abs(m) for m in multipliers), default=0.0)
        if s.pivoting == "partial":
            return get_text("explorer.linear.elimination.note_partial")
        return get_text("explorer.linear.elimination.note_none", largest=f"{largest:.3g}")

    def chosen(self, s: EliminationState, index: int) -> Chosen:
        width = s.n + 1
        i, j = divmod(index, width)
        name = f"b<sub>{i + 1}</sub>" if j == s.n else f"a<sub>{i + 1}{j + 1}</sub>"
        role = self.role(s, i, j)
        value = f"{s.matrix[i, j]:.10g}"
        if role in ("multiplier", "old multiplier"):
            stage = j + 1
            B = s.before(stage)
            return Chosen(get_text("explorer.linear.elimination.multiplier_title", i=i + 1, j=j + 1, stage=stage), value,
                          f"m = a<sub>{i + 1}{j + 1}</sub> / a<sub>{j + 1}{j + 1}</sub> = {term(B[i, j], 8)} / "
                          f"{term(B[j, j], 8)}<br>" + get_text("explorer.linear.elimination.multiplier_detail"))
        if role == "updated":
            B, k = s.before(s.stage), s.stage - 1
            m = s.matrix[i, k]
            pivot_name = f"b<sub>{k + 1}</sub>" if j == s.n else f"a<sub>{k + 1}{j + 1}</sub>"
            return Chosen(get_text("explorer.linear.elimination.updated_title", name=name, stage=s.stage), value,
                          f"{name} − m<sub>{i + 1}{k + 1}</sub> {pivot_name} = {term(B[i, j], 8)} − {term(m, 8)} × "
                          f"{term(B[k, j], 8)}")
        if role == "pivot":
            return Chosen(get_text("explorer.linear.elimination.pivot_chosen_title", stage=s.stage), value,
                          get_text("explorer.linear.elimination.pivot_chosen_detail"))
        return Chosen(name, value, get_text("explorer.linear.elimination.data" if role == "data"
                                            else "explorer.linear.elimination.unchanged"))

# ------------------------------------------------------------------------------
# PA = LU: P, A, L and U side by side
# ------------------------------------------------------------------------------
def packed_factors(history, stage: int):
    """P, L, U and the row order after `stage` stages of triangularize: the multipliers kept below the staircase are
    L (they moved with their rows at every exchange), the rest of the matrix is U; P reorders the rows of the identity."""
    M = history[stage][1]
    n = M.shape[0]
    L, U = np.eye(n), M[:, :n].copy()
    for k in range(stage):
        for i in range(k + 1, n):
            L[i, k], U[i, k] = M[i, k], 0.0
    order = list(range(n))
    for k, (p, _) in enumerate(history[1:stage + 1]):
        order[k], order[p] = order[p], order[k]
    return np.eye(n)[order], L, U, order

def lu_cost(n: int, loads: int) -> tuple[int, int]:
    """Operations for `loads` right-hand sides: elimination redone for each, against one factorization and two
    triangular solves per load."""
    return loads * elimination_operations(n), lu_factor_operations(n) + loads * lu_solve_operations(n)

SIZES = (10, 100, 1000, 10000, 100000)
LOADS = (1, 2, 5, 10, 50, 100, 1000)

@dataclass(frozen=True)
class LUState:
    stage: int                               # 0 .. n - 1: stages done; n: the two triangular solves
    P: np.ndarray
    L: np.ndarray
    U: np.ndarray
    order: tuple[int, ...]                   # row i of PA is row order[i] of A
    swap: tuple[int, int] | None             # the exchange made at this stage (k, p), 0-based
    y: tuple[float, ...] | None
    x: tuple[float, ...] | None
    size: int                                # n of a model, for the cost
    loads: int                               # right-hand sides m
    failure: str = ""

class LUExploration(Exploration):
    """PA = LU stage by stage: P, A, L, U side by side, then Ly = Pb and Ux = y; the cost of many loads beside."""

    def __init__(self, case: Case):
        p = case.problem
        self.A, self.b, self.exact, self.n = np.array(p.A, dtype=float), np.array(p.b, dtype=float), p.exact, p.n
        try:
            self.history, self.failure = linear_systems.triangularize(self.A, self.b, "partial")[1], ""
        except linear_systems.SingularMatrixError as error:
            self.history, self.failure = ((None, np.column_stack([self.A, self.b])),), str(error)
        n = self.n

        def stage_text(s: int) -> str:
            if s == 0:
                return get_text("explorer.linear.lu.stage_data")
            return (get_text("explorer.linear.lu.stage_solve") if s == n
                    else get_text("explorer.linear.stage_after", stage=s, total=n - 1))
        super().__init__(
            formula="$PA = LU,\\qquad Ly = Pb,\\qquad Ux = y$",
            controls=(Control("stage", get_text("explorer.linear.stage"), tuple(range(n + 1)), n, stage_text),
                      Control("loads", get_text("explorer.linear.lu.loads"), LOADS, LOADS.index(10),
                              lambda m: get_text("explorer.linear.lu.loads_show", m=m)),
                      Control("size", get_text("explorer.linear.lu.model"), SIZES, SIZES.index(1000), lambda s: f"n = {s:,}")),
            hint=get_text("explorer.linear.lu.hint"),
            hint_detail=get_text("explorer.linear.lu.hint_detail"),
            detail="always",
            detail_caption=get_text("explorer.linear.lu.detail_caption"))

    def state(self, settings: dict) -> LUState:
        last = len(self.history) - 1
        stage = 0 if self.failure else min(settings["stage"], last + 1)
        P, L, U, order = packed_factors(self.history, min(stage, last))
        swap = None
        if 1 <= stage <= last and self.history[stage][0] != stage - 1:
            swap = (stage - 1, self.history[stage][0])
        y = x = None
        if stage == self.n and not self.failure:
            y = linear_systems.forward_substitution(L, P @ self.b)
            x = linear_systems.back_substitution(U, y)
            y, x = tuple(float(v) for v in y), tuple(float(v) for v in x)
        return LUState(stage, P, L, U, tuple(order), swap, y, x, settings["size"], settings["loads"], self.failure)

    def colours(self, s: LUState):
        newest = s.stage - 1 if 1 <= s.stage < self.n else None
        return (lambda i, j: (YELLOW if s.order[i] != i else WHITE) if s.P[i, j] else DARK_GREY,
                lambda i, j: WHITE,
                lambda i, j: GREY if i == j else ((YELLOW if j == newest else GOLD) if j < i and j < s.stage else DARK_GREY),
                lambda i, j: DARK_GREY if j < i else (YELLOW if newest is not None and i == j == newest else WHITE))

    def draw(self, figure, s: LUState, chosen: int | None) -> None:
        ax = new_axes(figure, (0.02, 0.02, 0.96, 0.94), labels=False)
        n = self.n
        lefts = matrix_lefts(n, 4)
        ax.set_xlim(lefts[0] - 2.6, lefts[3] + (n - 1) * CELL + 0.9)
        ax.set_ylim(-n - 1.4, 1.5)
        picked = divmod(chosen, n * n) if chosen is not None else (None, None)
        matrices = (s.P, self.A, s.L, s.U)
        size = entry_size(ax, matrices)
        for k, (M, label, colour_of) in enumerate(zip(matrices, ("P", "A", "L", "U"), self.colours(s), strict=True)):
            cell = divmod(picked[1], n) if picked[0] == k else None
            draw_matrix(ax, M, lefts[k], label, colour_of, cell, size=size)
        for k, sign in ((1, "·"), (2, "="), (3, "·")):
            ax.text(lefts[k] - 0.55 - GAP / 2, -(n - 1) / 2, sign, ha="center", va="center", color=WHITE, fontsize=16)
        if s.swap is not None:
            k, p = s.swap
            ax.text(lefts[0] - 0.9, -(k + p) / 2, get_text("explorer.linear.rows_exchange", k=k + 1, p=p + 1), ha="right",
                    va="center", color=YELLOW, fontsize=10)
        if s.x is not None:
            ax.text(lefts[2], -n - 0.2, "y = " + vector(s.y, 6), ha="left", va="center", color=WHITE, fontsize=12,
                    family="serif")
            ax.text(lefts[2], -n - 0.9, "x = " + vector(s.x, 10), ha="left", va="center", color=TEAL, fontsize=13,
                    family="serif")

    def hit(self, figure, s: LUState, event):
        return nearest(figure.axes[0], matrix_cells(self.n, 4), event, radius=30)

    def readouts(self, s: LUState) -> list[Readout]:
        items = [Readout(get_text("explorer.linear.lu.residual"), sci(float(np.max(np.abs(s.P @ self.A - s.L @ s.U)))), "plain")]
        if s.swap is not None:
            k, p = s.swap
            items.append(Readout(get_text("explorer.linear.lu.swap_title", stage=s.stage, k=k + 1),
                                 get_text("explorer.linear.lu.swap_value", p=p + 1, k=k + 1), "chosen"))
        if s.x is not None:
            items.append(Readout(get_text("explorer.linear.x_from_ly_pb"), vector(s.x, 12), "rule"))
            reference = library.linear_solve(self.A, self.b)
            error = sci(max(abs(a - b) for a, b in zip(s.x, reference)))
            items.append(Readout("numpy.linalg.solve (LAPACK getrf + getrs)",
                                 get_text("explorer.linear.ours_minus_numpy", error=error), "plain"))
        again, once = lu_cost(s.size, s.loads)
        items.append(Readout(get_text("explorer.linear.lu.again_title", m=s.loads, n=f"{s.size:,}"),
                             get_text("explorer.linear.operations", count=f"{again:.3g}"), "plain"))
        items.append(Readout(get_text("explorer.linear.lu.once_title"),
                             get_text("explorer.linear.lu.once_value", count=f"{once:.3g}", ratio=f"{again / once:.3g}"), "rule"))
        return items

    def note(self, s: LUState) -> str:
        if s.failure:
            return failure_note(s.failure)
        if s.stage == 0:
            return get_text("explorer.linear.lu.note_start")
        if s.stage < self.n:
            exchange = (get_text("explorer.linear.lu.exchange_swap", k=s.swap[0] + 1, p=s.swap[1] + 1)
                        if s.swap else get_text("explorer.linear.lu.exchange_none"))
            return get_text("explorer.linear.lu.note_stage", stage=s.stage, exchange=exchange)
        again, once = lu_cost(s.size, s.loads)
        return get_text("explorer.linear.lu.note_solve", m=s.loads, n=f"{s.size:,}", ratio=f"{again / once:.3g}")

    def chosen(self, s: LUState, index: int) -> Chosen:
        n = self.n
        block, rest = divmod(index, n * n)
        i, j = divmod(rest, n)
        if block == 0:
            kind = "p_moved" if s.order[i] != i else "p_same"
            return Chosen(get_text("explorer.linear.lu.p_title", i=i + 1), entry_text(s.P[i, j]),
                          get_text(f"explorer.linear.lu.{kind}", i=i + 1, j=s.order[i] + 1))
        if block == 1:
            return Chosen(f"a<sub>{i + 1}{j + 1}</sub>", f"{self.A[i, j]:.10g}", get_text("explorer.linear.lu.a_detail"))
        if block == 2:
            if i == j:
                return Chosen(f"l<sub>{i + 1}{i + 1}</sub>", "1", get_text("explorer.linear.lu.l_diagonal"))
            if j < i and j < s.stage:
                return Chosen(get_text("explorer.linear.lu.l_multiplier_title", i=i + 1, j=j + 1, stage=j + 1),
                              f"{s.L[i, j]:.10g}", get_text("explorer.linear.lu.l_multiplier_detail"))
            return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", "0",
                          get_text("explorer.linear.lu.l_unused" if j < i else "explorer.linear.l_is_lower"))
        if j < i and j < s.stage:
            return Chosen(f"u<sub>{i + 1}{j + 1}</sub>", "0", get_text("explorer.linear.lu.u_eliminated", stage=j + 1))
        return Chosen(f"u<sub>{i + 1}{j + 1}</sub>", f"{s.U[i, j]:.10g}",
                      get_text("explorer.linear.lu.u_pivot") if i == j
                      else get_text("explorer.linear.lu.u_left", stages=min(s.stage, n - 1)))

    def draw_detail(self, figure, s: LUState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.14, 0.2, 0.83, 0.74))
        style_axes(ax)
        loads = np.array(LOADS, dtype=float)
        ax.loglog(loads, [lu_cost(s.size, int(m))[0] for m in loads], color=RED, linewidth=1.8)
        ax.loglog(loads, [lu_cost(s.size, int(m))[1] for m in loads], color=TEAL, linewidth=1.8)
        again, once = lu_cost(s.size, s.loads)
        ax.scatter([s.loads, s.loads], [again, once], s=40, color=YELLOW, zorder=5, linewidths=0)
        ax.set_xlabel(get_text("explorer.linear.lu.axis_loads"), color=GREY, fontsize=9, labelpad=1)
        ax.tick_params(labelsize=8)

# ------------------------------------------------------------------------------
# Cholesky: A = L L^T
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class CholeskyState:
    columns: int                             # columns of L computed: 0 .. n (n: also the two triangular solves)
    L: np.ndarray | None                     # the whole factor; None when a negative number met a square root
    y: tuple[float, ...] | None
    x: tuple[float, ...] | None
    failure: str = ""                        # "", "zero pivot" or "negative"

class CholeskyExploration(Exploration):
    """A = L Lᵀ column by column; the mouse on an entry of L shows the root or the division that made it."""

    def __init__(self, case: Case):
        p = case.problem
        self.A, self.b, self.exact, self.n = np.array(p.A, dtype=float), np.array(p.b, dtype=float), p.exact, p.n
        self.L, self.failure = None, ""
        try:
            with np.errstate(divide="ignore", invalid="ignore"):
                self.L = linear_systems.cholesky(self.A)
        except ValueError:
            self.failure = "negative"
        if self.L is not None and any(self.L[j, j] == 0 for j in range(self.n)):
            self.failure = "zero pivot"
        n = self.n
        super().__init__(
            formula="$l_{jj} = \\sqrt{a_{jj} - \\sum_{k<j} l_{jk}^2},\\quad "
                    "l_{ij} = \\frac{a_{ij} - \\sum_{k<j} l_{ik}\\,l_{jk}}{l_{jj}}$",
            controls=(Control("columns", get_text("explorer.linear.cholesky.columns"), tuple(range(n + 1)), n,
                              lambda c: get_text("explorer.linear.cholesky.show_alone") if c == 0
                              else (get_text("explorer.linear.cholesky.show_columns", c=c) if c < n
                                    else get_text("explorer.linear.cholesky.show_complete"))),),
            hint=get_text("explorer.linear.cholesky.hint"),
            hint_detail=get_text("explorer.linear.cholesky.hint_detail"))

    def state(self, settings: dict) -> CholeskyState:
        columns = settings["columns"]
        y = x = None
        if columns == self.n and not self.failure:
            y = linear_systems.forward_substitution(self.L, self.b)
            x = linear_systems.back_substitution(self.L.T, y)
            y, x = tuple(float(v) for v in y), tuple(float(v) for v in x)
        return CholeskyState(columns, self.L, y, x, self.failure)

    def draw(self, figure, s: CholeskyState, chosen: int | None) -> None:
        ax = new_axes(figure, (0.02, 0.02, 0.96, 0.94), labels=False)
        n = self.n
        lefts = matrix_lefts(n, 3)
        ax.set_xlim(lefts[0] - 0.9, lefts[2] + (n - 1) * CELL + 0.9)
        ax.set_ylim(-n - 1.2, 1.5)
        picked = divmod(chosen, n * n) if chosen is not None else (None, None)
        newest = s.columns - 1
        size = entry_size(ax, (self.A, self.L if self.L is not None else self.A))

        def l_colour(i, j):
            if j > i:
                return DARK_GREY
            if s.failure == "zero pivot" and i == j and s.L[i, i] == 0 and j < s.columns:
                return RED
            return YELLOW if j == newest else WHITE

        draw_matrix(ax, self.A, lefts[0], "A", lambda i, j: WHITE if j <= i else GREY,
                    divmod(picked[1], n) if picked[0] == 0 else None, size=size)
        if s.L is not None:
            draw_matrix(ax, s.L, lefts[1], "L", l_colour, divmod(picked[1], n) if picked[0] == 1 else None,
                        hidden=lambda i, j: j <= i and j >= s.columns, size=size)
            draw_matrix(ax, s.L.T, lefts[2], "Lᵀ", lambda i, j: l_colour(j, i),
                        divmod(picked[1], n) if picked[0] == 2 else None, hidden=lambda i, j: i <= j and i >= s.columns,
                        size=size)
        ax.text(lefts[1] - 0.55 - GAP / 2, -(n - 1) / 2, "=", ha="center", va="center", color=WHITE, fontsize=16)
        ax.text(lefts[2] - 0.55 - GAP / 2, -(n - 1) / 2, "·", ha="center", va="center", color=WHITE, fontsize=16)
        if s.x is not None:
            ax.text(lefts[1], -n - 0.5, "x = " + vector(s.x, 10), ha="left", va="center", color=TEAL, fontsize=13,
                    family="serif")

    def hit(self, figure, s: CholeskyState, event):
        return nearest(figure.axes[0], matrix_cells(self.n, 3), event, radius=30)

    def readouts(self, s: CholeskyState) -> list[Readout]:
        items = []
        if s.L is not None and s.columns:
            done = [s.L[j, j] for j in range(s.columns)]
            items.append(Readout(get_text("explorer.linear.cholesky.smallest"), f"{min(done):.6g}",
                                 "error" if min(done) == 0 else "plain"))
        if s.x is not None:
            items.append(Readout("max |A − LLᵀ|", sci(float(np.max(np.abs(self.A - s.L @ s.L.T)))), "plain"))
            items.append(Readout(get_text("explorer.linear.x_from_ly_b"), vector(s.x, 12), "rule"))
            reference = library.linear_solve(self.A, self.b)
            error = sci(max(abs(a - b) for a, b in zip(s.x, reference)))
            items.append(Readout("numpy.linalg.solve (LAPACK)", get_text("explorer.linear.ours_minus_numpy", error=error), "plain"))
        n = 1000
        items.append(Readout(get_text("explorer.linear.cholesky.cost_title", n=f"{n:,}"),
                             get_text("explorer.linear.cholesky.cost_value", cholesky=f"{cholesky_factor_operations(n):.3g}",
                                      lu=f"{lu_factor_operations(n):.3g}"), "plain"))
        return items

    def note(self, s: CholeskyState) -> str:
        if s.failure == "negative":
            return get_text("explorer.linear.cholesky.note_negative")
        if s.failure == "zero pivot" and s.columns == self.n:
            return get_text("explorer.linear.cholesky.note_zero")
        return get_text("explorer.linear.cholesky.note_regular")

    def chosen(self, s: CholeskyState, index: int) -> Chosen:
        n = self.n
        block, rest = divmod(index, n * n)
        i, j = divmod(rest, n)
        if block == 2:
            i, j = j, i                                   # an entry of Lᵀ is an entry of L
        if block == 0:
            return Chosen(f"a<sub>{i + 1}{j + 1}</sub>", f"{self.A[i, j]:.10g}",
                          get_text("explorer.linear.cholesky.a_read") if j <= i
                          else get_text("explorer.linear.cholesky.a_mirror", i=i + 1, j=j + 1))
        if s.L is None or j > i:
            return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", "0", get_text("explorer.linear.l_is_lower"))
        if j >= s.columns:
            return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", "·", get_text("explorer.linear.cholesky.l_later", c=j + 1))
        if i == j:
            used = sum(s.L[j, k] ** 2 for k in range(j))
            return Chosen(get_text("explorer.linear.cholesky.l_root_title", j=j + 1), f"{s.L[j, j]:.10g}",
                          f"√(a<sub>{j + 1}{j + 1}</sub> − Σ l<sub>{j + 1}k</sub>²) = √({term(self.A[j, j], 8)} − "
                          f"{term(used, 8)})")
        used = sum(s.L[i, k] * s.L[j, k] for k in range(j))
        return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", f"{s.L[i, j]:.10g}",
                      f"(a<sub>{i + 1}{j + 1}</sub> − Σ l<sub>{i + 1}k</sub> l<sub>{j + 1}k</sub>) / l<sub>{j + 1}{j + 1}</sub>"
                      f" = ({term(self.A[i, j], 8)} − {term(used, 8)}) / {term(s.L[j, j], 8)}")

# ------------------------------------------------------------------------------
# Conditioning: the Hilbert matrices
# ------------------------------------------------------------------------------
HILBERT_SIZES = tuple(range(2, 15))
UNIT_ROUNDOFF = 2.0 ** -53

def hilbert(n: int) -> np.ndarray:
    return np.array([[1 / (i + j + 1) for j in range(n)] for i in range(n)])

@dataclass(frozen=True)
class HilbertRun:
    n: int
    kappa: float                             # κ∞ as our condition_number computes it (itself inexact for n ≥ 12)
    lu: tuple[float, ...]
    cholesky: tuple[float, ...] | None       # None: a negative number under a square root
    numpy: tuple[float, ...]

    @staticmethod
    def error(x) -> float | None:
        return None if x is None else max(abs(v - 1) for v in x)

def hilbert_run(n: int) -> HilbertRun:
    """H_n x = H_n (1, ..., 1) in double by PA = LU, by Cholesky and by numpy.linalg.solve."""
    H = hilbert(n)
    b = H @ np.ones(n)
    P, L, U = linear_systems.lu_decomposition(H)
    lu = tuple(float(v) for v in linear_systems.lu_solve(P, L, U, b))
    try:
        cholesky = tuple(float(v) for v in linear_systems.cholesky_solve(linear_systems.cholesky(H), b))
    except ValueError:
        cholesky = None
    return HilbertRun(n, linear_systems.condition_number(H), lu, cholesky,
                      tuple(float(v) for v in library.linear_solve(H, b)))

SOLVERS = (("PA = LU", "lu", BLUE), ("Cholesky", "cholesky", PURPLE), ("numpy.linalg.solve", "numpy", GREY))

class ConditioningExploration(Exploration):
    """The Hilbert matrices H_2 .. H_14: the error of three direct solvers against κ u."""

    def __init__(self, case: Case):
        self.runs = {n: hilbert_run(n) for n in HILBERT_SIZES}
        start = case.problem.n if case.problem.n in HILBERT_SIZES else 8
        super().__init__(
            formula="$\\frac{\\|\\tilde{x} - \\bar{x}\\|}{\\|\\bar{x}\\|} \\lesssim \\kappa(A)\\,u,\\qquad "
                    "u = 2^{-53} \\approx 1.1 \\times 10^{-16}$",
            controls=(Control("n", get_text("explorer.linear.conditioning.order"), HILBERT_SIZES, HILBERT_SIZES.index(start),
                              lambda n: f"H_{n}, {n} × {n}"),),
            hint=get_text("explorer.linear.conditioning.hint"),
            hint_detail=get_text("explorer.linear.conditioning.hint_detail"))

    def state(self, settings: dict) -> HilbertRun:
        return self.runs[settings["n"]]

    def draw(self, figure, s: HilbertRun, chosen: int | None) -> None:
        ax = new_axes(figure)
        sizes = list(HILBERT_SIZES)
        ax.semilogy(sizes, [self.runs[n].kappa * UNIT_ROUNDOFF for n in sizes], color=RED, linewidth=1.6,
                    linestyle=(0, (5, 4)), label="κ u")
        for k, (label, key, colour) in enumerate(SOLVERS):
            points = [(n, HilbertRun.error(getattr(self.runs[n], key))) for n in sizes]
            points = [(n, max(e, 1e-17)) for n, e in points if e is not None]
            ax.semilogy([p[0] for p in points], [p[1] for p in points], color=colour, linewidth=1.6, marker="o",
                        markersize=4, label=label, zorder=3)
            if chosen is not None and chosen // len(sizes) == k:
                n = sizes[chosen % len(sizes)]
                e = HilbertRun.error(getattr(self.runs[n], key))
                if e is not None:
                    ax.scatter([n], [max(e, 1e-17)], s=90, color=YELLOW, zorder=5, linewidths=0)
        ax.axvline(s.n, color=YELLOW, linewidth=1.0, alpha=0.6, zorder=1)
        ax.axhline(1.0, color=GREY, linewidth=0.8, linestyle=(0, (2, 3)))
        ax.text(sizes[0], 1.6, get_text("explorer.linear.conditioning.no_digit"), color=GREY, fontsize=9)
        ax.set_ylim(1e-17, 1e4)
        ax.set_xlabel(get_text("explorer.linear.conditioning.axis_order"), color=GREY, fontsize=10)
        legend = ax.legend(loc="lower right", frameon=False, fontsize=9)
        for text in legend.get_texts():
            text.set_color(WHITE)

    def hit(self, figure, s: HilbertRun, event):
        sizes = list(HILBERT_SIZES)
        points = []
        for _, key, _ in SOLVERS:
            for n in sizes:
                e = HilbertRun.error(getattr(self.runs[n], key))
                points.append((n, max(e, 1e-17)) if e is not None else (np.nan, np.nan))
        return nearest(figure.axes[0], points, event)

    def readouts(self, s: HilbertRun) -> list[Readout]:
        items = [Readout(f"κ∞(H_{s.n})", f"{s.kappa:.3g}", "plain"),
                 Readout(get_text("explorer.linear.conditioning.digits_lost"),
                         get_text("explorer.linear.conditioning.digits_lost_value", lost=f"{min(16.0, math.log10(s.kappa)):.1f}"),
                         "error")]
        for label, key, _ in SOLVERS:
            e = HilbertRun.error(getattr(s, key))
            if e is None:
                items.append(Readout(label, get_text("explorer.linear.conditioning.stopped_readout"), "error"))
            else:
                digits = 16.0 if e == 0 else max(0.0, -math.log10(e))
                items.append(Readout(label, get_text("explorer.linear.conditioning.solver_value", error=sci(e),
                                                     digits=f"{digits:.0f}"), "rule"))
        return items

    def note(self, s: HilbertRun) -> str:
        lost = min(16.0, math.log10(s.kappa))
        if s.cholesky is None:
            return get_text("explorer.linear.conditioning.note_indefinite", n=s.n)
        return get_text("explorer.linear.conditioning.note_regular", n=s.n, lost=f"{lost:.1f}")

    def chosen(self, s: HilbertRun, index: int) -> Chosen:
        sizes = list(HILBERT_SIZES)
        label, key, _ = SOLVERS[index // len(sizes)]
        run = self.runs[sizes[index % len(sizes)]]
        x = getattr(run, key)
        if x is None:
            return Chosen(f"{label}, H_{run.n}", get_text("explorer.linear.conditioning.stopped"),
                          get_text("explorer.linear.conditioning.stopped_detail"))
        return Chosen(f"{label}, H_{run.n}", sci(HilbertRun.error(x)), "x̃ = " + vector(x[:4], 10) + (" …" if run.n > 4 else ""))
