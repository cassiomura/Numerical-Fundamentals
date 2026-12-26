# CLAUDE.md

Numerical Fundamentals: a first course in numerical methods as an interactive laboratory on the web (Python and
matplotlib run in the browser by Pyodide), every method written by hand after Humes et al., *Noções de Cálculo Numérico*. A repository of its own
since 2026-10-29, public since 2026-11-29; from 2026-10-14 to 2026-10-29 it was a wing of CAE Fundamentals, and its
history there continues here. Since 2026-12-21 it is web only and worked on in the cloud: the desktop window was
removed after 2.0.0 (its last version is the tag `v2.0.0`). The rules of the course, its content and its look are in
`numerical_fundamentals/CLAUDE.md` (read it before changing the package): the wing's rules govern where they differ
from this file.

## Start of every session
Claude Code loads by itself `numerical_fundamentals/CLAUDE.md` when it works in that folder, and a git-ignored
`CLAUDE.local.md` where a machine keeps one (its own state and preferences, never published). If it is missing,
continue without it.

## Commands
Always through `python -m` (a bare `pytest` may not be on PATH).
- Install (editable): `python -m pip install -e ".[dev]"`; ask first (it changes the machine's Python).
- Tests: `python -m pytest -p no:faulthandler` (no display needed: matplotlib draws with Agg).
- Lint (CI checks it): `python -m ruff check .`. The ruff formatter is off on purpose (hand-aligned tables and
  formulas): never run `ruff format`.
- The web version: `python web/build.py` writes the static site; `python -m http.server 8775 --bind 127.0.0.1
  --directory web/dist` serves it here (`.claude/launch.json`: "web"; "web-subpath" serves it from a sub-path, as
  GitHub Pages does). `python web/preview.py` does it all on a person's computer (asks which branch, updates it,
  builds, serves at 127.0.0.1 without cache, opens the browser): the owner's desktop shortcut runs it to test a branch
  before it is published.
- CI: GitHub Actions on Windows. `.github/workflows/tests.yml`: ruff and the tests on every push and every Monday,
  Python 3.11 and 3.12. `.github/workflows/pages.yml`: on a push to `main`, ruff, the whole suite, the build and
  the deployment to GitHub Pages (https://cassiomura.github.io/Numerical-Fundamentals/).

## Layout
- `numerical_fundamentals/`: the course (cores, laboratories, the chapters' data, texts, validation); its map is
  `numerical_fundamentals/ARCHITECTURE.md`. `benchmarks/humes/`: the book's worked examples, the answer keys.
- `web/`: the same course in a browser or on a phone, as a static site: the package itself runs in the page in
  Pyodide, `web/bridge.py` drives the laboratories without Qt and `web/shell/` is the page; its design record and the
  contract between the two is `web/README.md` (read it before changing either side). A change to a laboratory is
  checked through the bridge in the same change (`tests/test_web.py`). `tests/test_web_numbers.py` opens the built site
  in the computer's Chrome or Edge and compares every number on the screen with the same Python here; it never skips:
  where jsDelivr cannot be reached (the cloud), NF_PYODIDE names a folder with Pyodide's release from GitHub.
- `fundamentals_ui/`: the look CAE Fundamentals and this course share (Qt: here the build reads its colours and
  tokens, CAE Fundamentals its widgets) (colours `theme.py`, `base_style.py`, the
  spring `controls.py`, `platform.py`, the Python source's colours and highlighter `code.py`). It is versioned with this
  repository: a change to it reaches CAE Fundamentals only with a new tag. It imports nothing of
  `numerical_fundamentals` (`tests/test_dependency_direction.py`).
- CAE Fundamentals (another repository) installs this one at a tag and imports `fundamentals_ui` and the cores
  `linear_systems`, `roots` and `integration`: a change to them changes its solver's results. Release on purpose: the
  version in `numerical_fundamentals/__init__.py`, an entry in `CHANGELOG.md`, the tag `vX.Y.Z` when asked; CAE
  Fundamentals moves to it in a change of its own, with its benchmarks.

## Non-negotiable rules
- PRIVACY: the repository is public. `docs/`, `prototypes/` and `CLAUDE.local.md` are working material of a machine:
  git-ignored, never committed or pushed. Nothing personal goes into a tracked file or a commit: no e-mail address
  (commits are signed with the GitHub noreply address), no path of a machine, no secret
  (`tests/numerical/test_repository.py`).
- GIT: commit locally without asking once the work is done and its tests are green, only your own changes, then say
  so in one line. Tag or push only when asked, each time. Never rewrite published history: other repositories
  install this one at a tag or at a commit.
- Record user-visible changes in `CHANGELOG.md` (Keep a Changelog), under `[Unreleased]` until a version is cut.
- Code, comments, identifiers and commit messages stay in English.
