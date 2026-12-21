# ==============================================================================
#                     CASSIO MURAKAMI - NUMERICAL METHODS
#                      Project: Numerical Fundamentals
#                             Title: test_theme.py
# ==============================================================================
"""The colours of fundamentals_ui (CAE Fundamentals's, worn by both applications): plain data, readable on screen."""
import ast
import re
from pathlib import Path

import pytest

from fundamentals_ui import theme

LAB = {"SURFACE": "#151B24", "RAISED": "#202833", "TEXT": "#EDF2F7", "SECONDARY": "#AAB8C8", "ACCENT": "#63C7D2",
       "AMBER": "#EFC75B", "BORDER": "#303B49", "FIELD_BORDER": "#445469", "HOVER": "#2C3B49", "SELECTED": "#23424B",
       "DISABLED": "#788593"}

def test_the_colours_are_the_labs() -> None:
    assert {name: getattr(theme, name) for name in LAB} == LAB

def test_every_colour_is_a_hex_triplet() -> None:
    colours = {name: value for name, value in vars(theme).items() if name.isupper()}
    assert len(colours) >= 19
    for name, value in colours.items():
        entries = value if isinstance(value, tuple) else (value,)
        assert entries and all(isinstance(entry, str) and re.fullmatch(r"#[0-9A-F]{6}", entry)
                               for entry in entries), (name, value)

def test_the_theme_needs_no_qt() -> None:
    tree = ast.parse(Path(theme.__file__).read_text(encoding="utf-8"))
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names} | {node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(name and name.startswith(("PySide6", "pyvista", "matplotlib")) for name in imported)

@pytest.mark.parametrize("foreground, background", [
    ("TEXT", "SURFACE"), ("TEXT", "RAISED"), ("TEXT", "DEEP"), ("TEXT", "BLOCK"), ("SECONDARY", "SURFACE"),
    ("SECONDARY", "RAISED"), ("SECONDARY", "DEEP"), ("PROSE", "SURFACE"), ("ON_ACCENT", "ACCENT"),
    ("ACCENT", "SURFACE"), ("ACCENT", "DEEP")])
def test_text_is_readable(foreground: str, background: str) -> None:
    assert theme.contrast(getattr(theme, foreground), getattr(theme, background)) >= 4.5

def test_contrast_of_black_on_white_is_21() -> None:
    assert theme.contrast("#000000", "#FFFFFF") == pytest.approx(21.0)

def test_a_spring_arrives_without_overshoot_and_is_redirected_without_a_jump():
    pytest.importorskip("PySide6")
    from fundamentals_ui.controls import Spring
    spring = Spring(0.0, response=0.3)
    spring.target = 1.0
    values = []
    for _ in range(60):                                             # half a second at 120 frames per second
        spring.advance(1 / 120)
        values.append(spring.value)
    assert all(a <= b for a, b in zip(values, values[1:], strict=False)) and max(values) <= 1.0       # critically damped
    assert values[-1] == pytest.approx(1.0, abs=1e-3) and spring.settled()
    whole = Spring(0.0, response=0.3)                               # one step of 0.1 s is two of 0.05 s: the motion is exact
    whole.target = 1.0
    whole.advance(0.1)
    halves = Spring(0.0, response=0.3)
    halves.target = 1.0
    halves.advance(0.05)
    halves.advance(0.05)
    assert whole.value == pytest.approx(halves.value, abs=1e-12) and whole.velocity == pytest.approx(halves.velocity, abs=1e-12)
    value, velocity = halves.value, halves.velocity                 # a new target in the middle of the motion
    halves.target = 0.0
    assert (halves.value, halves.velocity) == (value, velocity)     # nothing jumps: it goes on from where it is
    halves.advance(1e-6)
    assert halves.value == pytest.approx(value, abs=1e-4)
    halves.snap(0.25)
    assert (halves.value, halves.velocity, halves.target) == (0.25, 0.0, 0.25)
