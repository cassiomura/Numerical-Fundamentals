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
from dataclasses import dataclass

import numpy as np
from matplotlib.patches import FancyBboxPatch

from numerical_fundamentals import library, linear_systems
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers.base import (Chosen, Control, Exploration, Readout, nearest, new_axes, number, sci,
                                                   style_axes, term, vector)
from numerical_fundamentals.palette import BACKGROUND, BLUE, DARK_GREY, GOLD, GREY, PURPLE, RED, TEAL, WHITE, YELLOW
from numerical_fundamentals.records.linear_systems import (cholesky_factor_operations, elimination_operations,
                                                           lu_factor_operations, lu_solve_operations)

CELL = 1.0                                   # data units between two entries of a drawn matrix
GAP = 1.2                                    # between two matrices (room for · or =)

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
            controls=(Control("stage", "Stage", tuple(range(n)), n - 1,
                              lambda s: "the data [A | b]" if s == 0 else f"after stage {s} of {n - 1}"),
                      Control("pivoting", "Pivot", choices, choices.index(book_pivoting),
                              names=("Largest |a|", "First a ≠ 0"))),
            hint="Move the mouse over an entry",
            hint_detail="How it was made appears here: a multiplier m (gold, kept where the zero appears: the L of "
                        "PA = LU) or an entry updated by the pivot row.",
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
                ax.text(-0.95, -(k + p) / 2, f"rows {k + 1} ↔ {p + 1}", ha="right", va="center", color=YELLOW,
                        fontsize=10)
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
            items.append(Readout(f"Pivot of stage {s.stage} (row {s.history[s.stage][0] + 1} before the exchange)",
                                 number(s.matrix[k, k], 8), "chosen"))
        multipliers = s.multipliers()
        if multipliers:
            items.append(Readout("Largest |multiplier| so far", f"{max(abs(m) for m in multipliers):.6g}", "plain"))
        if s.solution is not None:
            items.append(Readout("x by back substitution", vector(s.solution, 12), "rule"))
            if self.exact is not None:
                items.append(Readout("Error", f"max |x<sub>i</sub> − x̄<sub>i</sub>| = "
                                              f"{sci(max(abs(a - b) for a, b in zip(s.solution, self.exact)))}", "error"))
        return items

    def note(self, s: EliminationState) -> str:
        if s.failure:
            return f"Elimination stops: {s.failure}."
        multipliers = s.multipliers()
        largest = max((abs(m) for m in multipliers), default=0.0)
        if s.pivoting == "partial":
            text = ("Partial pivoting takes the largest |a<sub>ik</sub>| of the column as pivot, so every "
                    "|m| ≤ 1: no rounding error is multiplied.")
        else:
            text = (f"Without pivoting the first nonzero entry is the pivot; here the multipliers reach |m| = "
                    f"{largest:.3g}, and each one multiplies the rounding errors of the pivot row.")
        return text

    def chosen(self, s: EliminationState, index: int) -> Chosen:
        width = s.n + 1
        i, j = divmod(index, width)
        name = f"b<sub>{i + 1}</sub>" if j == s.n else f"a<sub>{i + 1}{j + 1}</sub>"
        role = self.role(s, i, j)
        value = f"{s.matrix[i, j]:.10g}"
        if role in ("multiplier", "old multiplier"):
            stage = j + 1
            B = s.before(stage)
            return Chosen(f"m<sub>{i + 1}{j + 1}</sub>, the multiplier of stage {stage}", value,
                          f"m = a<sub>{i + 1}{j + 1}</sub> / a<sub>{j + 1}{j + 1}</sub> = {term(B[i, j], 8)} / "
                          f"{term(B[j, j], 8)}<br>kept where the zero appears: an entry of L")
        if role == "updated":
            B, k = s.before(s.stage), s.stage - 1
            m = s.matrix[i, k]
            pivot_name = f"b<sub>{k + 1}</sub>" if j == s.n else f"a<sub>{k + 1}{j + 1}</sub>"
            return Chosen(f"{name}, updated at stage {s.stage}", value,
                          f"{name} − m<sub>{i + 1}{k + 1}</sub> {pivot_name} = {term(B[i, j], 8)} − {term(m, 8)} × "
                          f"{term(B[k, j], 8)}")
        if role == "pivot":
            return Chosen(f"The pivot of stage {s.stage}", value, "Each row below loses m times this row.")
        return Chosen(name, value, "The data." if role == "data" else "Not changed by this stage.")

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
                return "the data: P = I, L = I, U = A"
            return "solve: Ly = Pb, then Ux = y" if s == n else f"after stage {s} of {n - 1}"
        super().__init__(
            formula="$PA = LU,\\qquad Ly = Pb,\\qquad Ux = y$",
            controls=(Control("stage", "Stage", tuple(range(n + 1)), n, stage_text),
                      Control("loads", "Loads", LOADS, LOADS.index(10), lambda m: f"m = {m} right-hand sides"),
                      Control("size", "Model", SIZES, SIZES.index(1000), lambda s: f"n = {s:,}")),
            hint="Move the mouse over an entry of P, A, L or U",
            hint_detail="P: which row of A comes to each place. L: the multipliers (gold; yellow the newest). U: what "
                        "elimination has left so far, its pivot boxed.",
            detail="always",
            detail_caption="Operations against the number of right-hand sides m, for the model size n: elimination redone "
                           "for each b (red) against one factorization plus two triangular solves per b (teal).")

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
            ax.text(lefts[0] - 0.9, -(k + p) / 2, f"rows {k + 1} ↔ {p + 1}", ha="right", va="center", color=YELLOW,
                    fontsize=10)
        if s.x is not None:
            ax.text(lefts[2], -n - 0.2, "y = " + vector(s.y, 6), ha="left", va="center", color=WHITE, fontsize=12,
                    family="serif")
            ax.text(lefts[2], -n - 0.9, "x = " + vector(s.x, 10), ha="left", va="center", color=TEAL, fontsize=13,
                    family="serif")

    def hit(self, figure, s: LUState, event):
        return nearest(figure.axes[0], matrix_cells(self.n, 4), event, radius=30)

    def readouts(self, s: LUState) -> list[Readout]:
        items = [Readout("max |PA − LU| at this stage", sci(float(np.max(np.abs(s.P @ self.A - s.L @ s.U)))), "plain")]
        if s.swap is not None:
            k, p = s.swap
            items.append(Readout(f"Stage {s.stage}: largest |a| of column {k + 1}", f"row {p + 1}: rows {k + 1} ↔ {p + 1}",
                                 "chosen"))
        if s.x is not None:
            items.append(Readout("x from Ly = Pb, Ux = y", vector(s.x, 12), "rule"))
            reference = library.linear_solve(self.A, self.b)
            items.append(Readout("numpy.linalg.solve (LAPACK getrf + getrs)",
                                 f"ours − numpy = {sci(max(abs(a - b) for a, b in zip(s.x, reference)))}", "plain"))
        again, once = lu_cost(s.size, s.loads)
        items.append(Readout(f"m = {s.loads}, n = {s.size:,}: elimination for each b", f"{again:.3g} operations", "plain"))
        items.append(Readout("PA = LU once, then two triangular solves per b",
                             f"{once:.3g} operations, {again / once:.3g}× fewer", "rule"))
        return items

    def note(self, s: LUState) -> str:
        if s.failure:
            return f"Elimination stops: {s.failure}."
        if s.stage == 0:
            return ("PA = LU starts as I·A = I·A. Each stage picks the pivot, the largest |a| of the column; if it is "
                    "not on the diagonal its row is exchanged in U, in P and in the multipliers already in L. The "
                    "multipliers go into L, and U becomes one column more triangular.")
        if s.stage < self.n:
            exchange = (f"rows {s.swap[0] + 1} and {s.swap[1] + 1} change places, in P as well"
                        if s.swap else "the pivot is already on the diagonal, no exchange")
            return (f"Stage {s.stage}: {exchange}. The identity PA = LU holds after every stage, not only at the end: "
                    "L collects what elimination subtracted, U what it left.")
        again, once = lu_cost(s.size, s.loads)
        return (f"Factored once, each new right-hand side costs only Ly = Pb and Ux = y, 2n² − n operations, instead of a "
                f"whole elimination. For m = {s.loads} loads and n = {s.size:,}: {again / once:.3g} times fewer "
                "operations. A finite element solver factors K once for all its load cases.")

    def chosen(self, s: LUState, index: int) -> Chosen:
        n = self.n
        block, rest = divmod(index, n * n)
        i, j = divmod(rest, n)
        if block == 0:
            moved = s.order[i] != i
            return Chosen(f"P, row {i + 1}", entry_text(s.P[i, j]),
                          f"Row {i + 1} of PA is row {s.order[i] + 1} of A" + (": moved there by a pivot choice." if moved
                                                                               else "."))
        if block == 1:
            return Chosen(f"a<sub>{i + 1}{j + 1}</sub>", f"{self.A[i, j]:.10g}", "The data: P only reorders its rows.")
        if block == 2:
            if i == j:
                return Chosen(f"l<sub>{i + 1}{i + 1}</sub>", "1", "L has a unit diagonal.")
            if j < i and j < s.stage:
                return Chosen(f"l<sub>{i + 1}{j + 1}</sub>, a multiplier of stage {j + 1}", f"{s.L[i, j]:.10g}",
                              "u<sub>ik</sub> / u<sub>kk</sub> when column k was eliminated; it moves with its row when a "
                              "later stage exchanges rows.")
            return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", "0", "Not used yet." if j < i else "L is lower triangular.")
        if j < i and j < s.stage:
            return Chosen(f"u<sub>{i + 1}{j + 1}</sub>", "0", f"Eliminated at stage {j + 1}: the multiplier went into L.")
        return Chosen(f"u<sub>{i + 1}{j + 1}</sub>", f"{s.U[i, j]:.10g}",
                      "A pivot: the diagonal of U." if i == j else f"What elimination has left after {min(s.stage, n - 1)} "
                                                                    "stages.")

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
        ax.set_xlabel("right-hand sides m", color=GREY, fontsize=9, labelpad=1)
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
            controls=(Control("columns", "Columns", tuple(range(n + 1)), n,
                              lambda c: "A alone" if c == 0 else (f"columns 1 to {c} of L" if c < n
                                                                  else "L complete: Ly = b, Lᵀx = y")),),
            hint="Move the mouse over an entry of L",
            hint_detail="Only the lower half of A is read (white); the upper half is its mirror (grey). The newest column "
                        "of L is yellow.")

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
            items.append(Readout("Smallest diagonal entry of L so far", f"{min(done):.6g}",
                                 "error" if min(done) == 0 else "plain"))
        if s.x is not None:
            items.append(Readout("max |A − LLᵀ|", sci(float(np.max(np.abs(self.A - s.L @ s.L.T)))), "plain"))
            items.append(Readout("x from Ly = b, Lᵀx = y", vector(s.x, 12), "rule"))
            reference = library.linear_solve(self.A, self.b)
            items.append(Readout("numpy.linalg.solve (LAPACK)", f"ours − numpy = "
                                 f"{sci(max(abs(a - b) for a, b in zip(s.x, reference)))}", "plain"))
        n = 1000
        items.append(Readout(f"For n = {n:,}: Cholesky against PA = LU",
                             f"{cholesky_factor_operations(n):.3g} against {lu_factor_operations(n):.3g} operations", "plain"))
        return items

    def note(self, s: CholeskyState) -> str:
        if s.failure == "negative":
            return ("A negative number under a square root: A is not positive definite (a stiffness matrix with a wrong "
                    "sign, or one so ill-conditioned that rounding made it indefinite). Cholesky cannot go on.")
        if s.failure == "zero pivot" and s.columns == self.n:
            return ("The last diagonal entry is √0 = 0: A is singular. Without supports the chain moves as a rigid body, "
                    "so A x = b has no unique solution; a finite element solver stops here with a zero pivot, a singular "
                    "matrix or rigid body motion.")
        return ("Column by column: each diagonal entry is the square root of what the earlier columns leave of a_jj, and "
                "positive definiteness keeps it positive. No pivoting and no P, half the work of PA = LU, and only the "
                "lower half of A is read; then Ly = b and Lᵀx = y.")

    def chosen(self, s: CholeskyState, index: int) -> Chosen:
        n = self.n
        block, rest = divmod(index, n * n)
        i, j = divmod(rest, n)
        if block == 2:
            i, j = j, i                                   # an entry of Lᵀ is an entry of L
        if block == 0:
            return Chosen(f"a<sub>{i + 1}{j + 1}</sub>", f"{self.A[i, j]:.10g}",
                          "Read by Cholesky." if j <= i else f"Never read: it equals a<sub>{j + 1}{i + 1}</sub>.")
        if s.L is None or j > i:
            return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", "0", "L is lower triangular.")
        if j >= s.columns:
            return Chosen(f"l<sub>{i + 1}{j + 1}</sub>", "·", f"Computed with column {j + 1}.")
        if i == j:
            used = sum(s.L[j, k] ** 2 for k in range(j))
            return Chosen(f"l<sub>{j + 1}{j + 1}</sub>, a square root", f"{s.L[j, j]:.10g}",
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
            controls=(Control("n", "Order", HILBERT_SIZES, HILBERT_SIZES.index(start), lambda n: f"H_{n}, {n} × {n}"),),
            hint="Move the mouse over a point",
            hint_detail="Each point is the error max |x̃ᵢ − 1| of one solver on H_n x = H_n (1, …, 1); the red dashed line "
                        "is κ u, what rounding the data can cause.")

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
        ax.text(sizes[0], 1.6, "no correct digit left", color=GREY, fontsize=9)
        ax.set_ylim(1e-17, 1e4)
        ax.set_xlabel("order n of the Hilbert matrix", color=GREY, fontsize=10)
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
                 Readout("Digits lost, about log₁₀ κ", f"{min(16.0, math.log10(s.kappa)):.1f} of 16", "error")]
        for label, key, _ in SOLVERS:
            e = HilbertRun.error(getattr(s, key))
            if e is None:
                items.append(Readout(label, "stopped: a negative number under a square root", "error"))
            else:
                digits = 16.0 if e == 0 else max(0.0, -math.log10(e))
                items.append(Readout(label, f"error {sci(e)}, about {digits:.0f} correct digits", "rule"))
        return items

    def note(self, s: HilbertRun) -> str:
        lost = min(16.0, math.log10(s.kappa))
        if s.cholesky is None:
            return (f"H_{s.n} is positive definite in exact arithmetic, but rounding its entries made it indefinite: "
                    "Cholesky meets a negative number under a square root and stops. LU and numpy.linalg.solve still "
                    "return numbers, with no correct digit. The matrix, not the method, is the problem.")
        return (f"H_{s.n} is symmetric positive definite, like a stiffness matrix, and all three solvers are backward "
                f"stable: they lose about log₁₀ κ = {lost:.1f} of the 16 digits together, the method is not to blame. "
                "A stiffness matrix gets here with a penalty far stiffer than the structure, with very stiff and very soft "
                "parts side by side, or as the mesh is refined (κ grows like h⁻²).")

    def chosen(self, s: HilbertRun, index: int) -> Chosen:
        sizes = list(HILBERT_SIZES)
        label, key, _ = SOLVERS[index // len(sizes)]
        run = self.runs[sizes[index % len(sizes)]]
        x = getattr(run, key)
        if x is None:
            return Chosen(f"{label}, H_{run.n}", "stopped", "A negative number under a square root.")
        return Chosen(f"{label}, H_{run.n}", sci(HilbertRun.error(x)), "x̃ = " + vector(x[:4], 10) + (" …" if run.n > 4 else ""))
