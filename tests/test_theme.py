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
