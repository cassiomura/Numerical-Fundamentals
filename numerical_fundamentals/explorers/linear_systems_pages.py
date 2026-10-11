# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                       Title: linear_systems_pages.py
# ==============================================================================
"""
Chapter 1, Linear systems: the laboratories of its fundamentals pages, without Qt (explorers/lab.py).

- PivotingLab (LU with pivoting): elimination one action at a time on [A | b]: choose the pivot, swap the rows,
  eliminate, identify L and U, the two substitutions, then other right-hand sides with the same factors. Three
  examples: a zero first pivot (the exchange is needed to start), a pivot of 10^-17 (with and without partial
  pivoting: a well-conditioned system that elimination without exchanges gets wrong) and a 3 x 3 with an exchange at
  its second column.
- CholeskyLab: A = L L^T column by column on a positive definite matrix, on a symmetric indefinite one (a negative
  number under a root, yet a nonsingular matrix) and on a semidefinite one (a zero under the last root); the entry
  under the mouse shows the root or the division that made it, and its mirror in L^T.
- SensitivityLab (conditioning): the family A(eps) with x* = (1, 1) again, the perturbation of b now turned in every
  direction: the circle of relative changes of the data and its image, the changes of the solution. The amplification
  depends on the direction; kappa_2 is its largest value.
- HilbertLab (conditioning, advanced): H_n x = b with the reference x = (1, ..., 1), n = 2 .. 14, by PA = LU and by
  Cholesky: the scaled residual stays at rounding level while the relative error grows with kappa_2.

Every number comes from the cores of linear_systems.py. The stages of an elimination are read from the history of
linear_systems.triangularize; a Cholesky factorization that fails is followed with the same cores, column by column,
to show where it stopped (cholesky_progress).
"""
import math
from dataclasses import dataclass

import numpy as np

from numerical_fundamentals import linear_systems
from numerical_fundamentals.explorers.base import Control, nearest
from numerical_fundamentals.explorers.integration import HOVER_BOX, drawn, sub
from numerical_fundamentals.explorers.lab import LEGEND_INK, Action, Lab, Metric, box, lab_axes
from numerical_fundamentals.explorers.linear_systems import (MACHINE_EPSILON, Factors, Grid, Sheet, Words, cholesky_factors, column, family,
                                                             lu_factors, lu_steps, num, pair, percent, quality, quality_text, table)
from numerical_fundamentals.i18n import get_text
from numerical_fundamentals.palette import BLUE, CARD, DARK_GREY, GOLD, GREY, RED, SLATE, TEAL, WHITE, YELLOW

# ------------------------------------------------------------------------------
# Elimination read stage by stage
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

def unpivoted_factors(A):
    """PA = LU as elimination without pivoting leaves it (the first nonzero entry of each column as pivot)."""
    history = linear_systems.triangularize(A, np.zeros(len(A)), "none")[1]
    return packed_factors(history, len(A) - 1)[:3]

def events(history) -> list[tuple[str, int]]:
    """The actions of an elimination, in order: (kind, column), read from the history of triangularize."""
    steps = [("observe", 0)]
    for k, (p, _matrix) in enumerate(history[1:]):
        steps.append(("pivot", k))
        if p != k:
            steps.append(("swap", k))
        steps.append(("eliminate", k))
    last = len(history) - 1
    return steps + [("factors", last), ("forward", last), ("back", last)]

PIVOT_EXAMPLES = {
    "zero": (np.array([[0.0, 2.0], [1.0, 3.0]]), (1.0, 1.0)),
    "tiny": (np.array([[1e-17, 1.0], [1.0, 1.0]]), (1.0, 1.0)),
    "three": (np.array([[4.0, 2.0, 3.0], [4.0, 3.0, 1.0], [2.0, 5.0, 1.0]]), (1.0, 1.0, 1.0)),
}
PIVOT_BOOK = {"zero": np.array([2.0, 4.0]), "tiny": np.array([1.0, 2.0]), "three": np.array([9.0, 8.0, 8.0])}
OTHER_SOLUTIONS = {2: ((2.0, -1.0), (0.0, 3.0)), 3: ((2.0, -1.0, 0.0), (0.0, 3.0, -2.0))}    # the next right-hand sides: b = A x

@dataclass(frozen=True)
class PivotState:
    example: str
    pivoting: str
    A: np.ndarray
    b: np.ndarray
    reference: tuple[float, ...] | None     # the solution b was built from (None for the tiny pivot's second loads)
    step: int
    steps: tuple
    matrix: np.ndarray                      # [A | b] as the action leaves it
    stages: int                             # columns already eliminated
    pivot_row: int | None                   # the row chosen at this column (before the exchange)
    order: tuple[int, ...]                  # row i of PA is row order[i] of A
    L: np.ndarray
    U: np.ndarray | None                    # once the elimination is complete
    y: np.ndarray | None
    x: np.ndarray | None
    largest: float                          # the largest |multiplier| so far
    check: float | None                     # max |PA - LU|
    kappa: float
    eta: tuple | None
    factorizations: int
    solved: int
    load: int

    @property
    def event(self) -> tuple[str, int]:
        return self.steps[self.step]

    @property
    def ended(self) -> bool:
        return self.step == len(self.steps) - 1

    @property
    def n(self) -> int:
        return len(self.A)

class PivotingLab(Lab):
    """PA = LU one action at a time: choose the pivot, swap, eliminate, identify the factors, substitute, reuse."""

    def __init__(self):
        keys = tuple(PIVOT_EXAMPLES)
        self.controls = (
            Control("example", "", keys, 0, names=tuple(get_text(f"lab.piv.example.{k}") for k in keys)),
            Control("partial", get_text("lab.piv.partial"), (False, True), 1, check=True, tip=get_text("lab.piv.partial_tip")))
        self.actions = (Action("back", get_text("lab.piv.back"), get_text("lab.piv.back_tip")),
                        Action("next", get_text("lab.piv.next"), get_text("lab.piv.next_tip")),
                        Action("other", get_text("lab.piv.other"), get_text("lab.piv.other_tip")))
        self.data = {"step": 0, "load": 0}
        self.height = 250
        self.commands_below = True
        self.stretch = False
        self.keepers = {"partial": lu_factors(), "none": Factors(unpivoted_factors, lu_steps)}
        self.sheet: Sheet | None = None

    def height_for(self, width: int) -> int:
        return self.height if width >= 700 else 330

    def state(self, settings: dict) -> PivotState:
        example, pivoting = settings["example"], "partial" if settings["partial"] else "none"
        A, first = PIVOT_EXAMPLES[example]
        n, load = len(A), settings["load"]
        if load == 0:
            b, reference = PIVOT_BOOK[example], first
        else:
            reference = OTHER_SOLUTIONS[n][load - 1]
            b = A @ np.array(reference)
        M, history = linear_systems.triangularize(A, b, pivoting)
        steps = tuple(events(history))
        step = min(settings["step"], len(steps) - 1)
        kind, k = steps[step]
        stages = {"observe": 0, "pivot": k, "swap": k, "eliminate": k + 1}.get(kind, n - 1)
        matrix = history[stages][1].copy()
        pivot_row = None
        if kind in ("pivot", "swap"):
            pivot_row = history[k + 1][0]
        if kind == "swap":
            matrix[[k, pivot_row]] = matrix[[pivot_row, k]]
        _P, L, U, order = packed_factors(history, stages)
        if kind == "swap":
            order[k], order[pivot_row] = order[pivot_row], order[k]
            L = np.eye(n)
            for j in range(stages):
                L[j + 1:, j] = matrix[j + 1:, j]
        multipliers = [abs(matrix[i, j]) for j in range(stages) for i in range(j + 1, n)]
        keeper = self.keepers[pivoting]
        y = x = check = eta = None
        complete = kind in ("factors", "forward", "back")
        if complete:
            P, L, U = keeper.of(A)
            order = [int(np.argmax(row)) for row in P]
            check = float(np.max(np.abs(P @ A - L @ U)))
        else:
            keeper.forget()
        if kind in ("forward", "back"):
            y, x = keeper.solve(A, b)
            x = x if kind == "back" else None
            eta = quality(A, x, b) if x is not None else None
        return PivotState(example, pivoting, A, b, reference, step, steps, matrix, stages, pivot_row, tuple(order), L,
                          U if complete else None, y, x, max(multipliers, default=0.0), check, linear_systems.condition_number(A),
                          eta, keeper.factorizations, keeper.solved, load)

    def adjust(self, settings: dict, key: str, old) -> dict:
        return settings | {"step": 0, "load": 0}

    def act(self, key: str, s: PivotState, settings: dict) -> dict:
        if key == "next":
            return settings | {"step": min(s.step + 1, len(s.steps) - 1)}
        if key == "back":
            return settings | {"step": max(s.step - 1, 0), "load": 0}
        if key == "other":
            return settings | {"load": (s.load + 1) % (len(OTHER_SOLUTIONS[s.n]) + 1)}
        return settings

    def enabled(self, key: str, s: PivotState) -> bool:
        return {"next": not s.ended, "back": s.step > 0, "other": s.ended}[key]

    def naming(self, key: str, s: PivotState) -> str:
        if key != "next":
            return ""
        return get_text("lab.piv.next.done") if s.ended else get_text(f"lab.piv.next.{s.steps[s.step + 1][0]}")

    def press(self, key: str, s: PivotState, settings: dict) -> dict | None:
        if key in ("left", "right"):
            return self.act("next" if key == "right" else "back", s, settings)
        return None

    # ------------------------------------------------------------------ drawing
    def draw(self, figure, s: PivotState, hovered) -> None:
        (ax,) = lab_axes(figure, [(0.01, 0.02, 0.98, 0.96)], CARD)
        self.sheet = sheet = Sheet(ax)
        kind, k = s.event
        n = s.n
        complete = s.U is not None
        candidates = frozenset((i, k) for i in range(k, n)) if kind == "pivot" else frozenset()
        swapped = frozenset((i, j) for i in (k, s.pivot_row) for j in range(n + 1)) if kind == "swap" else frozenset()

        def ink(i: int, j: int) -> str:
            if kind == "pivot" and (i, j) == (s.pivot_row, k):
                return YELLOW
            if j < s.stages and i > j:
                return GOLD                                     # a multiplier, kept where its zero appeared
            if kind == "eliminate" and i > k and j > k:
                return WHITE
            if kind == "eliminate" and (i, j) == (k, k):
                return YELLOW
            return WHITE if kind in ("observe", "pivot", "swap") else GREY
        sheet.text(10, 16, get_text("lab.piv.title.system" if not complete else "lab.piv.title.data"), GREY, 10)
        if complete:
            left = [Grid("A", table(s.A), "A ="), Grid("b", column(s.b), "b =", YELLOW if s.load else WHITE)]
        else:
            left = [Grid("M", table(s.matrix), "", ink, candidates | swapped, bar=n)]
        permutation = np.eye(n)[list(s.order)]
        moved = any(i != row for i, row in enumerate(s.order))
        factors = [Grid("P", table(permutation), "P =", lambda i, j: (YELLOW if moved and s.order[i] != i else WHITE)
                        if permutation[i, j] else DARK_GREY),
                   Grid("L", table(s.L), "L =", lambda i, j: GOLD if i > j and j < s.stages else (WHITE if i == j else DARK_GREY))]
        if complete:
            factors.append(Grid("U", table(s.U), "U =", lambda i, j: WHITE if j >= i else DARK_GREY))
        y = sheet.row(10, 32, left + [Words("    ")] + factors, 12.0) + 16
        items = []
        if s.y is not None:
            items.append(Grid("y", column(s.y), "Ly = Pb:  y =", YELLOW if s.x is None else WHITE))
        if s.x is not None:
            items.append(Grid("x", column(s.x), "Ux = y:  x =", BLUE))
        if items:
            sheet.row(10, y, items, 12.0)

    # ------------------------------------------------------------------ reading
    def metrics(self, s: PivotState) -> list[Metric]:
        items = []
        if s.stages:
            items.append(Metric(get_text("lab.piv.metric.multiplier"), num(s.largest, 3), "error" if s.largest > 1e6 else "plain",
                                get_text("lab.piv.metric.multiplier_tip")))
        if s.check is not None:
            items.append(Metric("max |PA − LU|", "0" if s.check == 0 else drawn(s.check, 2), "plain", get_text("lab.piv.metric.check_tip")))
        if s.x is not None:
            items.append(Metric(get_text("lab.piv.metric.eta"), quality_text(*s.eta), "error" if (s.eta[0] or 0) > 1e-8 else "ok",
                                get_text("lab.piv.metric.eta_tip")))
            items.append(Metric("κ₂(A)", num(s.kappa, 3), "plain", get_text("lab.piv.metric.kappa_tip")))
        return items

    def wrong(self, s: PivotState) -> bool:
        return s.x is not None and s.reference is not None and max(abs(v - r) for v, r in zip(s.x, s.reference, strict=True)) > 1e-8

    def note(self, s: PivotState) -> str:
        kind, k = s.event
        if kind == "observe":
            return get_text(f"lab.piv.note.observe.{s.example}")
        if kind == "pivot":
            value = num(s.matrix[s.pivot_row, k], 3)
            return get_text(f"lab.piv.note.pivot.{s.pivoting}", column=k + 1, value=value, row=s.pivot_row + 1)
        if kind == "swap":
            return get_text("lab.piv.note.swap", k=k + 1, p=s.pivot_row + 1)
        if kind == "eliminate":
            multipliers = ", ".join(num(s.matrix[i, k], 3) for i in range(k + 1, s.n))
            return get_text("lab.piv.note.eliminate", m=multipliers, column=k + 1)
        if kind == "factors":
            return get_text("lab.piv.note.factors")
        if kind == "forward":
            return get_text("lab.piv.note.forward")
        if self.wrong(s):
            return get_text("lab.piv.note.unstable", x=pair(s.x), reference=pair(s.reference), m=num(s.largest, 3), kappa=num(s.kappa, 3))
        if s.solved > 1:
            return get_text("lab.piv.note.reuse", f=s.factorizations, s=s.solved)
        return get_text("lab.piv.note.back", x=pair(s.x))

    def caption(self, s: PivotState) -> str:
        return get_text("lab.piv.caption")

# ------------------------------------------------------------------------------
# Cholesky, column by column, where it works and where it stops
# ------------------------------------------------------------------------------
def cholesky_progress(A):
    """
    A = L L^T followed with the cores as far as it goes: L (complete, or its columns before the one that failed), the
    number under each square root, and the column whose root is not of a positive number (None when every one is).
    Row j of L solves L_j l = a_j by forward substitution (the same operations, in the same order, as the columns of
    linear_systems.cholesky), so the two agree to the last bit where both exist.
    """
    A = np.array(A, dtype=float)
    n = len(A)
    L = np.zeros((n, n))
    radicands: list[float] = []
    failed = None
    for j in range(n):
        width = j if failed is None else failed
        row = linear_systems.forward_substitution(L[:width, :width], A[j, :width]) if width else np.zeros(0)
        L[j, :width] = row
        if failed is not None:
            continue
        radicand = float(A[j, j] - sum(v * v for v in row))
        radicands.append(radicand)
        if radicand <= 0:
            failed = j
        else:
            L[j, j] = math.sqrt(radicand)
    return L, radicands, failed

def second_difference(n: int, free: bool = False) -> np.ndarray:
    """tridiag(-1, 2, -1); with free ends the corner entries are 1 and every row sums to zero."""
    K = 2.0 * np.eye(n) - np.eye(n, k=1) - np.eye(n, k=-1)
    if free:
        K[0, 0] = K[n - 1, n - 1] = 1.0
    return K

CHOLESKY_EXAMPLES = {
    "definite": (second_difference(4), np.array([1.0, 0.0, 0.0, 1.0])),
    "indefinite": (np.array([[4.0, 2.0, 2.0], [2.0, 2.0, 3.0], [2.0, 3.0, 1.0]]), np.array([8.0, 7.0, 6.0])),
    "semidefinite": (second_difference(4, free=True), np.array([-1.0, 0.0, 0.0, 1.0])),
}

@dataclass(frozen=True)
class CholeskyState:
    example: str
    A: np.ndarray
    b: np.ndarray
    L: np.ndarray
    radicands: tuple[float, ...]
    failed: int | None
    step: int                               # columns computed (the failing one counts as tried); then the two solves
    last: int                               # the last step of this example
    y: np.ndarray | None
    x: np.ndarray | None
    check: float | None                     # max |A - L L^T|
    lu: np.ndarray | None                   # the solution by PA = LU where Cholesky stopped and A is nonsingular

    @property
    def n(self) -> int:
        return len(self.A)

    @property
    def columns(self) -> int:
        """Columns of L on screen."""
        return min(self.step, self.n if self.failed is None else self.failed)

    @property
    def stopped(self) -> bool:
        return self.failed is not None and self.step > self.failed

class CholeskyLab(Lab):
    """A = L L^T column by column; a matrix that is not positive definite stops it, and the reason is shown."""

    def __init__(self):
        keys = tuple(CHOLESKY_EXAMPLES)
        self.controls = (Control("example", "", keys, 0, names=tuple(get_text(f"lab.chol.example.{k}") for k in keys)),)
        self.actions = (Action("back", get_text("lab.piv.back"), get_text("lab.piv.back_tip")),
                        Action("next", get_text("lab.piv.next"), get_text("lab.piv.next_tip")))
        self.data = {"step": 0}
        self.height = 300
        self.commands_below = True
        self.stretch = False
        self.keeper = cholesky_factors()
        self.sheet: Sheet | None = None

    def height_for(self, width: int) -> int:
        return self.height if width >= 700 else 360

    def state(self, settings: dict) -> CholeskyState:
        example = settings["example"]
        A, b = CHOLESKY_EXAMPLES[example]
        n = len(A)
        L, radicands, failed = cholesky_progress(A)
        last = n + 2 if failed is None else failed + 1
        step = min(settings["step"], last)
        y = x = check = lu = None
        if failed is None and step >= n:
            L = self.keeper.of(A)                               # the core's factor, whole
            check = float(np.max(np.abs(A - L @ L.T)))
            if step > n:
                y, x = self.keeper.solve(A, b)
                x = x if step == n + 2 else None
        if failed is not None and step > failed:
            P, lower, upper = linear_systems.lu_decomposition(A)
            if all(upper[k, k] != 0 for k in range(n)):
                lu = linear_systems.lu_solve(P, lower, upper, b)
        return CholeskyState(example, A, b, L, tuple(radicands), failed, step, last, y, x, check, lu)

    def adjust(self, settings: dict, key: str, old) -> dict:
        return settings | {"step": 0}

    def act(self, key: str, s: CholeskyState, settings: dict) -> dict:
        return settings | {"step": min(s.step + 1, s.last) if key == "next" else max(s.step - 1, 0)}

    def enabled(self, key: str, s: CholeskyState) -> bool:
        return s.step < s.last if key == "next" else s.step > 0

    def naming(self, key: str, s: CholeskyState) -> str:
        if key != "next":
            return ""
        if s.step >= s.last:
            return get_text("lab.chol.next.stopped" if s.failed is not None else "lab.piv.next.done")
        if s.step < s.n:
            return get_text("lab.chol.next.column", j=s.step + 1)
        return get_text("lab.chol.next.forward" if s.step == s.n else "lab.chol.next.back")

    def press(self, key: str, s: CholeskyState, settings: dict) -> dict | None:
        if key in ("left", "right"):
            return self.act("next" if key == "right" else "back", s, settings)
        return None

    def hit(self, figure, s: CholeskyState, event):
        found = self.sheet.under(event) if self.sheet is not None else None
        return found if found is not None and found[0] in ("A", "L", "Lt") else None

    def entry(self, s: CholeskyState, hovered):
        """(i, j) of L for the entry under the mouse, when it has been computed."""
        if hovered is None:
            return None
        name, i, j = hovered
        if name == "Lt":
            i, j = j, i
        if name == "A":
            i, j = max(i, j), min(i, j)
        return (i, j) if j <= i and j < s.columns else None

    def draw(self, figure, s: CholeskyState, hovered) -> None:
        (ax,) = lab_axes(figure, [(0.01, 0.02, 0.98, 0.96)], CARD)
        self.sheet = sheet = Sheet(ax)
        n, shown = s.n, s.columns
        chosen = self.entry(s, hovered)
        hidden = frozenset((i, j) for j in range(shown, n) for i in range(j, n))
        special = {}
        if s.stopped:
            j = s.failed
            hidden = hidden - {(j, j)}
            special[(j, j)] = (f"√({num(s.radicands[j], 3)})", RED)
        newest = shown - 1 if 0 < s.step <= n and not s.stopped else None

        def ink(i: int, j: int) -> str:
            if j > i:
                return DARK_GREY
            return YELLOW if j == newest else WHITE
        marked_l = frozenset({chosen}) if chosen else frozenset()
        marked_t = frozenset({(chosen[1], chosen[0])}) if chosen else frozenset()
        marked_a = frozenset({chosen, (chosen[1], chosen[0])}) if chosen else frozenset()
        sheet.text(10, 16, "A = LLᵀ", WHITE, 12, "bold")
        items = [Grid("A", table(s.A), "A =", lambda i, j: WHITE if j <= i else GREY, marked_a),
                 Grid("L", table(s.L), "L =", ink, marked_l, hidden, special),
                 Grid("Lt", table(s.L.T), "Lᵀ =", lambda i, j: ink(j, i), marked_t, frozenset((j, i) for i, j in hidden),
                      {(j, i): value for (i, j), value in special.items()})]
        y = sheet.row(10, 32, items, 11.5) + 12
        solves = []
        if s.y is not None:
            solves = [Grid("b", column(s.b), "b ="), Grid("y", column(s.y), "Ly = b:  y =", YELLOW if s.x is None else WHITE)]
        if s.x is not None:
            solves.append(Grid("x", column(s.x), "Lᵀx = y:  x =", BLUE))
        if solves:
            sheet.row(10, y, solves, 11.5)
        elif chosen is not None:
            ax.text(10, y + 14, self.made(s, *chosen), color=YELLOW, fontsize=11, va="center", zorder=10, bbox=HOVER_BOX)
        elif shown and not s.stopped:
            sheet.text(10, y + 14, get_text("lab.chol.hover_hint"), GREY, 9.5)

    @staticmethod
    def made(s: CholeskyState, i: int, j: int) -> str:
        """How the entry l_ij was computed, with its numbers."""
        a, L = s.A, s.L
        if i == j:
            used = sum(L[j, k] ** 2 for k in range(j))
            return (f"l{sub(j + 1)}{sub(j + 1)} = √(a{sub(j + 1)}{sub(j + 1)} − Σ l{sub(j + 1)}ₖ²) = "
                    f"√({num(a[j, j])} − {num(used)}) = {num(L[j, j])}")
        used = sum(L[i, k] * L[j, k] for k in range(j))
        return (f"l{sub(i + 1)}{sub(j + 1)} = (a{sub(i + 1)}{sub(j + 1)} − Σ l{sub(i + 1)}ₖ l{sub(j + 1)}ₖ) / l{sub(j + 1)}{sub(j + 1)} = "
                f"({num(a[i, j])} − {num(used)}) / {num(L[j, j])} = {num(L[i, j])}")

    def metrics(self, s: CholeskyState) -> list[Metric]:
        tried = s.radicands[:s.columns + (1 if s.stopped else 0)]
        items = [Metric(get_text("lab.chol.metric.columns"), get_text("lab.chol.metric.columns_value", done=s.columns, n=s.n), "accent")]
        if tried:
            smallest = min(tried)
            items.append(Metric(get_text("lab.chol.metric.radicand"), num(smallest, 3), "error" if smallest <= 0 else "ok",
                                get_text("lab.chol.metric.radicand_tip")))
        if s.check is not None:
            items.append(Metric("max |A − LLᵀ|", "0" if s.check == 0 else drawn(s.check, 2), "plain", get_text("lab.chol.metric.check_tip")))
        return items

    def note(self, s: CholeskyState) -> str:
        if s.stopped:
            j = s.failed
            text = get_text("lab.chol.note.stopped", column=j + 1, value=num(s.radicands[j], 3))
            if s.lu is not None:
                return text + " " + get_text("lab.chol.note.nonsingular", x=pair(s.lu))
            return text + " " + get_text("lab.chol.note.singular")
        if s.step == 0:
            return get_text(f"lab.chol.note.observe.{s.example}")
        if s.step < s.n:
            return get_text("lab.chol.note.column", j=s.step, value=num(s.radicands[s.step - 1], 3))
        if s.step == s.n:
            return get_text("lab.chol.note.complete")
        return get_text("lab.chol.note.forward" if s.x is None else "lab.chol.note.back", x=pair(s.x) if s.x is not None else "")

    def caption(self, s: CholeskyState) -> str:
        return get_text("lab.chol.caption")

# ------------------------------------------------------------------------------
# Conditioning: the amplification depends on the direction of the perturbation
# ------------------------------------------------------------------------------
SENS_EPSILONS = (0.5, 0.1, 0.01)
ANGLES = tuple(range(0, 360, 5))
DELTA = 0.01                                # the relative size of every perturbation: 1%
STACK = 640

@dataclass(frozen=True)
class SensState:
    eps: float
    theta: int
    kappa: float
    data: tuple[tuple[float, float], ...]       # db / ||b|| for every direction
    image: tuple[tuple[float, float], ...]      # dx / ||x|| for every direction, each one solved
    gains: tuple[float, ...]                    # (||dx|| / ||x||) / (||db|| / ||b||)

    @property
    def index(self) -> int:
        return ANGLES.index(self.theta)

    @property
    def gain(self) -> float:
        return self.gains[self.index]

class SensitivityLab(Lab):
    """The same relative change of b in every direction: the solution's answer depends on the direction."""

    def __init__(self):
        self.controls = (
            Control("eps", "", SENS_EPSILONS, 0, names=tuple(f"ε = {e:g}" for e in SENS_EPSILONS), tip=get_text("lab.lin.eps_tip")),
            Control("theta", get_text("lab.sens.theta"), ANGLES, ANGLES.index(0), lambda a: f"θ = {a}°", shortcuts=(45, 135),
                    tip=get_text("lab.sens.theta_tip")))
        self.height = 350
        self.commands_below = True
        self.keeper = lu_factors()
        self.sweeps: dict[float, tuple] = {}

    def height_for(self, width: int) -> int:
        return self.height if width >= STACK else 2 * 280

    def sweep(self, eps: float) -> tuple:
        if eps not in self.sweeps:
            A = family(eps)
            x = np.array([1.0, 1.0])
            b = A @ x
            size_b, size_x = linear_systems.norm(b), linear_systems.norm(x)
            factors = self.keeper.of(A)                         # one factorization for the 72 right-hand sides
            data, image, gains = [], [], []
            for angle in ANGLES:
                t = math.radians(angle)
                db = DELTA * size_b * np.array([math.cos(t), math.sin(t)])
                _y, dx = lu_steps(factors, db)
                data.append((db[0] / size_b, db[1] / size_b))
                image.append((dx[0] / size_x, dx[1] / size_x))
                gains.append((linear_systems.norm(dx) / size_x) / (linear_systems.norm(db) / size_b))
            self.sweeps[eps] = (linear_systems.condition_number(A), tuple(data), tuple(image), tuple(gains))
        return self.sweeps[eps]

    def state(self, settings: dict) -> SensState:
        kappa, data, image, gains = self.sweep(settings["eps"])
        return SensState(settings["eps"], settings["theta"], kappa, data, image, gains)

    def boxes(self, figure) -> list[tuple[float, float, float, float]]:
        """Two square plots: side by side, or one above the other in a narrow figure."""
        scale = figure.dpi / 100
        width, height = figure.get_figwidth() * figure.dpi, figure.get_figheight() * figure.dpi
        if width / scale >= STACK:
            side = min(height - 78 * scale, (width - 170 * scale) / 2)
            low = (height - side - 20 * scale) / 2 / height
            gap = (width - 2 * side) / 3
            return [((gap + 16 * scale) / width, low, side / width, side / height),
                    ((2 * gap + side + 16 * scale) / width, low, side / width, side / height)]
        side = min((height - 150 * scale) / 2, width - 120 * scale)
        x = (width - side) / 2 / width
        return [(x, (side + 110 * scale) / height, side / width, side / height), (x, 44 * scale / height, side / width, side / height)]

    def draw(self, figure, s: SensState, hovered) -> None:
        left, right = lab_axes(figure, self.boxes(figure), CARD)
        k = s.index
        closed = list(range(len(ANGLES))) + [0]
        circle = [(100 * s.data[i][0], 100 * s.data[i][1]) for i in closed]
        image = [(100 * s.image[i][0], 100 * s.image[i][1]) for i in closed]
        for ax, curve, reach, title in ((left, circle, 100 * DELTA, get_text("lab.sens.title.data")),
                                        (right, image, 100 * DELTA * max(s.gains), get_text("lab.sens.title.solution"))):
            half = 1.25 * reach
            ax.set_xlim(-half, half)
            ax.set_ylim(-half, half)
            ax.axhline(0, color=DARK_GREY, linewidth=0.8, zorder=1)
            ax.axvline(0, color=DARK_GREY, linewidth=0.8, zorder=1)
            ax.plot([p[0] for p in curve], [p[1] for p in curve], color=SLATE, linewidth=2.2, zorder=3)
            ax.set_title(title, color=GREY, fontsize=10.5, loc="left", pad=8)
            ax.xaxis.set_major_formatter(lambda value, _position: f"{value:g}%".replace("-", "−"))
            ax.yaxis.set_major_formatter(lambda value, _position: f"{value:g}%".replace("-", "−"))
            ax.locator_params(nbins=5)
        right.plot([p[0] for p in circle], [p[1] for p in circle], color=GREY, linewidth=1.0, linestyle=(0, (2, 2)), zorder=2)
        right.text(0.02, 0.03, get_text("lab.sens.legend.circle"), transform=right.transAxes, color=GREY, fontsize=9.5, va="bottom")
        for ax, tip, color in ((left, circle[k], GOLD), (right, image[k], RED)):
            ax.annotate("", xy=tip, xytext=(0, 0), zorder=6,
                        arrowprops={"arrowstyle": "-|>", "color": color, "lw": 2.2, "shrinkA": 0, "shrinkB": 0, "mutation_scale": 15})
        grown = hovered == "handle"
        left.scatter([circle[k][0]], [circle[k][1]], s=300 if grown else 190, facecolors="none", edgecolors=WHITE,
                     linewidths=1.6 if grown else 1.1, alpha=0.95 if grown else 0.6, zorder=8)
        left.text(0.02, 0.03, get_text("lab.sens.drag_hint"), transform=left.transAxes, color=GREY, fontsize=9.5, va="bottom")

    def hit(self, figure, s: SensState, event):
        if event is None or not figure.axes or event.inaxes is not figure.axes[0]:
            return None
        tip = (100 * s.data[s.index][0], 100 * s.data[s.index][1])
        return "handle" if nearest(figure.axes[0], [tip], event, radius=20) is not None else None

    def grabbable(self, hovered) -> bool:
        return hovered == "handle"

    def grab(self, figure, s: SensState, event):
        if event.inaxes is figure.axes[0]:                      # anywhere on the left plot: the arrow turns to the pointer
            return "handle"
        return None

    def drag(self, figure, s: SensState, handle, event, settings: dict) -> dict | None:
        if event.xdata is None or event.inaxes is not figure.axes[0] or (event.xdata == 0 and event.ydata == 0):
            return None
        angle = round(math.degrees(math.atan2(event.ydata, event.xdata)) / 5) * 5 % 360
        return None if angle == settings["theta"] else settings | {"theta": angle}

    def metrics(self, s: SensState) -> list[Metric]:
        return [Metric(get_text("lab.lin.metric.data"), percent(DELTA), "plain", get_text("lab.lin.metric.data_tip"), GOLD),
                Metric(get_text("lab.lin.metric.change"), percent(DELTA * s.gain), "error", get_text("lab.lin.metric.change_tip"), RED),
                Metric(get_text("lab.sens.metric.gain"), num(s.gain, 3), "accent", get_text("lab.sens.metric.gain_tip")),
                Metric(get_text("lab.lin.metric.kappa"), num(s.kappa, 3), "plain", get_text("lab.lin.metric.kappa_tip"))]

    def note(self, s: SensState) -> str:
        largest, smallest = max(s.gains), min(s.gains)
        if s.gain >= largest * (1 - 1e-9):
            return get_text("lab.sens.note.largest", gain=num(s.gain, 3))
        if s.gain <= smallest * (1 + 1e-9):
            return get_text("lab.sens.note.smallest", gain=num(s.gain, 3))
        return get_text("lab.sens.note.between", gain=num(s.gain, 3), kappa=num(s.kappa, 3))

    def caption(self, s: SensState) -> str:
        return get_text("lab.sens.caption", count=len(ANGLES), delta=percent(DELTA))

# ------------------------------------------------------------------------------
# Conditioning, advanced: the Hilbert matrices
# ------------------------------------------------------------------------------
HILBERT_SIZES = tuple(range(2, 15))
FLOOR = 1e-19                               # where a zero is drawn on the logarithmic axis

def hilbert(n: int) -> np.ndarray:
    """H_ij = 1 / (i + j - 1), indices from 1."""
    return np.array([[1.0 / (i + j + 1) for j in range(n)] for i in range(n)])

@dataclass(frozen=True)
class HilbertRun:
    n: int
    kappa: float                            # sigma_max / sigma_min as computed (itself uncertain once it nears 1/u)
    lu_error: float                         # ||x - 1|| / ||1|| by PA = LU
    lu_eta: float                           # its scaled residual
    cholesky_error: float | None            # None: a root of a number that is not positive
    cholesky_eta: float | None
    failed: int | None                      # the column where Cholesky stopped

def hilbert_run(n: int) -> HilbertRun:
    """H_n x = H_n (1, ..., 1) in double, by PA = LU and by Cholesky, against the reference (1, ..., 1)."""
    H = hilbert(n)
    reference = np.ones(n)
    b = H @ reference

    def error(x) -> float:
        return linear_systems.norm(x - reference) / linear_systems.norm(reference)
    x = linear_systems.lu_solve(*linear_systems.lu_decomposition(H), b)
    _L, _radicands, failed = cholesky_progress(H)
    cholesky_error = cholesky_eta = None
    if failed is None:
        z = linear_systems.cholesky_solve(linear_systems.cholesky(H), b)
        cholesky_error, cholesky_eta = error(z), linear_systems.scaled_residual(H, z, b)
    return HilbertRun(n, linear_systems.condition_number(H), error(x), linear_systems.scaled_residual(H, x, b), cholesky_error,
                      cholesky_eta, failed)

@dataclass(frozen=True)
class HilbertState:
    n: int
    runs: tuple[HilbertRun, ...]

    @property
    def run(self) -> HilbertRun:
        return self.runs[HILBERT_SIZES.index(self.n)]

class HilbertLab(Lab):
    """H_2 .. H_14: a residual at rounding level in every size, an error that grows with the condition number."""

    def __init__(self):
        self.controls = (Control("n", get_text("lab.hilb.order"), HILBERT_SIZES, HILBERT_SIZES.index(8), lambda n: f"n = {n}",
                                 shortcuts=(4, 8, 12)),)
        self.height = 340
        self.commands_below = True
        self.runs: tuple[HilbertRun, ...] | None = None

    def state(self, settings: dict) -> HilbertState:
        if self.runs is None:
            self.runs = tuple(hilbert_run(n) for n in HILBERT_SIZES)
        return HilbertState(settings["n"], self.runs)

    def draw(self, figure, s: HilbertState, hovered) -> None:
        (ax,) = lab_axes(figure, [box(figure, top=62, bottom=40, left=62, right=16)], CARD)
        sizes = list(HILBERT_SIZES)
        ax.semilogy(sizes, [r.kappa * MACHINE_EPSILON for r in s.runs], color=GREY, linewidth=1.5, linestyle=(0, (5, 4)),
                    label=get_text("lab.hilb.legend.heuristic"), zorder=2)
        ax.semilogy(sizes, [max(r.lu_error, FLOOR) for r in s.runs], color=BLUE, linewidth=1.8, marker="o", markersize=5,
                    label=get_text("lab.hilb.legend.lu"), zorder=4)
        done = [r for r in s.runs if r.cholesky_error is not None]
        ax.semilogy([r.n for r in done], [max(r.cholesky_error, FLOOR) for r in done], color=GOLD, linewidth=1.4, marker="s",
                    markersize=4, label=get_text("lab.hilb.legend.cholesky"), zorder=5)
        stopped = [r.n for r in s.runs if r.cholesky_error is None]
        if stopped:
            ax.scatter(stopped, [1.0] * len(stopped), marker="x", s=60, color=GOLD, zorder=6, label=get_text("lab.hilb.legend.stopped"))
        ax.semilogy(sizes, [max(r.lu_eta, FLOOR) for r in s.runs], color=TEAL, linewidth=1.4, marker="^", markersize=4,
                    label=get_text("lab.hilb.legend.residual"), zorder=3)
        ax.axvline(s.n, color=YELLOW, linewidth=1.0, alpha=0.6, zorder=1)
        ax.axhline(1.0, color=DARK_GREY, linewidth=0.8, linestyle=(0, (2, 3)), zorder=1)
        ax.set_ylim(FLOOR / 3, 1e4)
        ax.set_xlim(sizes[0] - 0.4, sizes[-1] + 0.4)
        ax.set_xticks(sizes)
        ax.set_xlabel(get_text("lab.hilb.axis"), color=GREY, fontsize=9)
        ax.grid(True, which="major", axis="y", color=DARK_GREY, linewidth=0.5, alpha=0.5)
        ax.legend(loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False, fontsize=10, labelcolor=LEGEND_INK,
                  handlelength=2.2, borderaxespad=0.2, columnspacing=1.4)
        if any(r.lu_eta == 0 for r in s.runs):
            ax.text(sizes[-1] + 0.3, FLOOR * 1.4, get_text("lab.hilb.zero"), color=GREY, fontsize=8.5, ha="right", va="bottom")

    def press(self, key: str, s: HilbertState, settings: dict) -> dict | None:
        return None

    def metrics(self, s: HilbertState) -> list[Metric]:
        r = s.run
        cholesky = get_text("lab.hilb.metric.stopped", column=r.failed + 1) if r.cholesky_error is None else drawn(r.cholesky_error, 2)
        return [Metric(f"κ₂(H{sub(r.n)})", drawn(r.kappa, 3), "plain", get_text("lab.hilb.metric.kappa_tip")),
                Metric(get_text("lab.hilb.metric.eta"), "0" if r.lu_eta == 0 else drawn(r.lu_eta, 2), "ok",
                       get_text("lab.piv.metric.eta_tip"), TEAL),
                Metric(get_text("lab.hilb.metric.error"), drawn(r.lu_error, 2), "error", get_text("lab.hilb.metric.error_tip"), BLUE),
                Metric(get_text("lab.hilb.metric.cholesky"), cholesky, "error", get_text("lab.hilb.metric.error_tip"), GOLD)]

    def note(self, s: HilbertState) -> str:
        r = s.run
        if r.kappa * MACHINE_EPSILON >= 1:
            return get_text("lab.hilb.note.beyond", n=r.n)
        return get_text("lab.hilb.note.regular", n=r.n, eta="0" if r.lu_eta == 0 else drawn(r.lu_eta, 2), error=drawn(r.lu_error, 2))

    def caption(self, s: HilbertState) -> str:
        return get_text("lab.hilb.caption")
