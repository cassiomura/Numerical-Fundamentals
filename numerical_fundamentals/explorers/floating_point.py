# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                          Title: floating_point.py
# ==============================================================================
"""
The appendix explored. Representation: the number of digits t on a slider; the
digits d_1 ... d_t of the mantissa as a row of cells (the mouse reads what each
one is worth) and, below, x between its two neighbours of the system: fl(x) is
the nearer one. Cancellation: the number of terms of the series on a slider;
each term a bar on a log scale, the error of the partial sum beside them, and
the other way (sum e^20, then invert) on a button.

The values come from the readable cores (floating_point.represent_in_base,
exponential_series).
"""
import math
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction

import numpy as np
from matplotlib.patches import Rectangle

from numerical_fundamentals import floating_point
from numerical_fundamentals.cases import Case
from numerical_fundamentals.explorers.base import Chosen, Control, Exploration, Readout, new_axes, sci, style_axes
from numerical_fundamentals.palette import BACKGROUND, BLUE, DARK_GREY, GOLD, GREY, RED, TEAL, WHITE, YELLOW

MAX_DIGITS = 60
SUPERSCRIPT = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")

def power_of_e(x: float) -> str:
    return "e" + f"{x:g}".translate(SUPERSCRIPT)

def decimal_text(value: Fraction, digits: int = 40) -> str:
    """The exact decimal expansion of a Fraction (finite for base 2), cut at `digits` significant digits."""
    with localcontext() as context:
        context.prec = digits
        text = format(Decimal(value.numerator) / Decimal(value.denominator), "f")
    return text

# ------------------------------------------------------------------------------
# Representation in base B with t digits
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class RepresentationState:
    t: int
    stored: Fraction
    exponent: int                            # e: stored = 0.d_1 d_2 ... d_t x B^e
    digits: tuple[int, ...]

    def spacing(self, base: int) -> Fraction:
        return Fraction(base) ** (self.exponent - self.t)

class RepresentationExploration(Exploration):
    """x in base B with t digits: the digits, and x between its two neighbours."""

    def __init__(self, case: Case):
        p = case.problem
        self.x, self.base = p.value, p.base
        digits = tuple(range(1, MAX_DIGITS + 1))
        super().__init__(
            formula=f"$fl(x) = \\pm 0.d_1 d_2 \\dots d_t \\times {self.base}^e$",
            controls=(Control("t", "Digits", digits, digits.index(p.digits), lambda t: f"t = {t}"
                              + {24: "  (single)", 53: "  (double)"}.get(t, "")),),
            hint="Move the mouse over a digit",
            hint_detail="Each digit d<sub>k</sub> is worth d<sub>k</sub> B<sup>e − k</sup>; the digits after the "
                        "last one are rounded away.",
            detail="always",
            detail_caption="x (blue) between its two neighbours with t digits: fl(x) (teal) is the nearer one, at "
                           "most half a spacing away.")

    def state(self, settings: dict) -> RepresentationState:
        t = settings["t"]
        stored = floating_point.represent_in_base(self.x, self.base, t)
        m, e = abs(stored), 0
        while m >= 1:
            m, e = m / self.base, e + 1
        while m < Fraction(1, self.base):
            m, e = m * self.base, e - 1
        N = m * self.base ** t
        digits = []
        whole = int(N)
        for _ in range(t):
            whole, d = divmod(whole, self.base)
            digits.append(d)
        return RepresentationState(t, stored, e, tuple(reversed(digits)))

    def draw(self, figure, s: RepresentationState, chosen: int | None) -> None:
        ax = new_axes(figure, (0.02, 0.05, 0.96, 0.9), labels=False)
        per_row = 32
        rows = math.ceil(s.t / per_row)
        for k, d in enumerate(s.digits):
            row, column = divmod(k, per_row)
            mine = k == chosen
            ax.add_patch(Rectangle((column, -row), 0.9, 0.9, facecolor=(YELLOW if mine else TEAL) if d else BACKGROUND,
                                   alpha=0.85 if d else 1.0, edgecolor=YELLOW if mine else DARK_GREY, linewidth=1.2))
            ax.text(column + 0.45, -row + 0.45, str(d), ha="center", va="center", fontsize=11,
                    color=BACKGROUND if d else GREY, family="serif")
            if k % 8 == 0:
                ax.text(column + 0.45, -row + 1.15, str(k + 1), ha="center", va="center", fontsize=8, color=GREY)
        ax.text(0, 1.9, f"0.d₁d₂…d_t × {self.base}^{s.exponent}", fontsize=12, color=WHITE, family="serif")
        ax.set_xlim(-0.5, per_row + 0.5)
        ax.set_ylim(-max(rows, 3) - 0.5, 2.6)
        ax.set_aspect("equal", adjustable="datalim")

    def hit(self, figure, s: RepresentationState, event):
        if event.inaxes is not figure.axes[0] or event.xdata is None:
            return None
        column, row = math.floor(event.xdata), math.floor(-event.ydata + 1)
        k = row * 32 + column
        return k if 0 <= column < 32 and 0 <= k < s.t else None

    def readouts(self, s: RepresentationState) -> list[Readout]:
        error = abs(s.stored - self.x) / abs(self.x)
        u = Fraction(self.base) ** (1 - s.t) / 2
        return [Readout("x", decimal_text(self.x, 30), "exact"),
                Readout(f"fl(x) with t = {s.t} digits, exactly", decimal_text(s.stored, 40), "rule"),
                Readout("Relative error |fl(x) − x| / |x|", sci(float(error)), "error"),
                Readout("Its bound u = ½ B<sup>1−t</sup>", sci(float(u)), "plain")]

    def note(self, s: RepresentationState) -> str:
        return ("Each digit more halves the spacing between neighbours (in base 2): the relative error is at most "
                "u = ½ B<sup>1−t</sup>. IEEE single precision is t = 24 (u ≈ 6e−8), double t = 53 (u ≈ 1.1e−16). "
                + ("0.1 has an infinite expansion in base 2 (0.000110011…), so every t leaves an error."
                   if self.base == 2 and self.x.denominator % 5 == 0 else ""))

    def chosen(self, s: RepresentationState, k: int) -> Chosen:
        worth = s.digits[k] * Fraction(self.base) ** (s.exponent - k - 1)
        return Chosen(f"Digit d<sub>{k + 1}</sub> = {s.digits[k]}", f"{sci(float(worth), 6)}",
                      f"worth d<sub>{k + 1}</sub> × {self.base}<sup>{s.exponent - k - 1}</sup>")

    def draw_detail(self, figure, s: RepresentationState, chosen: int | None) -> None:
        figure.clear()
        figure.set_facecolor(BACKGROUND)
        ax = figure.add_axes((0.04, 0.3, 0.92, 0.5))
        style_axes(ax, labels=False)
        spacing = s.spacing(self.base)
        below = (self.x // spacing) * spacing
        above = below + spacing
        offset = lambda v: float((v - below) / spacing)          # noqa: E731  positions in units of the spacing
        ax.axhline(0, color=GREY, linewidth=1.0)
        for v in (below, above):
            ax.plot([offset(v)] * 2, [-0.3, 0.3], color=WHITE, linewidth=1.6)
        ax.plot([offset(self.x)] * 2, [-0.5, 0.5], color=BLUE, linewidth=2.4)
        ax.scatter([offset(s.stored)], [0], s=90, color=TEAL, zorder=5, linewidths=0)
        ax.annotate("", xy=(offset(s.stored), 0.65), xytext=(offset(self.x), 0.65),
                    arrowprops=dict(arrowstyle="<->", color=RED, linewidth=1.2))
        ax.text(0, -0.75, "neighbour", ha="center", color=GREY, fontsize=8)
        ax.text(1, -0.75, "neighbour", ha="center", color=GREY, fontsize=8)
        ax.text(0.5, -1.15, f"spacing {sci(float(spacing), 2).replace('<sup>', '^').replace('</sup>', '')}",
                ha="center", color=GREY, fontsize=8)
        ax.set_xlim(-0.15, 1.15)
        ax.set_ylim(-1.3, 1.0)

# ------------------------------------------------------------------------------
# Cancellation: e^x by its Taylor series
# ------------------------------------------------------------------------------
@dataclass(frozen=True)
class SeriesState:
    terms: int
    inverted: bool
    term_values: tuple[float, ...]           # x^k / k! (of e^|x| when inverted)
    partial: tuple[float, ...]               # the partial sums, from the core
    exact: float

    @property
    def result(self) -> float:
        return 1 / self.partial[-1] if self.inverted else self.partial[-1]

    def value_after(self, k: int) -> float:
        return 1 / self.partial[k] if self.inverted else self.partial[k]

class CancellationExploration(Exploration):
    """The partial sums of e^x, term by term in double; or e^|x| summed and inverted."""

    def __init__(self, case: Case):
        p = case.problem
        self.x, self.exact = p.x, p.exact
        counts = tuple(range(1, p.terms + 1))
        super().__init__(
            formula="$e^x = 1 + x + \\frac{x^2}{2!} + \\frac{x^3}{3!} + \\cdots$" + f",  $x = {self.x:g}$",
            controls=(Control("terms", "Terms", counts, counts.index(p.terms), lambda n: f"{n} terms"),
                      Control("inverted", "Sum", (False, True), 0,
                              names=(f"{power_of_e(self.x)} directly", f"1 / {power_of_e(abs(self.x))}"))),
            hint="Move the mouse over a bar",
            hint_detail="Each bar is the size of one term on a log scale (teal positive, red negative); the white "
                        "line is the error of the sum so far.")

    def state(self, settings: dict) -> SeriesState:
        x = abs(self.x) if settings["inverted"] else self.x
        n = settings["terms"]
        partial = floating_point.exponential_series(x, n)
        terms, term = [1.0], 1.0
        for k in range(1, n):
            term = term * x / k
            terms.append(term)
        return SeriesState(n, settings["inverted"], tuple(terms), tuple(partial), self.exact)

    def draw(self, figure, s: SeriesState, chosen: int | None) -> None:
        ax = new_axes(figure)
        ks = np.arange(s.terms)
        sizes = [max(abs(t), 1e-300) for t in s.term_values]
        colours = [YELLOW if k == chosen else (TEAL if t >= 0 else RED) for k, t in enumerate(s.term_values)]
        ax.bar(ks, sizes, color=colours, alpha=0.75, width=0.8, bottom=1e-300 if False else None)
        errors = [max(abs(s.value_after(k) - s.exact), 1e-30) for k in range(s.terms)]
        ax.plot(ks, errors, color=WHITE, linewidth=1.6, zorder=4)
        ax.set_yscale("log")
        ax.axhline(abs(s.exact), color=BLUE, linewidth=1.2, linestyle=(0, (5, 4)), zorder=3)
        ax.text(s.terms - 0.5, abs(s.exact) * 2, f"$e^{{{self.x:g}}}$", color=BLUE, ha="right", fontsize=10)
        largest = max(abs(t) for t in s.term_values)
        rounding = largest * 2 ** -53
        if not s.inverted:
            ax.axhline(rounding, color=GOLD, linewidth=1.2, linestyle=(0, (2, 3)), zorder=3)
            ax.text(0.2, rounding * 2, "largest term × u", color=GOLD, fontsize=9)
        ax.set_ylim(1e-20, max(largest, 10) * 10)
        ax.set_xlim(-1, max(s.terms, 5))
        ax.set_xlabel("k", color=GREY, fontsize=10)

    def hit(self, figure, s: SeriesState, event):
        if event.inaxes is not figure.axes[0] or event.xdata is None:
            return None
        k = int(round(event.xdata))
        return k if 0 <= k < s.terms else None

    def readouts(self, s: SeriesState) -> list[Readout]:
        error = s.result - s.exact
        return [Readout(power_of_e(self.x), sci(s.exact, 10), "exact"),
                Readout(f"The sum of {s.terms} terms" + (", inverted" if s.inverted else ""), sci(s.result, 10), "rule"),
                Readout("Relative error", sci(abs(error) / abs(s.exact)), "error")]

    def note(self, s: SeriesState) -> str:
        largest = max(abs(t) for t in s.term_values)
        if s.inverted:
            return ("Every term of e<sup>20</sup> is positive: nothing cancels, each addition keeps its relative "
                    "precision, and 1/e<sup>20</sup> has every digit.")
        return (f"The terms grow to {sci(largest, 2)} with alternating signs. One rounding of a partial sum that large "
                f"is about {sci(largest * 2 ** -53, 1)}, more than the answer {sci(s.exact, 2)} itself: the large terms cancel "
                "but their rounding errors stay, and no correct digit survives (catastrophic cancellation).")

    def chosen(self, s: SeriesState, k: int) -> Chosen:
        x = abs(self.x) if s.inverted else self.x
        return Chosen(f"Term {k}: x<sup>{k}</sup>/{k}!", sci(s.term_values[k], 6),
                      f"sum after it: {sci(s.partial[k], 10)}<br>error of the result so far: "
                      f"{sci(abs(s.value_after(k) - s.exact))}<br>its rounding unit: {sci(abs(s.partial[k]) * 2 ** -53)}"
                      + ("" if x == self.x else ""))
