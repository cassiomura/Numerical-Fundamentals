# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- **About in a chapter's bar**, on a computer: at the right of the language, the same sheet the cover opens (the author,
  the book, the version). Closing it leaves the chapter as it was. On a phone About stays on the cover.

### Changed
- **A new cover, simpler and at work**: the course's name, one sentence and six panels, each a chapter's name and a
  drawing of its method. Under a mouse the drawing answers: move a line, Newton's first guess, a point of the fit, the
  nodes of the polynomial, the number of trapezoids or Euler's step, and the result is computed again at once. A chapter
  visited has a check and the last one says "Where you left off". The visit's card and its button, the sentences and
  methods of each chapter, the version and the link to GitHub left the cover; the book and the version are in About.
- **Chapter 1's buttons are where the other chapters have them**: Restore at the foot of the column, discreet and with
  its icon (on a phone, the icon beside the next step's button at the foot of the screen, or first in the row of buttons
  in the lessons without one, so that the figure keeps its height), and on a computer the filled button of the next step right
  above it. What each button does is the same.
- **"Como funciona"**, without the question mark, is the Portuguese name of the button of the scenes, as "How it works"
  is in English.
- **The licence: all rights reserved**, in place of MIT, from the next version on. The course is free to use on its site;
  copying, modifying, publishing or selling it takes the author's written permission. The versions already published
  under MIT keep that licence, and the fonts keep their authors' own.

- **The laboratory opens sooner**: its files download all at once and without two packages the course never used
  (1.6 MB less), and from the second visit on the browser keeps what Python had prepared on the first. What the pages
  show and compute is the same.

### Fixed
- **The cover always appears**, whatever the order in which the page's files arrive: sometimes the page opened empty
  until Python was ready, and stayed empty when Python could not be loaded.
- **A laboratory that does not load says what to do**, in the reader's language: check the internet connection and try
  again. The browser's technical text, in English and until now under the sentence, is closed behind "Details".
- **`web/preview.py` no longer leaves the clone on a branch without itself.** Choosing a branch whose copy on this
  computer is behind GitHub with commits of its own (`pull --ff-only` cannot bring it up) checked out that old copy,
  built the old site and took the shortcut's command away; now the branch it came from is checked out again, and the
  console says why.
- **The readings under a chapter's figure on a desktop are all visible again** with the code panel open beside a
  narrow figure (chapter 2 at 1440 px lost "Stop |f(x_k)|" under the fade, and chapters 4 and 6 lost theirs at that
  width): a reading that does not fit goes to a second line, since a mouse cannot scroll the strip sideways.

## [3.0.0] - 2026-12-21

The course is web only from here on: the site is the one place it is shown, developed and tested.

### Removed
- **The desktop window** (PySide6): the command `numerical-fundamentals` and `python -m numerical_fundamentals`, the
  cover, the chapter's page, the laboratories apart in their own windows, the code panel and their window tests. The
  site shows the same laboratories, readings and texts; the tag `v2.0.0` keeps the window for anyone who wants it.
  The cores, the laboratories, the texts, the validation against the book and `fundamentals_ui` (still shared with CAE
  Fundamentals) are unchanged.

### Changed
- The README, its pictures and the project's instructions describe the site: the pictures are captures of the web
  version on a desktop and on a phone.
- **`web/preview.py` opens with the course's mark and name in pixel art** and speaks the system's language (Portuguese
  or English): the branches as a numbered list, the one checked out and the published site marked, then each step
  with a ✓. It stops by itself once the site's tab is closed: only the page it serves carries one more script, which
  keeps a line open to it (the published site is unchanged).

## [2.0.0] - 2026-12-21

Version 2.0.0 of the web version: a new cover, a bench for every chapter and a "How it works" scene for every method.
The desktop window is unchanged.

### Added
- **"How it works"** (web). Nineteen short animated scenes, one for every method a bench can choose: Gaussian
  elimination, LU with pivoting, Cholesky, the conjugate gradient and conditioning; fixed point and Newton; the
  least-squares fit, the approximation of a function and orthogonal bases; the interpolating polynomial, piecewise
  lines and cubic Hermite; the trapezoids, Simpson and Gauss-Legendre; Euler and Runge-Kutta 4; and the fill-in. Each
  shows the idea behind its method on a small fixed example, in three to five stages of at most 40 s in all, with one
  caption per stage and no number to read: the numbers are the laboratory's. A scene is computed at build time by
  the course's own cores (`web/scenes/`) and played in the page: play and pause, the previous and the next stage, the
  progress bar cut at the stages; it plays once and rests on its last frame, opens paused with reduced motion, and
  closes with Esc, its close mark or Back. It opens from the "How it works" pill beside the control that chooses the
  method (on a phone, the bar's ▶) and never changes the laboratory.
- **`web/preview.py`**, the web version on this computer in one command (a desktop shortcut runs it): it offers the
  branches on GitHub, the most recent first, brings the one chosen up to date (never over local changes, and never to
  a branch without this command), builds the site, serves it at 127.0.0.1 with nothing cached and opens the browser.
  A failure keeps its window open with the reason.

### Changed
- **The web version's cover.** The cover appears at once, before Python has started: the build writes it in both
  languages with a picture of each laboratory, drawn by the laboratory itself without its words. Six chapter cards,
  each with its picture, its role, its methods and its state ("Visited", "Where you left off", "Not seen yet"); a
  "Your visit" card with six segments and one command, "Continue" to the last chapter opened (or "Start" at the
  first); the reference book, "About the project" and a link to the code on GitHub. Nothing is locked: every chapter
  opens at any time, in any order, and the visit is only a colour and the "Continue". A chapter opened before Python is
  ready shows a calm "Preparing the laboratory" card with the loading steps, then the laboratory. The visit is kept in
  the browser (its own storage key) and the page works without storage. On a phone the cover is one column: the
  visit, then the chapters as a list.
- **The web version's bar.** 48 px, with the course's mark and name (back to the cover), the six chapters as pills
  (number and name, a dot once visited, the current one tinted) and the language as PT | EN. A design system of its
  own in the page's style sheets (colours, type scale, radii, depth) and icons of its own (`web/icons/`).
- **The web version's bench.** A chapter is one screen. On a desktop, a column at the left holds the chapter's title;
  a question card (the question the state on screen asks, the laboratory's own sentence under it, and "About the
  experiment", a popover with the chapter's and the laboratory's leads, the measures and their definitions); the
  laboratory's controls in its order, with the method's formula under the control that chooses it; the commands,
  Restore and View code. Beside it the figure as large as the window allows and, under it, a strip of at most three
  readings the figure does not draw. Each chapter adds at most two small things, computed from the laboratory's state
  (`web/bench.py`):
  - linear systems: the formula of the method; in "Assess", the angle between the two equations;
  - roots: the formula of the method chosen, the correct digits at each step of both methods as bars, their final errors
    and the stopping test;
  - least squares: the criterion's formula; in "Explore the basis", which coefficients are kept, recomputed or new
    when the last function is added;
  - interpolation: the strategy's formula, the largest sampled error, the data used, and the largest error for every
    n from 3 to 21 as small bars;
  - numerical integration: where each rule evaluates f and with what weight, drawn as dots on one line, and Q of the
    rule on the figure;
  - ODEs: the formulas of Euler and RK4, a ruler of h·λ with Euler's zones (decays, decays alternating, grows) and
    RK4's limit, and each method's e_max with its evaluations of F;
  - the laboratories apart take the same frame: the fill-in with the non-zeros of A and L and the fill-in, the
    conjugate gradient with κ₂ and the iterations, without and with Jacobi.
  Readings carry at most three significant digits (Q four); the full values are in "About the experiment". The page's
  lead, the laboratory's title, the lamp note and the "Measures" toggle leave the first screen; their texts are
  behind "About the experiment". In chapter 2 the control "Code for" reads "Method", and the controls that carry a
  formula or a "How it works" pill and had no name get one: "Lesson" and "Method" in linear systems, "Lesson" in
  least squares, "Strategy" in interpolation, "Order of the unknowns" in the fill-in. The formulas are set in the page's own face, at the size and in the
  colour of its prose.
- **Lessons in order, options side by side** (web). The two choices that are lessons taken in order (linear systems:
  understand, explore the methods, conditioning; least squares: the fit, the approximation of a function, the basis)
  are numbered steps joined by a line, the current one filled; any step opens at any time. Every other choice (a
  method, a strategy, a function, a number of points) is a grid of equal cells: up to three always on one row, more
  in as many columns as fit their names, never one left alone on a last row.
- **The web version on a phone.** The same bench, one screen when the phone is held upright: a bar with Back, the
  chapter, ▶ "How it works" and the code; two tabs, "Figure" and "The experiment" (and "Errors" in numerical
  integration, the laboratory's own error plot); under "Figure" the figure, the strip, the controls in a sheet at the
  thumb and the main command at the foot; under "The experiment" the question, the note, the formulas, the
  chapter's addition, the laboratories apart and what "About the experiment" holds. A phone on its side and a short
  screen keep the page that scrolls, with the same parts in the same order (there "Errors" is a command among the
  others).

### Fixed
- **A machine's own matplotlib settings no longer reach the figures.** The window and the web version draw in
  matplotlib's own settings (its DejaVu Sans, its sizes, its hinting) whatever `matplotlibrc` the machine keeps: with
  another face or size a legend or a hint met a tick label in the phone's figures of interpolation, integration, the
  ODEs and the conjugate gradient (`explorers.lab.matplotlib_defaults`).
- **The pointer leaving an interpolation node** (web). Moving from a node onto the plot showed "This action could not
  be completed": the hover over the plot is a NumPy number, and comparing it with the node's hover gave an array no
  test can read. The page compares hovers by type first (`bridge.same_hover`).
- **A start that cannot download Python** (web). When the network or the page that holds this one refuses a download
  of Pyodide, the loading screen no longer creeps for ever: a download refused by a security policy is said at once,
  with "Try again"; a stage with no news for 120 s says so and offers "Try again", and the start goes on if the
  download comes after all.
- **Smaller faults of the web version** found by its code reviews: a window resized across the phone's width no
  longer stops the page with an error; a "How it works" scene closes when the reader goes to another screen, and one
  that cannot be downloaded says so; the language chosen is kept when the browser keeps nothing; Back with "About the
  project" open closes it and stays on the site; a figure's timer, pointer or key that outlives its chapter is ignored
  instead of shown as an error; a view that cannot be written as JSON is shown as an error over the last screen.

## [1.0.0] - 2026-11-30

The first version of the public repository: the course in a browser and on a phone beside the window, and a package
that holds only what a screen opens.

### Added
- **The web version** (`web/`): the same course in a browser, on a desktop or a phone, with nothing to install, at
  https://cassiomura.github.io/Numerical-Fundamentals/. The application's own Python package runs in the page in
  Pyodide, so every number and picture comes from the same code as the window: the cover, the six chapters with
  their laboratories, the two laboratories apart (as a layer over the page), "View code" and both languages. On a
  phone what the mouse drags a finger drags. `web/bridge.py` plays the window's
  part without Qt, `web/shell/` is the page, `python web/build.py` writes the static site, and a workflow publishes it
  to GitHub Pages at every push to `main`. Its map and its contract are in `web/README.md`.
- **The web version on a phone, reviewed as it is used.** A chapter keeps only what is needed to act and to read
  the result: its title, the choices that decide the figure, the laboratory's own sentence, the figure, the main
  command, the sliders beside the numbers they move, then the other commands; the chapter's overline, its paragraph
  and the laboratory's title are left to the desktop. The cover shows its six chapters on one screen. In a figure
  that drags, only the plot keeps the finger: the rest of the figure scrolls the page, and four arrow buttons do what
  a drag does. The browser's Back goes to the cover or closes a sheet, a chapter has an address (`#/1` to `#/6`) that
  a reload keeps, loading says its step, and a figure is drawn at a narrow phone's own width. Pressed, chosen and
  hovered states no longer rest on colour alone or stick after a tap, and the code sheet keeps the focus inside.
- **A phone's workbench.** On a phone held upright a chapter is one screen that never scrolls as a page: the
  chapter's name with Restore, "i" and View code on one row, the figure in a stage that scrolls inside itself when it
  is taller, the measures on one line, the controls in a dock at the thumb, and the main command in a foot. Moving a
  control no longer takes the figure out of view, and the stage stays where the reader left it. "i" opens what is
  read rather than operated: the laboratory's sentence, the note of the state (a dot on "i" says when it changed)
  and the definitions of the measures; Esc, Back or a tap outside closes it. The two laboratories apart take the
  same form. A phone on its side and a short screen keep the page that scrolls; the desktop is unchanged.
- **A phone's plan for every figure.** In a figure narrower than 440 px (chapter 1: 400 px) a laboratory puts its
  legend above the plot, keeps every label inside the figure and off the curves, gives the exact integral a line of
  its own, stacks the three panels of the fill-in laboratory, and fits chapter 1's height to the stage on screen
  instead of leaving an empty band. From 440 px on every figure is as it was, pixel for pixel; the window reaches
  narrower figures only in interpolation and integration, when it is shrunk under about 560 px, and there it now
  draws this plan instead of the clipped one.

### Changed
- **The repository is public** (2026-11-29). The README is written anew for a reader who arrives from outside: what
  the laboratory is, the six chapters with the conjugate gradient and the two laboratories that open apart, "View
  code", the validation against the book, and how to install it; its pictures are taken again from the window as it is.
- The About sheet names the author, with education and profile; it no longer names an employer.
- The package says what it is to an index (`pyproject.toml`: keywords, classifiers, the addresses of the issues and of
  this changelog). Continuous integration runs on Python 3.11 and 3.12, each action at the commit of its release.
- The instructions for coding agents (`CLAUDE.md`, the translation skill) keep the rules of the code and of the
  course, and no longer describe working material that is not in the repository.
- **The site is published only when everything passes**: the Pages workflow runs the linter and the whole suite before
  it builds the site, where it ran the web's tests alone (a commit whose other tests failed was published once).
- The web version's bridge and page send and keep only what the page reads (no unread field in a view, no second copy
  of a text or of a number of the window), and `app.zip` is compressed at the highest level.
- The conjugate gradient laboratory with n large keeps every run it computed: coming back to a scale or to a
  tolerance no longer computes it again.
- The docstrings of `cholesky`, `lu_decomposition`, `conjugate_gradient` and `steepest_descent` say what they return
  on a zero pivot and for a negative tolerance; nothing they compute changes.
- Which laboratories open apart is written once (`gui/lab_code.APART`), read by the window and by the web version.

### Removed
- **What no screen opened.** Since 2026-10-29 a chapter is its laboratory, yet the package still kept the old theory
  pages as data, the 22 laboratories of those pages, the view that showed them (`DocumentView`), their texts in both
  languages (421 each) and the icons only they used. They are gone, with the tests that only tested them: the
  package holds the six laboratories of the chapters and the two that open apart, and every picture of what stays is
  the same, pixel for pixel (112 pictures compared, both languages).
- The structural integrators of `ode.py` (`central_difference`, `trapezoidal`, `acceleration` and the two
  amplification factors), left from the FEA pages removed on 2026-10-29 and called by tests alone. The methods of
  the book that have no laboratory stay (divided differences, the secant, Heun, implicit Euler).
- Code that nothing used, found with vulture and checked by hand: style rules, three tints of the palette,
  `Interpolant.data_count`, `i18n.has_text`, `MainWindow.title`, eight texts no code asked for.
- The README no longer describes the double-click launcher (`Abrir Numerical Fundamentals.bat`, `run_app.py`), which
  left the repository on 2026-10-14, nor the folder `cases/`: the book's examples are in `benchmarks/humes/`.

### Fixed
- "View code" in the windows of the fill-in laboratory and of the conjugate gradient with n large did nothing; it
  opens the code beside the laboratory, as on the web version.
- On the web version, a phone's code sheet left the bar of the chapters unusable after the page changed to the
  desktop's arrangement (a phone turned, a window resized) or went to the cover with the sheet open; and the page
  keeps answering after an answer it cannot show, where its queue of requests stopped.
- In a figure as narrow as a phone's screen the quadrature laboratory wrote the exact integral over the rule's
  subtitle; there it now stands on the title's line. The window's figure is unchanged, pixel for pixel.
- At 125 % and 200 % display scaling the laboratories cut titles, tick labels, axis labels and legends (the quadrature
  lab's "Gauss-Legendre" at the top, its error plot's axis label at the bottom): their margins were measured in device
  pixels while the fonts grew with the screen. Every lab now lays out in layout pixels (`lab.size`), so its picture is
  the same at any scaling.

### Security
- A security review of the published repository and of the site (2026-11-30): nothing private and no secret is
  published; `bandit` finds nothing in the code and `pip-audit` no known vulnerability in the dependencies, at the
  versions developed on and at the newest ones.
- The Pages workflow gives the right to write the site, and the identity token that goes with it, to the job that
  deploys alone; the job that installs the dependencies and builds only reads the repository.
- The page's policy takes images from the site alone (`img-src 'self'`).
- The tests that keep personal data and input/output out of what is published also read `fundamentals_ui`, the
  licences and the files without a suffix; the local preview server listens on this machine only (`127.0.0.1`).

## [0.1.3] - 2026-10-31

### Added
- **Conjugate gradient**, a fourth method in chapter 1's "Explore the methods", beside elimination, LU and Cholesky,
  on the same system and the same picture of two lines. From a dragged x⁽⁰⁾ (or moved with the arrows), the first step
  goes along the residual and the second, A-orthogonal to it, reaches the solution; the level curves of the energy
  φ(y) = ½ yᵀA y − yᵀb are drawn through the iterates, and the panel shows the computation step by step. The third
  action brings the gradient (steepest descent) from the same x⁽⁰⁾, with its zigzag and its steps. A new b iterates
  again from x⁽⁰⁾: the strip counts zero factorizations, where LU and Cholesky reuse theirs.
- **Convergence and preconditioning**, opened by the conjugate gradient's command ("Convergence and preconditioning
  ↗") in a window of its own: the m × m grid (m = 4 … 16) with its unknowns in different scales (none, 1 to 10¹,
  1 to 10²), solved with M = I and with the Jacobi preconditioner M = diag(A): the relative residual per iteration
  against the tolerance (10⁻⁴, 10⁻⁸, 10⁻¹²) and the line k = n, and the iterations against κ₂ for every grid side. The
  strip gives n, κ₂(A), κ₂(M⁻¹A), the iterations of each method and its final error. It has its own "View code".
- New cores in `linear_systems`: `conjugate_gradient` (preconditioned by the diagonal M, or plain),
  `jacobi_preconditioner` and `steepest_descent`, stopping on ‖r⁽ᵏ⁾‖₂ / ‖b‖₂ ≤ tol. The existing cores are unchanged,
  so CAE Fundamentals' results do not move.

### Changed
- A laboratory opened apart is one window class, `LabWindow` in `gui/lab_window.py` (it replaces `gui/fill_in_window.py`).

## [0.1.2] - 2026-10-31

### Added
- **Fill-in and reordering**, a laboratory of chapter 1 opened from the Cholesky case ("Fill-in in sparse matrices ↗")
  in a window of its own. A sparse symmetric positive definite A (an arrow 5 × 5, or the 4 × 4 grid of 16 unknowns),
  its unknowns numbered in one of four orders (natural, reversed, a fixed shuffle, reverse Cuthill–McKee), is factored
  column by column: the graph of A, P A Pᵀ with its profile shaded, and L with each fill-in in gold, a new edge in the
  graph. An entry of L under the mouse says how it was computed. The strip counts the non-zeros of A and L, the
  fill-in (and how many lie outside the profile: none), the profile against the full lower half, and the
  half-bandwidth. It has its own "View code".
- New cores in `linear_systems` for it: `reordered` (P A Pᵀ), `envelope` (the profile), `fill_in` and
  `reverse_cuthill_mckee`. The existing cores are unchanged, so CAE Fundamentals' results do not move.

## [0.1.1] - 2026-10-30

### Changed
- The colours of the Python code, its tokens and the highlighter that paints them move to `fundamentals_ui/code.py`,
  the look both applications share: CAE Fundamentals' code sheet takes them from there instead of from this
  application's window, and the code panel here shows exactly the same colours.

## [0.1.0] - 2026-10-30

### Changed
- **A repository of its own again** (2026-10-29). From 2026-10-14 to 2026-10-29 the application lived inside the CAE
  Fundamentals repository as one of its wings; its history there continues here. CAE Fundamentals installs this
  repository at a tag and uses its algorithms (Gauss elimination, PA = LU, Cholesky, the Gauss-Legendre rules) and
  its look (`fundamentals_ui`: the colours, the base style and the controls that answer the hand).
- **An application of its own**: its own window, with the language box at the right end of the chapter bar (the first
  run follows Windows, the choice is remembered), Ctrl+Q, its own taskbar entry and settings, and its own version.
- **A pure numerical methods course**: the cover says "a first course in numerical methods" and each chapter's card
  states its own problem (A x = b, f(x) = 0, more data than unknowns, a curve through known values, an integral from
  a few values, y′ = f(t, y)). The FEA application pages, their laboratories, the "Show FEA applications" button,
  Ctrl+Shift+F and the chapter's left column are removed: each chapter is its laboratory.
- Chapters now open on their main laboratory with optional "View code" reading units alongside the experiment.
  One actual function is shown first; related functions open on demand, line notes highlight its operations,
  and a verified Humes topic points to further study. The panel follows the mode and language and moves below
  the experiment in narrow windows. Theory subpage navigation/cards and the "In the journey" footer are removed.
- Systems keep their matrix visible, remove the data/quality toggles and prominently display conditioning measures
  with named matrix/perturbation parameters. Roots open directly in comparison, displaying final root error,
  iterations and the actual stop reason while retaining residual-based stopping.
- Least squares adds symbolic residual squares in the point fit and an automatic monomial/orthogonal basis
  experiment with one, two or three functions. Interpolation supports dragging ordered interior nodes along the
  reference function, fixed endpoints, keyboard movement and a custom-distribution state.
- Gauss contributions are drawn as complete signed rectangles with mapped weights as widths; all three errors
  stay visible inside the laboratory at the same evaluation budget. The ODE Overview step inspector is removed.


### Added
- `AGENTS.md`, the rules of the project as one text for every coding agent; `CLAUDE.md` only imports it. The procedure
  for the Portuguese texts (`.claude/skills/translate-topic/SKILL.md`) is published with it, rewritten for the present
  layout of the texts.
- Tests that keep what was only written as a rule (`tests/test_repository.py` and additions to `test_package.py` and
  `test_gui_data.py`): the private material stays out of the repository and is not named by the published files;
  no path of a machine, address or secret is published; the instructions are short enough to be read whole and
  name only files that exist; every text file is opened with its encoding; the window never reaches the network and
  writes no file; the laboratories never load the window; no routine of NumPy or SciPy replaces a method outside the
  independent check; the window names no commercial product and no page by its position.
- The cover in the README, beside a chapter, both taken from the window as it is.
- Tests that keep the architecture: only `gui/` imports Qt, the cores depend on nothing but each other (and NumPy),
  and the window never loads the validation of the cores.
- A double-click way into the window, without a terminal: `Abrir Numerical Fundamentals.bat` and `run_app.py` prepare
  a private Python environment on the first run (the requirements are read from `pyproject.toml`) and open the
  window from it.
- Contextual access in the six main laboratories: beside what the laboratory shows, a link named after the concept
  opens its page and changes with the mode or method on screen ("How does LU work?", "How does Cholesky work?",
  "Understand conditioning", "Understand Newton", "Understand the fixed point", "Understand the fit of points",
  "Understand the projection", "Why does an orthogonal basis simplify?", "Understand the interpolating polynomial",
  "Why do the nodes and the pieces matter?", "Understand Hermite", "Understand trapezoids and Simpson", "Why these
  points?", "Understand Euler", "Understand RK4", "Understand accuracy and stability"). The laboratory keeps its state.
- "In the journey": one line at the foot of every Overview says where the chapter comes from and where it leads.
- Chapter 1: "Swap the equations" in the LU mode. The two lines and the solution stay, the rows of A and b change
  places, and partial pivoting puts them back: P stops being the identity while L and U are the ones of before.
- The About sheet lists the results the pages take from the reference book, in the book's own numbering.
- The cover as a journey: the six chapters stand one below the other along a thread of numbered nodes, in the order in
  which they build a finite element solver, and each card carries one sentence about what the chapter adds to the story
  (from the global system K u = F to its evolution in time); the title and the sentence of the project stand at the
  left in a wide window and above the journey in a narrow one. The chapter bar is now the same on the cover as in a
  chapter (the "Home" button shows where the window is). A discreet round button at the top right opens a sheet that
  comes from the right edge with the author of the project and the main literature of the course (Humes et al.,
  Noções de Cálculo Numérico, McGraw-Hill do Brasil, 1984); Esc, its close button or a click outside put it away.
  The status bar (a help line and a log button) is gone; the log opens with Ctrl+Shift+L.
- The left column of every chapter is larger and fuller: a heading with the chapter's number, name and sentence,
  12 pt rows with a numbered circle for each fundamentals page (as on the cover), and a wider column (300 px).
- The cover (first version): the window opens on the map of the project, a title, one sentence and six tiles in the order of the
  journey (linear systems, roots, least squares, interpolation, numerical integration, ODEs). Each tile shows its
  chapter's method at work in one picture, computed by the cores from the example of the chapter's own laboratory
  (two lines crossing at the solution found by elimination; Newton's tangents on the cubic; five values of x² and
  their least-squares line with its residuals; Runge's function and the polynomial through five of its values; the
  trapezoids of the repeated rule under the square root; the exact decay with eight steps by Euler and by Runge-Kutta
  4), then the chapter's number, its title and the fundamentals inside it, read from the titles of its pages. A click,
  Enter on a tile reached with Tab or the arrow keys, or the keys 1 to 6 open the chapter; the "Home" button at the
  left of the chapter bar (Alt+Home) comes back, and the page left keeps its laboratories as they were. The tiles
  answer on the press, are let go by dragging the pointer away, and move as critically damped springs from the value
  on screen (at once when Windows' animations are off); three, two or one per row with the width of the window, the
  whole map on the first screen of a usual desktop window. English and Português.
- Chapter 1, Linear systems, redesigned: an Overview with one laboratory
  on a 2 × 2 system, each equation a line and the solution their crossing, in three stages. Understand the system: a
  line is dragged (or b₁, b₂ moved) and its right-hand side really changes. Explore the methods, one at a time on the
  same A and b: elimination (E₂ ← E₂ − α E₁ played frame by frame, every frame a real equivalent system whose solution
  is computed again; then y, then x), PA = LU (factor, Ly = Pb, Ux = y, then new right-hand sides with the same
  factors, the factorizations and the right-hand sides solved counted from what was computed) and Cholesky (the
  symmetric pair, L entry by entry, Lᵀ its mirror, the factor reused). Assess the solution: the family
  A(ε) = [[1, 1 − ε], [1 − ε, 1]] with the known reference x* = (1, 1); b is perturbed by δ‖b‖ along (1, −1), the
  perturbed system is solved numerically, and the changes of the data and of the solution stand beside κ₂(A); the window
  stays until "Fit to the solution" is asked, a solution beyond it is said on the plot, and the scaled residual
  η = ‖b − A x̂‖₂ / (‖A‖₂‖x̂‖₂ + ‖b‖₂) is shown on demand (its zero cases named), apart from the error. Three fundamentals
  pages: LU with pivoting (choose the pivot, swap, eliminate, identify L and U, substitute, reuse; a zero pivot, a pivot
  of 10⁻¹⁷ with and without partial pivoting, a 3 × 3 with an exchange at its second column), Cholesky (column by
  column on a positive definite, an indefinite and a semidefinite matrix; a failed root is not called a singular
  matrix) and Conditioning (the same relative change of b in every direction and its image; the bound with κ₂; why a
  small residual does not guarantee a small error; the Hilbert matrices as an optional advanced example). An "FEA
  application" page: K u = F of a bar of four elements, where the supports decide the matrix (a rigid-body mode without
  them, an ill-conditioned K on a weak spring) and the load cases reuse the factor.
- `linear_systems.singular_values` (one-sided Jacobi rotations), `norm`, `residual` and `scaled_residual`.
- Shared laboratory pieces (chapter 1): a command that names its next step (`Lab.naming`), frames of different
  durations (`Lab.frame_time`), a figure that keeps its height (`Lab.stretch`), the secondary commands of a titled lab
  beside its title, and in `explorers/linear_systems.py` a panel laid out in pixels (`Sheet`, `Grid`, `Words`,
  `split_boxes`) and `Factors`, a factorization kept while its matrix stays the same.
- Chapter 3, Least squares and orthogonal bases, redesigned: an
  Overview with one approximation laboratory, f(x) = x² on [0, 1] against a line g(x) = a + bx moved by two sliders, by
  two handles on the figure or by the arrow keys, in three modes of free access that share the line. "Fit points": five
  data, the vertical residuals and S = Σ rᵢ²; "Show best fit" puts the line where the normal system puts it
  (g = x − 0.17, S = 0.0224). "Approximate the function": the whole parabola and E = ∫ (f − g)² dx, the line kept from
  the first mode (g = x − 1/6, E = 1/180 on demand). "Explore the basis": a slider turns the canonical basis {1, x}
  into the orthogonal {1, 2x − 1} through real bases {1, (1 + t)x − t}; the line and E stay, the basis functions and
  the coefficients change, and ⟨φ₀, φ₁⟩ is computed at every position; on demand the coefficients are moved one at a
  time in either extreme, and φ₂ = 6x² − 6x + 1 is added to the best line with its coefficient from 0 to 1/6
  (E = (1 − t)²/180), an experiment with its own state. No "Next" buttons. Three fundamentals pages: fitting points
  (five dragged values, three families linear in their coefficients, the table of residuals, Bᵀr = 0 measured; the
  normal system BᵀB c = Bᵀy), approximating functions (the midpoint sum Q_N against the integral E, the line fixed or,
  said as such, recomputed for each N; space, inner product, projection) and orthogonal bases (the Gram matrix, the
  level curves of E in the plane of the coefficients turning with the basis, the coefficients kept when an orthogonal
  function is added; conditioning, κ₂(BᵀB) = κ₂(B)² and QR as a closing detail). An "FEA application" page: the
  element stresses of a bar fitted by a continuous nodal field (data, space, weights, field, residuals), with the
  quadrature weights or equal weights, measured against the exact stress; least squares in L² told apart from
  Galerkin's orthogonality.
- `least_squares.weighted_inner_product` (each point of a table with its own weight) and
  `least_squares.orthogonal_coefficients` (with an orthogonal basis, each coefficient on its own).
- Shared laboratory pieces (chapter 3): a slider may show a value between two of its positions (a computed optimum:
  the slider stands beside it and the text shows the value itself), name its two extremes (`Control.ends`) and ask for
  a width (`Control.width`); a control may keep a line to itself (`Control.alone`: the selector of modes above the
  controls of each mode); the controls follow the settings after any command; an Overview may have its own title
  (`Overview.title`) while the chapter bar keeps the short name; the commands beside a lab's title go under it in a
  narrow window for every titled lab (they were clipped at the right edge).
- Chapter 2, Roots of equations, redesigned: an Overview with one
  root laboratory, x³ − 2x − 5 = 0 from the same x₀ (2 first; 0, 0.8 and 3 offered) with the same residual test
  |f(x_k)| < 10⁻⁸, stepped one iteration at a time by the fixed-point iteration of φ₁(x) = ∛(2x + 5) (the cobweb between
  y = φ(x) and y = x) and by Newton (the tangents to f) on the same x axis, the history of both beside the figure, the
  end of each run said with its numbers, and a point outside the window marked, never hidden. Two fundamentals pages:
  the fixed-point iteration (four rewritings of the same equation, φ₁, φ₂, the slope frozen at x₀ and Newton's φ; the
  error against k; the guarantee φ(I) ⊆ I, |φ′| ≤ q < 1 drawn on [2, 3]) and Newton's method (three functions: fast
  convergence with e_{k+1}/e_k² against f″(r)/(2f′(r)), a large step, another root, a horizontal tangent that stops the
  run, an exact cycle; Newton as the fixed point of φ_N with φ_N′(r) = 0; Newton for systems as a closing detail). An
  "FEA application" page: residual, tangent stiffness and the linear system of each iteration, and a shallow two-bar
  truss (geometric nonlinearity, limit load in closed form) solved in 1 to 8 load increments with the tangent updated
  (Newton-Raphson) or frozen per increment (modified Newton, a fixed-point iteration).
- Shared laboratory pieces (chapter 2): commands under the figure (`Lab.commands_below`), secondary commands beside the
  controls (`Action.top`), frames played by a command (`Action.motion` "step" or "run", `Lab.advance`, `Lab.at_rest`),
  a sentence beside the controls (`Lab.lead`), a command that opens a page (`Lab.link`), commands shown per mode
  (`Lab.offered`), a hand pointer over what can be dragged (`Lab.grabbable`), and an Overview card without a title.
- `roots.fixed_point_iteration`, `roots.newton_phi` and `roots.newton_iteration`: the residual-tested cores of the
  chapter, Newton written as the fixed-point iteration of φ_N.
- Shared laboratory pieces: a table beside the figure (`Lab.table_beside`); shortcut values written 2, not 2.0.
- Chapter 5, Numerical integration, redesigned: an Overview with one
  quadrature laboratory, one plot of the rule chosen (trapezoids, Simpson or Gauss-Legendre) against the exact integral
  written on it, at m = 3, 5, 9 or 15 points: composite rules on N = m − 1 subintervals, Gauss-Legendre with n = m
  points; four integrands (eˣ on [0, 1] first, Runge's function, √x, sin 5x), the evaluations counted while each core
  runs, the three errors |Q − I| with two digits (scientific notation) and Q beneath, with a computed zero and a difference at rounding level said as such, the weights and
  contributions under the pointer, the error against m on demand. Two fundamentals pages: trapezoids and Simpson (the
  pieces, the gap f − p whose integral is the error, the observed ratio when h is halved), and Gauss-Legendre (the rule
  used step by step with its table, exactness on the monomials, Legendre's polynomials with their roots and checks,
  Newton's iterations on demand, the weights, the map to [a, b] and the proof of the degree 2n − 1). An "FEA application"
  page: the reference element and the Jacobian, points per direction, and a four-node quadrilateral whose stiffness is
  integrated with 1 × 1, 2 × 2 or 3 × 3 points (exactness on a rectangle, not on a distorted element; the zero-energy
  hourglass mode of reduced integration; the excess stiffness of 2 × 2 in bending).
- `integration.gauss_points(a, b, n)`: the Gauss-Legendre points and weights moved to [a, b], reused by the rule and the
  laboratories.
- Shared laboratory pieces: a table under the results strip (`explorers.lab.Table`), metrics with the colour of their
  panel and a second line, controls and results that wrap in a narrow window (`gui/lab_views.FlowLayout`), and a figure
  height that can grow when its panels are stacked (`Lab.height_for`).
- Chapter 4, Interpolation, redesigned: an Overview with one unified
  laboratory (Runge's function through n = 3 to 21 nodes by a global Lagrange polynomial on equally spaced or Chebyshev
  nodes, lines in pieces, or cubic Hermite pieces with the analytic slopes; the largest error sampled on 2001 checking
  points; a stable scale, a "Fit to the curve" toggle and a visible alert when the curve leaves the window; the
  original function drawn light and wide, a legend as large as the controls; 5, 11 and 21 nodes offered first, a small
  slider for the other values), three short fundamentals pages (polynomial interpolation, reliability, Hermite) read as
  observe, experiment, explain, each with its own experiment, and an "FEA application" page that holds every
  application: shape functions, a tapered bar (linear elements) and a cantilever (cubic Hermite elements) assembled and
  solved by the app, element size and order, cautions for reading results.
- New readable cores in `interpolation.py`: equally spaced and Chebyshev-Lobatto nodes, barycentric weights and
  evaluation, divided differences, lines in pieces, the cubic Hermite basis with its slope and curvature, cubic Hermite
  pieces. Checked against SciPy in the tests.
- Shared pieces for every chapter that is redesigned next: the charcoal and cyan theme, the page model
  (`gui/chapter_pages.py`), the laboratory (`explorers/lab.py` and `gui/lab_views.py`: few controls, shortcut values
  before a small slider, controls shown when they apply, plot commands and toggles, a strip of results with a note), the
  Overview and
  document pages (`gui/page_views.py`), the column with a numbered "Fundamentals" group and an "FEA application" entry,
  and the state of every laboratory kept between pages and languages.
- Two languages, English and Português (Brasil): a box at the right end of the chapter bar changes the interface and the
  explanations at once (the page, the topic and the example open stay), English until the reader chooses, the choice
  remembered. The texts are asked for by key (`i18n.get_text`) from JSON catalogs, and the code stays in English. All six
  chapters are translated (interface, Overview, theories, equations, the parts of the code, notes, the interactive views,
  the Compare views and the pictures), following the vocabulary of Humes.
- The topic "Legendre polynomials and their roots" in numerical integration (Humes, Table 2.1 of chapter 6): the
  polynomials, orthogonal on [-1, 1], and their roots found by Newton's method, with an interactive view.
- Project skeleton: package, tests, lint and CI.
- Arithmetic: IEEE double, exact rational, and the book's floating-point system F(B, t, m, M) on exact fractions, with
  rounding (ties away from zero), chopping or ties to even after every operation, operation counts and a trace.
- Expressions: safe parsing of formulas (no `eval`), evaluation in any arithmetic, LaTeX for the window.
- Chapter 1, floating point: operations step by step with their rounding errors, representation in base B, the system
  F(B, t, m, M) enumerated.
- Chapter 2, roots of equations: isolation by a sign table, bisection, fixed-point iteration (Theorem 3.1 and
  Corollary 3.1 checked on the problem), prescribed precision, Newton's method (convexity conditions and a sign-change
  certificate), secant method.
- Case notes of three kinds: verified, known difference, expected failure; a test checks every case against its note.
- Compare view: the chapter's methods on convergence, cost, robustness and rounding.
- Window: Core card per chapter, step blocks with numbered equations and their theory, a stepper over the plot and the
  book-style table, light and dark themes.
- Chapter 3, linear systems: Gaussian elimination with the multipliers kept below the staircase, with or without
  partial pivoting; PA = LU; iterative refinement with the residual in 2t digits; the inverse; Gauss-Seidel with
  Sassenfeld's criterion, the row criterion and Prop. 8.1; operation counts equal to the book's Table 3.1, and a
  Compare view (convergence, cost against Cramer, robustness, rounding).
- Newton's method for systems (chapter 2, section 5), each step solved by Gaussian elimination.
- Exact arithmetic (fractions) for the book's examples worked by hand, in cases and in the window.
- Chapter 5, polynomial interpolation: the Vandermonde system (with slope rows, Hermite, as the beam element builds
  its shape functions), Lagrange's form with the basis view (the shape functions of the 3-node bar), the truncation
  error bound (4.2) against the truncation error and the total error, and a Compare view: one polynomial against the
  piecewise linear and quadratic interpolants of finite elements on Runge's function.
- Beyond the book in chapter 3: the condition number κ∞(A) in the results, Jacobi's iteration, and symmetric positive
  definiteness as a convergence hypothesis of Gauss-Seidel.
- Core cards: "In CAE Fundamentals", where each chapter is at work in the finite element solver.
- Chapter 6, numerical integration: the repeated trapezoidal and Simpson rules with the error bounds (1.12) and
  (1.21), digit by digit with the book's 8 digits; Gauss-Legendre with `legendre_rule(n)`, the points and weights for
  any n computed as the roots of the Legendre polynomial by Newton's method (the book's Table 2.1 to 8 decimals); a
  Compare view of the error against the evaluations of f.
- Chapter 4, least squares: the normal system for any basis, with a discrete (table) or continuous (Gauss-Legendre)
  inner product, the orthogonality of the residual, and a Compare view of the conditioning of monomials against
  Legendre polynomials. Example 3.1 is a known difference: the book takes cos 4.5 as positive.
- Chapter 7, ordinary differential equations: Euler, Heun and the classical Runge-Kutta method for one equation or a
  system, the book's Examples 2.1, 3.1 and 3.2, the absolute stability |R(h lambda)| <= 1 as a hypothesis, the phase
  plane, and a Compare view of the observed orders 1, 2 and 4.
- Library comparison (`library.py`): every case solved again by the NumPy/SciPy routine doing the same job, shown in
  Results; "same" checks must agree to rounding, "reference" checks reproduce our method's own error; a test runs it
  for every case. SciPy is optional at run time (extra `library`).
- The result digit by digit: the significant digits that agree with the exact value (or the library) in ink, the
  others in red pencil, with the count.
- A still picture of every topic's idea (`illustrations.py`, numbers from the readable cores): side by side on the
  Overview (beside its principle; a click opens the topic), beside the principle of the topic page and above its theory.
- An interactive view for every topic, in place of Run and the book's table (`explorers/`, one module per chapter,
  and one generic `gui/explorer_views.ExplorerView`): sliders or buttons with the book's choice (and a "Book's
  example" reset), the piece under the mouse explained, the exact value, the method's value and its error, and the
  law of the method measured live (h², h⁴, correct digits doubling, κ times the data). Draggable data where it
  teaches: the points of a least squares fit, Hermite's slopes, the start of Newton for systems. Jacobi beside
  Gauss-Seidel and linear pieces beside one polynomial, for contrast.
- Chapter 6, Ordinary differential equations, redesigned: an Overview
  with one time evolution laboratory, y′ = −λy, y(0) = 1 on [0, 4] against e^(−λt), built by the general integrators
  with Euler and the classical RK4 on one plot: a click on a curve, or on its name in the legend, examines that method
  (the other fades; a click again returns to both), and the equation is written large above the plot. Two sliders
  change real quantities: the step h = 4/N (N from
  160 to 4, the instants t_n = 4n/N) and the decay rate λ (0.5 to 4). The strip reads the largest error at the computed
  instants (named so, not a maximum over the interval), the evaluations of F the integrator made, and the behaviour of
  the method on this problem, classified from its amplification factor: decays without alternating, decays with
  alternating sign, vanishes after one step, does not reproduce the decay, grows artificially. One sentence follows the
  state. The window is stable around the reference; every value outside it is marked on the edge, and "Fit to the
  trajectory" follows the values instead. On demand: "Examine a step" (a second panel on one interval of the method
  examined, chosen by a slider or a click on its trajectory and kept at the same instant when the mesh changes: the
  numerical state, the solution that passes through it, the slope of Euler or the four evaluation states and slopes
  of RK4 one at a time, and the result); the two presets that only set the controls and "Fit to the trajectory" are
  quiet commands. Values that stop being finite end the drawn trajectory and are reported. Three
  fundamentals pages: Euler (the errors really computed with h, h/2 and h/4, over the interval and in one step started
  at the exact value), Runge-Kutta (one step by Euler, Heun or RK4 with every state and slope it used; the same
  refinement with two and four slopes) and Accuracy and stability (the factor R(−q) of Euler and RK4 against e^(−q),
  q = λh, beside eight steps of the integrators; stiffness; the implicit Euler method, each step solved by Newton, on
  demand). An "FEA application" page: M ü + C u̇ + K u = f as a first-order system in time, and one undamped mode
  ü + ω²u = 0 integrated as the system (u, v), with its amplitude and its phase error measured against hω.
- Chapter 6, "FEA application" page, refined with the structural dynamics book of A. Alves Filho (items 4.12.4 to 4.12.6 and
  chapter 3): the oscillator laboratory has two more integrators of the equation of motion itself, the central difference
  method (explicit, stable up to hω = 2, period shorter) and the trapezoidal rule (implicit, stable for every hω,
  period longer), computed by `ode.central_difference` and `ode.trapezoidal` for matrices M, C, K (the systems solved,
  never an inverse) and checked against the closed forms and a first-order reference; the amplitude and the phase
  error are read from what one step does to the mode (`central_difference_factor`, `trapezoidal_factor`, R(i hω) for
  the others) and agree with the computed state for Euler and RK4. The page names direct integration, the mass
  matrices, the choice of the step from the highest frequency of interest, the cost of an implicit step, and its
  reference.
- `ode.euler_step`, `heun_step`, `runge_kutta4_step` (each returns the next value and the stages it evaluated), `march`,
  `implicit_euler_step` / `implicit_euler` (the step's equation by Newton's method) and the amplification factors
  `euler_amplification`, `heun_amplification`, `runge_kutta4_amplification`, `implicit_euler_amplification`.
- Shared laboratory pieces (chapter 6), in `explorers/ode.py`: `draw_step` (the anatomy of one step), `beyond` (each
  computed value outside the window marked on its edge), `Run` / `run`, `step_size`. In the window, a laboratory with
  more than four plot commands wraps them to a second line in a narrow window; `Action.quiet` (a discreet command) and
  `Lab.clickable` (a pointing hand over what answers a click).

### Changed
- The requirements carry the range that was tested (`numpy>=1.26,<3`, `matplotlib>=3.8,<4`,
  `PySide6-Essentials>=6.7,<7`): from the versions the application was developed on to the newest ones of October
  2026 (NumPy 2.5, matplotlib 3.11, PySide6 6.12), checked on a clean copy with Python 3.11 and 3.12. A next major
  version stays out until it is tried.
- The workflow of the tests gives its token read access only.
- Code and architecture audit. The package now reads as two halves. What the window shows: the readable cores, the
  laboratories (`explorers/`), the pages and the views (`gui/`), the texts (`i18n/`). What checks the cores: the new
  subpackage `validation/` (the case reader, the problems, the expression parser, the records, the results, the
  analysis, the comparison with NumPy and SciPy, the observed order), which only the tests and scripts use; the
  scripts that imported `numerical_fundamentals.analysis` or `.cases` now import `numerical_fundamentals.validation.analysis`
  and `.validation.cases`. The list of the six chapters has its own module, `chapters.py`, so the window no longer
  loads the case reader to know their names. The window is the same, pixel by pixel, on every page in both languages.
- Names that came from earlier designs say what they are now: the right column is `CodePanel` (it was `DetailsPanel`,
  with "Theory" object names), a control's first value is `Control.initial` (it was `book`), the style sheet of the
  pages is `pages_sheet`. The constructor of the laboratory view (180 lines) is a short one and six named parts; the
  card and the round button of the cover share one base, `Pressable`.
- The tests of the window destroy each test's window instead of only closing it: a closed window stayed alive and
  every later one styled it again, so the suite grew slower from test to test (19 minutes; now 1).
- Final content audit, every chapter. Each of the 16 fundamentals pages now opens from what the main laboratory showed
  (what was done, what was seen, with the numbers of its opening state, and the question that raises) before the
  formulation; a lab on a page that leaves the laboratory's example says so and why.
- Less text around a laboratory: one sentence above it (the laboratory's own question is gone); its note is the
  tooltip of a lamp in the results strip (a click or Enter shows it too); its caption opens with "Measures" and is
  closed at first; the cards of the Overview carry the number, the icon and the name of the page, nothing else.
- Chapter 4: the labs of "Polynomial interpolation" and "Hermite interpolation" open on the laboratory's own data, the
  five equally spaced values of Runge's function and the piece of its cubic Hermite interpolant between 0 and 0.5
  (and its neighbour), with the function drawn under them; they are dragged from there.
- Chapter 2: the lab of the fixed-point page opens on the laboratory's start, x₀ = 3; one hint to drag the start, not two.
- Chapter 3: the modes of the laboratory are no longer numbered (they are free); the mode of the points draws x²,
  where they come from, behind them; the integrated squared error is written ‖f − g‖².
- Chapter 5: the five steps of Gauss's rule are the headings of the table of its lab, not a list on the page.
- Notation, one meaning per symbol where two met: ε_mach = 2⁻⁵² is the machine epsilon everywhere (it was u in chapter 1
  and ε in chapter 5); x* is a reference solution, x̂ a computed one and x̃ the solution of a perturbed system, on the
  pages and in the labs of chapter 1; E is Young's modulus only (the largest error of chapter 6 is e_max). R stays both
  the force residual of chapter 2 and the amplification factor of chapter 6, the usual symbol of each field.
- The links between chapters on the pages have neutral titles ("Link with chapter 5"), and no page refers to another
  by its position or supposes that it was read first.
- Portuguese: "Visão geral", "aplicativo", "nós igualmente espaçados", "cota" for a bound and "precisão dupla" are used
  throughout; the button back to the cover reads "Início".
- The main command of the laboratories of chapters 1 and 2 stands out: a large button filled with the accent (Factor,
  Solve Ux = y, Animate), the toggles of the top row as chips (View the system's data, View the quality of the
  solution, Compare methods, Why does it work?) instead of small grey words; a lab's secondary commands wrap under its
  title in a narrow window. In chapter 2 the buttons that advanced one step are gone: a slider under the figure walks the
  run, stage by stage, with the start still dragged on the figure; Animate plays from where the slider is, pauses, and
  offers Replay at the end.
- `linear_systems.condition_number` is now κ₂(A) = σ_max / σ_min, from the singular values: no inverse is formed. The
  texts that named κ∞ (the least squares views, the Vandermonde note, the result lines) name κ₂.
- Roots of equations, the Overview's laboratory: one method at a time on one large picture, chosen by "Fixed point |
  Newton" (Newton first), the same equation and start for both, each method keeping its own progress. The start x₀ is
  dragged on the picture (or moved with ↑ ↓), and the first step is drawn at once; "Next step" plays one iteration in
  three short stages, each said in one sentence (Newton: to the curve, the tangent, its crossing; fixed point:
  vertically to y = φ(x), horizontally to y = x, the next input), "Animate" plays every step to the end and reads
  "Pause" meanwhile, "Restart" goes back to x₀. Under the picture only the step's numbers (3.00 → 2.36), with as many
  decimals as tell them apart. When the steps get short the window narrows by factors of 10 around the step, said on
  the picture; a point beyond the window is marked on its edge and said; the end of the run is said with the residual,
  not confused with the error. "Compare methods" shows both whole paths side by side with a short synthesis, and "Why
  does it work?" opens the method's page. Newton from x₀ = −1.75 wanders to the limit of 50 iterations: shown as it is.
- The redesigned pages in an Apple-style pass: choices on one dark track with a lighter pill that slides to the chosen
  one (interruptible, no overshoot, instant when Windows animations are off), pressed states shown on the press, cards
  and asides told apart by tone instead of borders, stronger titles, a calmer results strip, the scale notice in the
  figure's corner instead of over the curve, and dragged points that keep their distance from the pointer.
- The theme: charcoal tones with a cool tint, cyan accent, Segoe UI for the interface and headings (all chapters).
- Interpolation: the texts that confused the maximum degree with the exact one, generalized error orders without their
  hypotheses or presented every shape function as a Lagrange polynomial were rewritten; n is the number of nodes.
- The chapters follow the story of the mathematics: 1 linear systems, 2 roots of equations, 3 least squares,
  4 interpolation, 5 numerical integration, 6 ordinary differential equations; the window opens on linear systems.
- Trapezoids and Simpson are one topic, the first strategy of integration: integrate the interpolant.
- Gauss-Legendre finds its points with Newton's method of chapter 2 (`integration.legendre_rule` calls `roots.newton`).
- Least squares solves its normal system by Cholesky; a dependent basis stops as singular.
- Every topic shows what it leads to ("Next").
- Chapter 3 (linear systems) is now the chapter of the direct solvers of K u = F: PA = LU explained stage by stage
  (P, L, U side by side, PA = LU after every stage, the cost of many right-hand sides), Cholesky A = LLᵀ (new, with a
  singular case without supports) and conditioning on the Hilbert matrices H₂ to H₁₄, each compared with
  numpy.linalg.solve. Gauss-Seidel and conjugate gradients were removed; an Overview note explains direct against
  iterative solvers (a sparse direct solver against a preconditioned conjugate gradient).
- Organised by topic: the left column lists the chapter's Overview, its topics and Compare; a topic page shows the
  principle, the method's equations, its Python code and one example (with variants) run by its own Run button. The
  Problem, Method and Results blocks are gone; the result is shown beside the figure after Run.
- The Overview reads as one block per topic, in the topic order: the principle (a headline, a formula that completes
  the picture's own, a sentence or two, a link) with its picture beside it, in a centred reading column; "In a finite
  element solver" and "Next in Quarteroni" are set apart by a coloured rule.
- Every topic says first what it is for ("Why", `CoreItem.goal`), then its idea in plain words, told as its picture
  shows it (the trapezoidal rule: sections of width h, a trapezoid under each, the sum of their areas). The topic page
  opens with the same block as the Overview (`PrincipleBlock`), in the same centred column; the pictures in the window
  leave their title to the headline beside them.
- The explanations read like a book: Cambria at 12 pt with a book's leading, a softer white, and their plain-text
  notation typeset (`gui/prose.py`: x_n, x_{n+1}, h^(n+1), phi, f', x-bar become xₙ, h with a superscript, φ, f′, x̄;
  functions of the code in monospace).
- A topic page opens with the headline of its principle (the Overview's), the principle in a reading column, larger
  equations (display fractions) with discreet numbers; the output appears only after Run, the idea above keeping the
  room it needs and the example in sight. The theory panel no longer repeats the picture beside it.
- Book tables show their column titles typeset as the book writes them (f(xₙ), |xₙ − xₙ₋₁|), not their keys.
- Every method is a short, readable function (its numerical core) that returns what it computed; the book's tables,
  the figures' steps, the hypotheses and the stop reasons are built around it in `records/`. The Code panel shows the
  core that runs, without docstrings, with its parts described and marked in the code.
- IEEE double only: the cases lost their `[arithmetic]` table. A printed answer key is matched digit by digit (the
  result rounded to the printed decimals); tables the book computed with 3 or 8 digits became known differences.
- Chapter 1, floating point, became an appendix (numbers of the machine; cancellation, a new example on e⁻²⁰).
- Chapter 3 gained the topic "Sensitivity: the condition number"; conjugate gradients and splines are announced as
  planned topics, from the MAP3121 syllabus.
- The look of 3Blue1Brown's videos, in one dark theme: manim's colours, each with one meaning (blue the function,
  yellow what is computed now, teal the solution, red an error, gold a step), shared by the window, the figures and the
  pictures (`palette.py`); the figures lost their ruled paper for thin axes over a faint blue grid, with labels and
  formulas in Computer Modern. The light theme and its switch are gone.
- The Python code panel is coloured as VS Code's Dark+ theme colours Python.
- Headings in Bahnschrift (DIN 1451 lettering); sections marked by a rule instead of filled bars.
- Chapter 5: the two cases built on finite element examples became general ones (Lagrange's form of Example 2.1 and
  a two-point Hermite cubic).
- Core cards say where each chapter is at work inside a finite element solver in general terms, without naming the
  code of a particular solver.
- At most five cases per chapter, chosen for what they show about a finite element solver.
- The cores of `ode.py` take the interval and the number of steps, `euler(F, t0, tF, y0, N)`, build the instants as
  t0 + n (tF − t0)/N instead of from a rounded step, name the slopes k₁ … k₄ and the index n, and return the solution
  together with the stages of every step.
- Every chapter is now redesigned: the window tests of the older page kind show chapter 6 that way through a fixture.

### Removed
- Leftovers of earlier designs: fourteen fields of the theme that nothing read, the style rules of widgets that no
  longer exist (a status bar, a progress bar), the badge of an icon, five interface texts of pages that are gone
  (in both languages), a colour of the palette, a signal nobody listened to.
- The citations of sections of the reference book inside the prose (they are on the About sheet), the name of the
  structural dynamics book and the numbers of its equations on the FEA page and in the code notes of chapter 6 (the
  attribution returns when this app is joined to the finite element one), the expandable on the barycentric form
  (chapter 4, now one sentence), the summary and the repeated cautions of the FEA page of chapter 4, and the long list
  on the spectrum of chapter 6 (now two short sections: how the step is chosen, explicit or implicit).
- The older page kind, which no chapter reached any more: the topic page (the method with its numbered equations, an
  example and Run, its figure, the book's table, the result with its agreeing digits and the comparison with the
  library), the theory panel and the note panel, the Overview card and the still pictures, the Compare tabs and the
  generic interactive view (`gui/explorer_views`, `explorers.base.Exploration`, `figures`, `illustrations`,
  `gui/equations`, `gui/theory`, `gui/summaries`, `gui/core`, `analysis.compare_chapter`). The window now shows only
  the Overview, the fundamentals and the FEA page of each chapter, with the code of a page in the Details panel
  (`code_notes.TOPIC_CODE`; the per-method `METHOD_CODE` is gone). A topic in `chapter.toml` is its name, its example
  case and its variants: the titles and principles it carried were shown only by the older page. The texts of the
  interface and of the content that only it used left the catalogs, and so did the icons of the result badges.
- For chapter 1 (Linear systems): its Compare page (the book's count for Cramer's rule stays in
  `records/linear_systems.cramer_operations`, still checked against Table 1.1), its old Overview card, its three
  pictures and explorers, and `linear_systems.inverse` and `infinity_norm`.
- Least squares: its Compare page (the canonical and the orthogonal basis are compared on the same line in the
  Overview's laboratory and on the Orthogonal bases page), its old Overview card, still pictures and interactive
  views. The book's cases stay as the validation of the cores.
- Roots of equations: the topic "Newton's method for systems" (now inside Newton's page; its book case is a variant of
  Newton), the Compare page (the comparison is the Overview's laboratory), the old Overview card, still pictures and
  interactive views of the chapter.
- Numerical integration: the topic "Legendre polynomials and their roots" (its content moved into Gauss-Legendre; its
  book case is now a variant of that topic), the Compare page (the comparison is the Overview's laboratory), the old
  Overview card, still pictures and interactive views of the chapter.
- Interpolation: its Compare page (the comparison against n moved into the Reliability laboratory), its old Overview
  card, its three still pictures and its three topic explorers, replaced by the new pages. The book's cases are no
  longer shown on its pages; they remain as the validation of the cores against the book (tests).
- The floating point appendix, the planned splines topic, and the case "x⁴ + 1 by Gauss-Legendre with 3 points".
- Gauss-Seidel (core, cases, view), the planned conjugate gradients topic and the 2 × 2 sensitivity example of chapter 3.
- The t-digit and exact arithmetics (`arithmetic.py`), the operation counts, the "rounding" axis of Compare, and the
  methods kept only for hand arithmetic or not used by any topic: bisection, isolation by a sign table, prescribed
  precision, iterative refinement, the inverse, Jacobi, Sassenfeld as a method (it stays as a check of Gauss-Seidel),
  the enumeration of a floating-point system and the operations step by step.
- The Compare page of the Ordinary differential equations chapter (its error against h is now the refinement
  laboratories of the Euler and Runge-Kutta pages), its old Overview card, its two pictures and its interactive views;
  with them, the window tests of an old Overview card's links and pictures, of the Compare tabs and of the old
  interactive views, which no chapter has any more.

### Fixed
- The tests could not start with NumPy 2.4 or newer: the comparison with the library called `numpy.trapz`, a name
  NumPy removed. It now calls `numpy.trapezoid` where it exists. The window was not affected.
- The workflow of the tests was not valid YAML (a colon inside the name of a step): GitHub would have refused it on
  the first push.
- The launcher no longer starts an installation that cannot finish: the Python of the Microsoft Store keeps what it
  installs in a private folder so long that the files of PySide6 pass the 260 characters Windows allows in a path.
  `run_app.py` now says so and asks for the Python of python.org (it goes on when Windows accepts long paths).
- A test claimed that Cholesky factors the normal matrix of the monomials up to degree 12, where rounding decides
  (κ beyond 1/ε_mach): it failed on Python 3.12, whose `sum()` is more accurate. It now requires success while
  ε_mach κ is below 1 (degree 10) and accepts beyond it the stop at a negative number under the root.
- An error that nothing handled no longer passes in silence when the window runs without a console: its traceback
  goes to the log, which opens by itself under the cover or the chapter (Ctrl+Shift+L closes it), and the window goes
  on.
- Two timers could call a widget that was gone when a page was replaced in the same turn of the event loop (the
  restored scroll of a page, the arrival of a card of the cover); each timer now belongs to its widget and ends with
  it. The redraw that matplotlib queues with a timer of its own is cancelled when its canvas is destroyed.
- Settings of a laboratory that cannot be computed are said on the figure. The message was the laboratory's note,
  which since the content audit is only the tooltip of the lamp.
- Chapter 2, FEA page: "an approximate tangent converges at best linearly" was too strong; it holds for a fixed matrix,
  and a matrix updated by a quasi-Newton formula can be faster than linear.
- Chapter 4: the Chebyshev-Lobatto nodes are written xᵢ = −cos(iπ/(n − 1)), the order in which the text lists them.
- Chapter 5: the note of the laboratory said "Same points, three different results", but Gauss-Legendre uses other
  points: "The same number of points". The FEA page says to which degree n Gauss points per direction are exact.
- Chapter 6: "A higher order is not a wider stability" was imprecise: RK4 is stable up to λh ≈ 2.79 and Euler up to 2,
  which per evaluation of F is 0.70 against 2. In Portuguese, ω_máx lost its subscript after the first letter.
- Chapter 6: the note of the Overview's laboratory was squeezed into one word per line beside four metrics.
- On a scaled screen (125%) a laboratory's figure could show a white row of pixels at its edge; a command that leaves
  the row under a figure no longer stretches the others; in a narrow window the Overview's cards go one per row
  instead of being clipped at the right edge (all redesigned chapters).
- The Overview's laboratory card shrinks to the first screen as intended: the figure's own size no longer counts in
  its least height (chapters 2, 4 and 5).
- "Stopped: Stopped: …" in the result panel.
- Chapter references left from the old numbering: Newton's method is chapter 1 and linear systems chapter 2.
- The count of agreeing digits stopped at the first rounding that differed: 2.500000000000011 against 2.5 showed 0
  agreeing digits instead of 14.
- The hypothesis "phi' keeps its sign on I" lost the backslash of \varphi and could not be typeset.
