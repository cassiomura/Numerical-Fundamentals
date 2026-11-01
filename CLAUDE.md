# CLAUDE.md

Numerical Fundamentals: a first course in numerical methods as an interactive laboratory (Python, PySide6,
matplotlib), every method written by hand after Humes et al., *Noções de Cálculo Numérico*. A repository of its own
(user's decision, 2026-10-29); from 2026-10-14 to 2026-10-29 it was a wing of CAE Fundamentals, and its history
there continues here. The rules of the course, its content and its look are in `numerical_fundamentals/CLAUDE.md`
(read it before changing the package): the wing's rules govern where they differ from this file.

## Start of every session
Claude Code loads by itself `CLAUDE.local.md` (private, git-ignored: current state, next steps) and
`numerical_fundamentals/CLAUDE.md` when it works in that folder. If `CLAUDE.local.md` is missing, say so and continue.
The private documents of the course (`docs/numerical_fundamentals/`, `prototypes/numerical_fundamentals/`) stay on the
author's machine.

## Commands
Always through `python -m` (bare `pytest` is not on PATH on the user's machine).
- Install (editable): `python -m pip install -e ".[dev]"`; ask the user first (it changes the machine's Python).
- Tests: `python -m pytest -p no:faulthandler`; without the window tests: `-m "not gui"`. Window tests run with no
  window on screen: `QT_QPA_PLATFORM=offscreen QT_QPA_FONTDIR=C:/Windows/Fonts QT_ENABLE_HIGHDPI_SCALING=0
  QT_FONT_DPI=96` in the test process only.
- Lint (CI checks it): `python -m ruff check .`. The ruff formatter is off by the user's decision (hand-aligned
  tables and formulas): never run `ruff format`.
- The window: `python -m numerical_fundamentals`.
- CI (`.github/workflows/tests.yml`): GitHub Actions, Windows, ruff and the tests on every push; window tests skipped.

## Layout
- `numerical_fundamentals/`: the application (cores, laboratories, window, texts, validation); its map is
  `numerical_fundamentals/ARCHITECTURE.md`. `benchmarks/humes/`: the book's worked examples, the answer keys.
- `fundamentals_ui/`: the look CAE Fundamentals and this application share (colours `theme.py`, `base_style.py`, the
  spring `controls.py`, `platform.py`, the Python source's colours and highlighter `code.py`). It is versioned with this
  repository: a change to it reaches CAE Fundamentals only with a new tag (user, 2026-10-30). It imports nothing of
  `numerical_fundamentals` (`tests/test_dependency_direction.py`).
- CAE Fundamentals (another repository) installs this one at a tag and imports `fundamentals_ui` and the cores
  `linear_systems`, `roots` and `integration`: a change to them changes its solver's results. Release on purpose: the
  version in `numerical_fundamentals/__init__.py`, an entry in `CHANGELOG.md`, the tag `vX.Y.Z` when the user asks;
  CAE Fundamentals moves to it in a change of its own, with its benchmarks.

## Non-negotiable rules
- PRIVACY: `docs/`, `prototypes/` and `CLAUDE.local.md` are the user's private material: git-ignored, never
  committed or pushed. The repository is private (user, 2026-10-29); nothing personal goes into tracked files.
- GIT: commit locally without asking once the work is done and its tests are green (user, 2026-11-01), only your own
  changes, then say so in one line. Tag or push only when the user asks, each time.
- Record user-visible changes in `CHANGELOG.md` (Keep a Changelog), under `[Unreleased]` until a version is cut.
- The user writes in Portuguese: answer in Portuguese and explain software-engineering decisions with their
  reasoning. Code, comments, identifiers and commit messages stay in English.
