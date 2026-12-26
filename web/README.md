# Numerical Fundamentals on the web

The course in a browser, on a desktop or a phone, as a static site: no server. The application's own Python package
runs in the browser in [Pyodide](https://pyodide.org) (CPython compiled to WebAssembly) in a Web Worker, so every number
and every picture comes from the cores and the laboratories themselves; the page only shows them and sends what the
reader does. This file is the design record and THE contract between the Python side and the page.

Since 2026-12-21 the site is the course's only face: the desktop window (PySide6) it was ported from was removed after
2.0.0, and the tag `v2.0.0` keeps it. The bridge kept the window's names and rules; where a comment of the bridge or
of the shell names a module of the window (`gui/main_window`, `gui/lab_views`, `gui/lab_window`, `gui/widgets`,
`gui/cover`), it names that module at the tag, as the record of where a behaviour came from.

## The map
```
web/
    bridge.py          the Python side, without Qt: the laboratories at work for the page (below)
    bench.py           the bench of every laboratory (the view's `lab.bench`): question, rules, scenes, block, strip
    build.py           the build: writes web/dist/ (see "The build")
    scenes/            the "How it works" scenes, built at build time only (see "How it works")
    fonts/             the page's faces (see "The build")
    icons/             the web's own icons (mark, back, close, code, play, arrow, check, about), shipped beside gui/'s
    shell/
        index.html     the page
        app.js         the page's core: the queue, the bar, the tooltip, the errors, window.NF (see "The shell")
        drawings.js    the cover's six drawings, computed in the page
        cover.js       the cover and its About sheet
        lab.js         the chapter's bench, its laboratory and the layer apart
        code.js        the code panel
        scene.js       the "How it works" player
        worker.js      the Web Worker: Pyodide, NumPy, matplotlib, app.zip unpacked, bridge.Bridge()
        style.css      the design tokens, the base look, the bar, the cover
        lab.css        the chapter, the laboratory, the layer apart, the code panel
        scene.css      the player's card and sheet
```

## The bridge
`bridge.py` drives the laboratories for the page, under the names the desktop window gave them:

| bridge.py | at the tag `v2.0.0` | what it keeps |
|---|---|---|
| `Bridge` | `MainWindow` | cover or chapter, the language, `lab_states` (per chapter, in memory), the code panel, the layer apart |
| `View` | `LabView` | one laboratory: its settings and state, the frames, the pointer, its own figure |
| `Apart` | `LabWindow` | a laboratory apart (`APART`: `fill_in`, `cg_convergence`) with its own code panel |
| `Code` | `CodePanel` | open or not, the reading on show, the function chosen |
| `Canvas` | the QtAgg canvas | the figure's Agg canvas; `draw_idle` only marks it |

It imports only Qt-free modules: the cores, `explorers/`, `chapters.py`, `i18n/`, and from
`gui/` exactly `chapter_pages`, `pages_*`, `code_notes`, `lab_code`, `localize`, `prose` (app.zip must ship them). It never
imports PySide6, `fundamentals_ui.code`, `gui/style.py` or `validation/` (`tests/test_web.py` checks it in a process
where PySide6 cannot be imported). The few numbers the page places things by (the code panel's width, the number of
commands that wraps the tools) live in the bridge.

How it behaves (each a choice of the web, said here):
- A laboratory apart is a full-screen LAYER over the page (bar included), at most one. `open` and `home` close it
  (forgotten); a language change brings it back with its settings, and with its code panel still open.
- "View code" in a laboratory apart opens its code: the bridge falls back to the code for any command with
  `Action.opens` and no `Lab.link` of its own (`FillInLab`, `ConjugateGradientLab`).
- Frames run on the page's clock (a token per motion, below); `motion` comes from the page's `prefers-reduced-motion`.
- An error nothing handled is the view's `error`.
- The cover and the bar are the web's own since 2.0: a cover of six panels, each a chapter's name and a drawing
  the mouse changes (since 2026-12-24), a bar of chapter pills and PT | EN in the chapters (below).
- The chapter is the web's own BENCH since 2.0 ("The chapter's bench"): the laboratory's controls, commands, figure
  and note, framed by what `web/bench.py` computes from the lab's state (a question, the method's formula, a small
  picture, a strip of readings) and the "How it works" scenes. Nothing of the bench is ever drawn into the lab's
  figure. A few labels are the web's own (`bridge.LABEL_OF`): a control that carries the bench's rule lines or a "How
  it works" pill and has no label of its own gets one, so that the pill sits at the right of a name: chapter 1's stage
  ("Lesson") and method ("Method"), chapter 3's mode ("Lesson"), chapter 4's strategy ("Strategy"), the fill-in's
  order ("Order of the unknowns"); and chapter 2's "Code for" reads "Method", since on the bench it chooses the method
  of the formula and the scene too.

## The wire
### The call
`Bridge()` once; then `Bridge.handle(request_json: str)` per request, which never raises and returns a 4-tuple:
1. the view: JSON text (below);
2. the pixels: a C-contiguous NumPy `uint8` array of shape `(pixel_height, pixel_width, 4)`, RGBA as Agg's buffer
   holds it, rows from the TOP (every lab paints an opaque face: alpha 255), or `None`;
3. meta: JSON text (below);
4. an empty list (the sibling project's per-block pixels; kept so the same worker runs unchanged).

`worker.js` copies the array out with `getBuffer("u8clamped")` and transfers it. `new ImageData(new
Uint8ClampedArray(buffer), meta.pixel_width, meta.pixel_height)` paints it 1:1 on a canvas of that many device pixels,
shown at `meta.width` x `meta.height` CSS pixels.

### Requests
Every request is a JSON object with `op` and, while a laboratory is on screen, `size`:
- `size`: `{"width": number, "height": number | null, "ratio": number}`, the figure's box in CSS pixels and
  `devicePixelRatio`. `height: null` asks for the lab's least height at that width (a phone; the page then makes the box
  `meta.height` tall). The ratio is clamped to [1, 2]. Without `size` nothing is drawn and no pixels come (meta `{}`): send
  it with EVERY request while a chapter or a layer apart is shown. The exception is a request that changes the surface
  (`open`, a command with `apart`): the page sends `size: null`, lays out what the answer brings, and asks `render` at the
  box it then measures, so the new figure is drawn once and not twice.
- `force: true` (optional, any op): send the pixels even if the page should already have them.

| op | fields | what it does |
|---|---|---|
| `boot` | `saved` (the object the page kept from `persist`, any shape tolerated), `language` (`navigator.language`), `motion` (false when `prefers-reduced-motion: reduce`) | starts again on the cover: language = `saved.language` if valid, else Portuguese for any `pt*`, else English; every state forgotten |
| `language` | `language`: `"en"` or `"pt_BR"` | every text in that language; the chapter and the layer apart rebuilt with their settings; the code panel stays open (from its first function) |
| `open` | `chapter`: a chapter's key, `bar.chapters[].number` (3, 2, 4, 5, 6, 7 in the bar's order) | that chapter, with the state it was left in; its code panel closed; the layer apart closed |
| `home` | | the cover; the chapter keeps its state; the layer apart closed |
| `control` | `key`, `value`: the index of the value for a `buttons` or `slider` control (0..`top`), `true`/`false` for a `check` | the control moved (ignored when it is not `visible`) |
| `pick` | `key`, `index`: of `shortcuts` | a slider's shortcut button |
| `action` | `key` | a command: plays, pauses or hurries frames, opens the code panel or the layer apart (a command not `visible` or not `enabled` does nothing) |
| `restore` | | the lab's initial state, or the lab's own command `restore` (chapter 1: the lesson on screen; only when `restore.shown`) |
| `frame` | `token` | the next frame of the motion that token names (a stale token does nothing) |
| `pointer` | `kind`: `move`, `press`, `release` or `leave`; `x`, `y`: CSS pixels from the top left of the figure as drawn (`meta.width` x `meta.height`; undo any scaling of the image first); `touch`: true for a finger or a pen | hover, click, drag (below) |
| `key` | `key`: `left`, `right`, `up`, `down` | an arrow key while the figure has the focus |
| `code` | `open`: bool (optional), `function`: an index into `code.functions` (optional, the panel must be open) | the code panel of the topmost surface opened (on the reading of the mode on screen) or closed; a related function chosen |
| `apart_close` | | the layer apart closed (Esc, its close button) |
| `render` | | nothing but the picture at `size` (a resize) |

Ops that act on a laboratory (`control` ... `key`) go to the TOPMOST surface (`view.top`): the layer apart when it is
open, else the chapter. Any other op, a missing field, a value of the wrong kind or an index out of range is refused: the
answer is the current view with `error` set, and nothing raises.

### The view
Every text is already in the language on screen. HTML marks a field set with `innerHTML` (it comes from the app's own
code and catalogs, never from the request); every other text is plain (`textContent`; `\n` is a line break).

```
app            str                 "Numerical Fundamentals" (the page's title)
surface        "cover" | "chapter" what the page shows under any layer
top            "cover" | "chapter" | "apart"     where the figure, the code panel and the lab ops belong
language       "en" | "pt_BR"
persist        {language}          keep it (localStorage) and give it back as boot's `saved` (the visits are the
                                   page's own, see "The start")
texts          {busy, error, error_details, close, chapters, nudge, nudge_left, nudge_right, nudge_up, nudge_down,
                controls, metrics, about, methods, tab_figure, tab_experiment, tab_errors, scene_button,
                scene_named, scene_overline, scene_close, scene_play, scene_pause, scene_again, scene_previous,
                scene_next, scene_stages, scene_stage, scene_keys}
                                   the page's own words (web.json, bridge.SHELL_TEXTS); nudge*: a phone's four arrow
                                   buttons; controls and metrics: the controls' and the strip's group names; about:
                                   "About the experiment"; methods: the rule lines' group; tab_*: the phone's tabs;
                                   scene_button and scene_named: the "How it works" pill and its accessible name; the
                                   other scene_*: the player's card (see "How it works").
                                   What the page says before Python runs is texts.json's (see "The start").
geometry       {code} (below), the same in every view
bar            {home: {label, tip, current}, chapters: [{number, label, full, short, title, brief, tip, current}],
                language: {label, current, options: [{code, name}]}, about: {label, tip, sheet}}
                   label "1" (the pill's number and the address), title "Linear systems", brief "Systems": the
                   pill's names (see "The bar"); full and short: the longer forms (`gui/localize.py`); tip: the chapter's heading.
                   language.label: the group's accessible name; options: its languages (names never translated).
                   about: the button of the cover's head and of a desktop chapter's bar, and the sheet both open:
    sheet      {about_title, about_close, about_close_mark, author_label, author_name, author_note, author_link,
                author_url (open in a new tab, rel=noopener), literature_label, book_title, book_authors,
                book_edition, book_note, book_cited, version}
cover          null | {title, purpose, chapters_label, cards: [card], states: {visited, current}, rights}
                   title: the name (cover.js gives its first word more weight); purpose: the one sentence under it;
                   states: what a chapter visited and the one left last are called; rights: the footer
    card       {chapter (the key `open` takes), label "1" (its number and digit), title, name (accessible name)}
chapter        null | {number, label, lab_key, overline (already upper case), title, lead (HTML), lab_title, lab: lab}
                   lab_title "": no title row (chapter 2)
apart          null | {key, lab_key, title (the layer's accessible name), overline (upper case), heading, lab: lab,
                       code: code, close: {label, tip}}
code           code                the chapter's panel (closed on the cover)
error          str                 "" or what went wrong: a short reason, or a Python traceback (textContent only)
```

`lab`, the same for the chapter's and the layer's:
```
controls   [control]   in the lab's order; hide those not visible
    control  {key, label, tip, visible, alone (a line of its own), below (under the figure), kind, ...}
        kind "check"    checked
        kind "buttons"  names [str], index, series   label shown only when not ""; series (bench.SERIES): true when
                        the values are LESSONS in an order (chapter 1's stage, chapter 3's mode), drawn as numbered
                        steps; false for every other choice, OPTIONS side by side (an equal grid)
        kind "slider"   index, top (largest index offered), text (the value shown beside it),
                        ends [left, right] or [] (written at its two ends), width (its least width, px),
                        quiet (it has shortcuts: the shortcut buttons, then a 64 px slider and a quiet value),
                        fine_tip (the small slider's tip), shortcuts [{text, checked, tip}]
actions    [action]    in the lab's order, without `restore` (below)
    action   {key, label, tip, visible, enabled, toggle, checked, playing (a "run" that plays: its label is then Pause),
              style, place, apart}
        apart   true when the command opens a laboratory apart: the page sends it with `size: null` (nothing is drawn
                at the chapter's box), shows the layer, measures its figure and asks `render`
        style   "link" (View code, a link's look), "primary" (the main command: large, filled), "quiet" (grey text),
                "chip" (a command under the figure), "plot" (a plot command, checkable when toggle)
        place   "top": beside the controls (or beside the lab's title, below); "tools": with Restore
restore    {shown, label, tip}       a quiet command with the reset icon, at the bench's foot; a lab's own command
                                     `restore` is said here, never among the actions
lead       HTML        the lab's own sentence: "About the experiment" shows it; "" hides it
metrics    [{title (HTML), value (HTML), kind, tip, color, detail (HTML), detail_kind}]
               kind/detail_kind: plain | accent | error | ok | warning; color: a dot "●" before the title in it, "" none;
               "About the experiment" lists them under `caption.label` ("Measures"); the bench's strip is `bench.strip`
note       {text (HTML), label}      the state's sentence: the bench's question card shows it under the question
caption    {text (HTML), label, tip} the definitions of the measures: "About the experiment" shows them last
alert      null | {text, warning}    on the figure's top-right corner, 10 px from the right, 6 from the top
                                     (warning: the amber kind, text starts "▲  "; else a neutral notice)
table      null | {columns, rows, total, chosen}   cells HTML, right-aligned; chosen: the row on a lighter band
tip        the figure's tooltip
cursor     "" | "grab" | "grabbing" | "pointer"      the figure's CSS cursor ("" the default arrow)
draggable  bool        the lab drags things: on a phone the plots of `meta.plots` keep the finger (touch-action:
                       none), the rest of the figure scrolls the page (the workbench: its stage), and four arrow
                       buttons send `key`
holding    bool        the last press took hold of something (a drag under way)
playing    null | {token, ms}  a motion plays: ask frame {token} after ms milliseconds
bench      {question, rules, scenes, block, strip}   web/bench.py, computed from the lab's state
    question  one line (at most 90 characters) that the state on screen asks; the note answers it, never the page
    rules     [{text, name, color}]   a formula under the control that chooses the method; color a palette name or null
    scenes    [{key, name, place}]    "How it works" scenes the state offers (keys of bench.SCENE_OF), the bar's first;
                                      place: the control that carries the pill
    block     null | {kind: "digits", title, most, rows: [{name, color, values}]}
                    | {kind: "weights", title, rows: [{name, color, focus, nodes, sizes}]}
                    | {kind: "ruler", label, value, most, zones: [{from, to, word}], marks: [{at, name, color}]}
    strip     at most 3 of {kind: "text", label, value} | {kind: "chips", label, chips: [{name, status, word}]}
                    | {kind: "bars", label, bars: [0..1], current, color}; numbers in at most 3 significant digits
                    (bench.short; the one exception: chapter 5's Q, 4 digits, which with 3 would read equal to I)
    every key is always present (an empty list or null when the state has none); colours are palette NAMES ("GOLD"),
    which the page maps to `--hue-<name>`; a call costs under 5 ms in CPython (chapter 4's bars are computed once per
    strategy and distribution, then cached)
layout     {commands_below, tools_row, table_beside, stretch, tools_inside, extras_inside, tools_wrap, height,
            least}      height: the lab's own; least: its least height at the width last drawn (null before)
```

How the desktop window placed a lab (`layout`, the lab's own hooks). Since 2.0 the page does not follow it: the
bench has its own frame ("The chapter's bench") and reads only `height`, `least`, `stretch` and `table_beside` (a
table beside the figure). The other fields stay in the view as the record of the window's placement.
- Not `commands_below`: one flowing row (gaps 16 x 8) of the controls not `below`, then the lead, then (when
  `tools_inside` and not `tools_row`) the tools: the actions with place "tools" and Restore, wrapping (gaps 8 x 6) when
  `tools_wrap`, else on one line pushed right. `tools_row` and `tools_inside`: the tools on a row of their own above, at
  the right. Not `tools_inside` (the lab has a title): the tools beside the lab's title, top-aligned, under it when the
  row is too narrow. Then the figure; then the strip and the table, or, with `table_beside`, the figure and the table
  (`geometry.lab.beside_width` wide) side by side and the strip under them; the caption last.
- `commands_below`: the controls, then (when `extras_inside`) the actions with place "top" at the right of the same row,
  top-aligned; not `extras_inside`: those beside the lab's title instead. The lead on its own line, the figure, then: if a
  control is `below`, one row of the tools and those controls (stretching, gap 18); else the tools inside the strip, at
  the right of the metrics. A "primary" command is 52 px tall, a "chip" 36. The caption last.
- The strip: the metrics (separated by thin rules), then the lamp and "Measures" at its right end. When the figure
  draws its metrics itself (`Lab.metrics_in_figure`), `metrics` is empty.

### meta and the pixels
```
{}                                       the cover, or a request without size
{width, height, least, ratio, surface, same: false}                      no state could be computed: no pixels
{width, height, least, ratio, pixel_width, pixel_height, plots, surface, same}
```
- `width`, `height`: the figure in CSS pixels (width at least 120); `height` = max(size.height, `least`) for a lab that
  stretches, else `least` (= `Lab.height_for(width)`: when the box is shorter, the page gives the figure that height and
  lets the page scroll). `ratio`: the density used. `pixel_width` = round(width x ratio), `pixel_height` = round(height x
  ratio); the bytes are pixel_width x pixel_height x 4. `surface`: "chapter" or "apart", whose figure it is.
- `plots`: `[[x, y, width, height], ...]` in CSS pixels from the figure's top left as drawn: one box per visible axes
  whose axis is on (`ax.axison`; a sheet of text or a matrix drawn with the axis off is not a plot), measured after the
  draw. Every grab of every lab lies in one (`tests/test_web.py`): on a phone a lab that drags keeps the finger only over
  these boxes (grown by 12 px, never within 12 px of the screen's right edge) and the rest of the figure scrolls the page
  (the workbench: its stage).
- `same: true` with pixels `None`: the page already shows this picture (same view, same draw, same size); keep it.
- A new picture comes when the figure was drawn again: the state changed (a control, a command, a frame, a drag, a key),
  what lies under the pointer changed (a hover redraws the whole figure), the size or ratio changed, the surface
  changed, or `force`. Opening or closing the code panel, a language change on the cover and a stale frame draw
  nothing new; a language change in a chapter rebuilds the lab and draws again.

### The pointer, the keys, the frames
- Coordinates are CSS pixels from the figure's top left, at the size the figure was drawn (`meta.width` x
  `meta.height`); the bridge turns them into device pixels from the bottom, as a Qt canvas gives them to
  `Lab.hit/grab/drag`. Send `move` for every mouse move over the figure (latest wins in the queue), `press`/`release`
  for the main button, `leave` when the pointer leaves it. A press outside the axes does nothing. The page hears the
  pointer on the figure's box (the canvas and, on a phone, the plots' boxes over it), with the capture on that box.
- Mouse: a move hovers (the cursor and the picture follow), a press takes what `grab` finds and drags it with the moves
  until `release` (the cursor "grabbing"). Touch (`touch: true`): no hover; a press first hovers what lies under the
  finger (a tap shows it, an ODE curve or legend name is chosen), then grabs; moves count only while something is held
  (else the finger is the page's scroll); capture the pointer on a press so that the release always comes.
- `key`: the four arrows while the figure has the keyboard focus (prevent the page's scroll). The lab's own keys first;
  left/right otherwise move its first slider on show.
- Frames: an answer with `lab.playing` asks the page to wait `ms` milliseconds after showing it and to send
  `{op: "frame", token}`; the answer to that may carry `playing` again (always use the newest token and ms) or null
  (the motion ended). Any change that stops the motion (a control, a command, a drag, a key, Restore,
  another chapter, the cover, a language) makes the token stale: its frame does nothing. With `motion: false` a "step"
  shows whole at once and a "run" advances one whole step per frame.

### The code panel (`code`, `apart.code`)
```
{open: false, close}
{open: true, close (the close button's tip), reading, chip ("Python"), title, note (HTML), functions: [{name}],
 current, functions_label, functions_tip, key, name, source, parts_heading, parts: [part], locations: [str],
 reference (HTML)}
    part  {html (HTML: the part's name in bold, its text), lines: [0-based line numbers of source]}
```
- `reading` follows the lab's mode exactly as `MainWindow.show_lab_code / refresh_lab_code` do (`gui/lab_code.
  reading_for`; the layer apart: its fixed reading, `fill_in` or `cg`): when the mode changes the reading, the panel
  starts again from its first function. `current`: the function shown (0 its main one, whose note is the reading's;
  another's note is the related-function sentence). Show the `functions` box only when there are two or more.
- `source` is the function without its docstring, the text the panel shows; `key` ("roots.newton_phi": the
  last part of its module, a dot, its name) is its entry in the build's `code.json`, whose tokens colour it (the build
  writes the same source). Hovering or focusing a part highlights its `lines` (the theme's line colour, full width)
  and scrolls the first into view. `locations`: "name  (path/of/its/file.py)" under the parts. `reference`: the book.
- Placement (`geometry.code`): on a desktop the panel splits the bench's main column only (the controls' column stays):
  beside the figure, `width` px, from a window `beside_from` px wide; narrower, under it, `below_least` to `below_most`
  px tall (a third of the room). The layer apart follows the same rule. On a phone a sheet.

### `geometry`
The numbers the scripts place things by: only `code` (above) since 2.0, whose cover, bar and bench are the web's
own. The numbers only the style sheets use stay in them:
  the table beside the figure (330 px, as the window had it), the commands'
  heights, the quiet slider's width. The bridge keeps for itself the number of commands that makes the tools wrap (`MANY_COMMANDS`) and a slider's
  least width (`SLIDER_WIDTH`, sent as the control's `width`).

### Timings (CPython 3.12 on the author's Windows machine; Pyodide is several times slower)
Importing the bridge: 0.4 s. Opening a chapter and drawing its lab at 1100 x 700: 0.09 to 0.25 s (roots the slowest);
a phone's figure (390 px, ratio 2): 0.06 to 0.17 s; a hover that changes what is under the pointer redraws the whole
figure (chapters 1, 4 and 5: 0.07 to 0.09 s); opening the code panel: 5 ms. The conjugate gradient apart is the slowest
by far: its first state runs the method on every grid of its slider (n up to 256) with and without Jacobi, 1.6 s with
its draw; another tolerance pays that again (1.1 s), another side or scale 0.4 s (`explorers/linear_systems_cg.runs`
keeps 64 runs). The whole `tests/test_web.py` runs in about 15 s.

## The numbers on the screen against Python
`tests/test_web_numbers.py` opens the built site in a real browser and walks through the six chapters, the two
laboratories apart and a phone's screen as a reader does (options, sliders, commands, a drag, an arrow, Restore). The
page's own requests are replayed, in order, on the repository's bridge in CPython, and at each step the state and the
figure's data agree within 1e-9 relative, every text of the view agrees character by character, the page shows its
view and the canvas holds the pixels Python drew. Its docstring says how; what to know when it speaks:
- It FAILS, never skips, without Playwright, a browser (Chrome, Edge, or NF_BROWSER) or Pyodide (jsDelivr, or the folder
  NF_PYODIDE).
- Round-off is not an error: what is left of a subtraction (chapter 2's |x_k - r| of 2.09e-14 in WebAssembly, 2.13e-14
  in Linux) may differ in its digits below 64 eps_mach, and each such reading is told in a warning.
- One known difference: the conjugate gradient apart, without preconditioner on a badly scaled matrix, takes 406
  iterations on the site and 393 to 396 in CPython with OpenBLAS, by processor (n = 144): past n steps the count is
  rounding's, and Pyodide's NumPy, without BLAS, adds in another order. Summed in that order here, every number agrees.

## Testing a branch on a computer
`python web/preview.py` (the owner's desktop shortcut): it offers the branches on origin that have this command, the
most recently committed first (Enter keeps the one checked out), switches and pulls when the working tree has no
changes of its own, runs the build, serves `web/dist/` on 127.0.0.1 (8775, or a free port when something already
answers there) with `Cache-Control: no-store` and each file's own type (`preview.TYPES`: Windows can map `.js` to
text/plain), and opens the browser; it stops once the last tab of the site is closed (the page it serves, and only
that one, gets `preview.SCRIPT`, a line kept open to the server); a failure keeps its console open until Enter. Its steps are in its docstring;
`tests/test_web_preview.py`.

## The build
`python web/build.py` writes `web/dist/` (git-ignored; emptied first, and only when it is a folder the build wrote) with
the standard library, the project's packages and the fontTools that comes with matplotlib; it imports PySide6 only for
the code's tokens (`fundamentals_ui/code.py`) and the theme (`gui/style.py`). Every file it writes, and its format, is in `build.py`'s docstring:
- the shell's eleven files (`SHELL_FILES`), stamped with the build's fingerprint (`?v=BUILD` on every address of the site's own files),
  Pyodide's pinned address, the version, the keys of the scenes written (scene.js) and the Content-Security-Policy (a
  `<meta>`: GitHub Pages sets no header; `build.CSP`: the site's own files and Pyodide's folder only, WebAssembly
  through 'wasm-unsafe-eval', no inline script or style, `img-src 'self'`, no frame, form or plugin);
- `app.zip`: the modules of `numerical_fundamentals/` and `fundamentals_ui/` that need no Qt (the rule is computed from
  their imports: `build.left_out`), without `validation/`, the catalogs, `bridge.py` and `bench.py` (never `scenes/`);
- `texts.json` (the loading screen's words, `build.BOOT_TEXTS`, in both languages), `code.json` (every function a
  reading can show, coloured), `theme.css` (the theme's colours and type scale as custom properties), `version.json`;
- `cover.json`: the bridge's own answer to `boot` in each language, run in CPython at build time, so that the page
  shows the cover before Python has started (its drawings are computed in the page, by drawings.js);
- `scenes/<language>/<key>.json`: every "How it works" scene, in each language (see "How it works");
- `fonts/` (Selawik and the subset of DejaVu for the symbols it lacks, the scenes' texts included, with their
  licences), `icons/` (gui's and web/icons/, a name in both stops the build), `.nojekyll`.
The same sources give the same bytes (`tests/test_web_build.py` builds twice).

## The shell
Plain ES2020 in six scripts, one strict IIFE each, loaded with `defer` in this order; no framework, no build step, no
inline script or style (the Content-Security-Policy refuses them), texts through `textContent` but for the fields
marked HTML above.

| file | what it draws | owns |
|---|---|---|
| `app.js` | the loading screen, the chapter bar, the tooltip, the error dialog, the busy note | the worker and its queue, `window.NF`, the arrangement, the address and the history, Esc and Alt+Home |
| `drawings.js` | the cover's six drawings | `NF.drawings` |
| `cover.js` | the cover (the six panels) and its About sheet | `NF.screens.cover`, `NF.about`, the digits 1 to 6 and the arrows on the cover |
| `lab.js` | the chapter, its laboratory, the layer apart (`#apart`) | `NF.screens.chapter`, `NF.size`, `NF.lab`, the figure's pointer and keys |
| `code.js` | the code panel (beside, under, or a phone's sheet) | `NF.code`, the panel's parts and functions |
| `scene.js` | the "How it works" player (a card over the bench's main column, a phone's sheet) | `NF.scene` |
| `style.css` | the design tokens (`:root`: colours, type scale in px, radii 6/8/12/16/999, depth, the bar's 48 px), the faces, the base (`[hidden]` hides whatever its display), focus rings, loading, bar, tooltip, dialog, cover, About | its own custom properties (`--face`, `--line`, `--ease`, ...) |
| `lab.css` | the chapter, the laboratory, the layer apart, the code panel | its own faces for numbers and code (`--lab-serif`, `--lab-mono`, with the symbols' face) |
| `scene.css` | the player's card, scrim, canvas, caption and transport | |

### `window.NF`
The one global, defined by `app.js` before the screens load; the scripts use nothing else of the page's. Three members
are added by the other scripts: `NF.drawings` (drawings.js, for cover.js: "The cover"), and, for each other, `NF.lab = {html(node, text), tip(node, text, html)}` (lab.js: an
HTML field set only when it changed, a tooltip set only when it changed) and `NF.code = {render(host, code, where)}`
(code.js: a code panel in `host` drawn, or with `code` closed or null, hidden and forgotten).
- `el(tag, attrs, ...children)`: an element. `attrs`: `class`, `id`, `text` (textContent), `html` (innerHTML: a field
  marked HTML only), `dataset: {...}`, `on: {event: handler}`, any other key an attribute (`false`, `null`, `undefined`
  left out, `true` an empty attribute). A `style` key throws: style through `element.style.setProperty`, which the
  policy allows. Children: nodes, strings or arrays of them; null skipped.
- `icon(name)`: a `span.icon` (16 px, `currentColor`, a CSS mask of `icons/<name>.svg?v=BUILD`): the files of
  `numerical_fundamentals/gui/assets/icons/` and `web/icons/`.
- `open(chapter)`, `home()`, `language(code)`: what the bar and the cover ask for; before Python is ready they act on
  the page's own (the cover from cover.json, the chapter's "preparing" state) and queue the request (see "The start").
- `languages(bar.language)`: the group PT | EN as a new element, for the bar and the cover.
- `visits()`: `{visited: [labels], last: label}`, the page's own record (see "The start").
- `tip(element, text, options)`: the page's tooltip (below); empty text removes it; again replaces it;
  `{html: true}` only for a field marked HTML.
- `ask(request, options)`: queues `{op, ...}`; one request in flight, in order. `options.replace = "<kind>"`: a request
  of that kind still waiting is dropped and this one goes to the end (the latest wins: pointer moves, resizes, drags).
  At sending, a request without `size` gets `NF.size()` when `NF.size` is a function returning non-null. The answer
  comes back through the screens' `show`.
- `settled()`: true when no request waits or is in flight, so the answer being shown answers the last one asked for
  (lab.js: chapter 5's Errors tab keeps the state the reader chose until then).
- `size`: `null`, or lab.js's function `() => {width, height, ratio} | null` (the topmost figure's box).
- `view`, `texts`, `geometry`: the latest view, its `texts` and its `geometry`.
- `screens`: `{cover: {show(view), hide()}, chapter: {show(view, picture), hide()}}`, `picture` = `{pixels: ArrayBuffer
  | null, meta}`. On every answer app.js parses the view, sets `NF.view`, keeps `view.persist` in localStorage
  (`numerical-fundamentals`), sets `<html lang>`, draws the bar, shows `#cover` or `#chapter` by `view.surface`, hides
  the other screen and calls the shown one's `show` (a screen not registered is skipped; one that throws is reported
  in the error dialog and the page goes on), then shows `view.error` when it is not empty.
- `phone()`, `onLayout(fn)`: `body[data-layout]` is `"phone"` under 720 px of viewport, or with a coarse pointer under
  1000 px, else `"desktop"`; both style sheets key their phone rules on it, never on a media query of their own.
  `onLayout` listeners run 100 ms after the arrangement or the viewport's size last changed. Within "phone" lab.js
  chooses the workbench or the scrolling page by the viewport's shape (below, "The chapter's bench").
- `reducedMotion()`: `prefers-reduced-motion: reduce` (sent as `motion: false` in `boot`).
- `busy(on)`: the bar's note (`texts.busy`), shown when a request has been in flight for 400 ms; app.js calls it
  around every request; `#screen` gets `aria-busy`. On a phone a sweeping 2 px line instead of the words, outside `#app`
  (`.busy-line`, z-index 50: over the layer apart's 40 and the code sheet's 45), under the bar, or at the viewport's top
  edge when `NF.layers` is not empty as it shows.
- `announce(text)`: a polite live region.
- `about`: cover.js's `{open(from), refresh()}`: the About sheet over any screen, the focus back on `from` once closed.
- `layers`: a stack of `{close()}`: whoever opens a layer (the About sheet, the layer apart, a phone's code sheet)
  pushes; Esc closes the top one (app.js pops it first); a layer closed otherwise removes itself. A push on the base
  entry of the history first pushes an entry of the same address (`guardBack`), so Back closes the layer there too.
- `error(details)`: the error dialog, for a screen whose own work failed (a scene whose data could not be fetched).
- `rove(group)`: the one tab stop of a `[role="radiogroup"]` on its checked `[role="radio"]`; the arrows, Home and End
  move along the group and click what they reach, unless a handler of the group already took the key
  (`event.defaultPrevented`).
- `timings`: `{op, ms, worker, pixels}` of the last 200 answers (for measuring; the console has the start's).

### The start
The cover comes AT ONCE, before Python: `cover.json` (with `texts.json`) is fetched at the start and its view in the
language kept, else the browser's, is shown as the bridge would show it, while the worker loads behind it. Both wait for
`DOMContentLoaded` too (every deferred script has run): the files may arrive in any order. When the
answer to `boot` arrives it replaces that view, unless a chapter is being prepared or the reader changed the language
meanwhile (then it is only adopted, and the pending request follows). A chapter opened before Python is ready (a panel,
a pill, a digit, a link `#/n`) counts as visited at once and shows a calm card under the bar: the chapter's number
and name, `web.preparing` ("Preparing the laboratory…") and the loading's steps; the chapter follows as soon as Python
answers. Home, Back and the language work meanwhile on the page's own views.

The visits are the page's own, never the bridge's: localStorage `numerical-fundamentals-visits` = `{visited: [labels],
last: label}` (a chapter counts as visited when it is opened), read and written in try/catch, so a browser without
storage still works (the visit is then this page's alone). They are kept apart from `numerical-fundamentals` (the
bridge's `persist`), which every answer overwrites. Nothing is ever locked: they only give
the cover its checks and its next step, and the bar its dots.

`texts.json` gives the loading screen its words in the language kept (localStorage), else the browser's; a browser
without `Worker` or `WebAssembly` is told so (and which browsers will do). The worker's five stages (`worker.js`
`STAGES`: Python, NumPy, matplotlib, app.zip, the bridge) each post `progress {stage, fraction, next, step, steps,
expected}`: the bar jumps to `fraction`, then creeps toward `next` (an ease-out in `requestAnimationFrame` that slows
and never passes 90 % of the way, so a stage longer than `expected` still moves; with reduced motion it only jumps), and
`web.loading_step` ("Step {n} of {total}") under it changes once per stage, the one live region (stages are said, not
percentages). They all download at once: Pyodide takes NumPy and matplotlib while it starts itself, app.zip comes beside
them, and a download that ends moves the stage (`watchDownloads`). matplotlib comes without the two packages the course
never imports, fontTools and pytz (`UNUSED`, 1.6 MB). index.html opens the connections to jsDelivr and asks for
texts.json and cover.json ahead of the scripts.

The bytecode Python compiles on a first visit, matplotlib's and the course's (some 260 files, 8.6 MB), is kept in the
browser's Cache Storage (`numerical-fundamentals-bytecode`, one entry, under the build and Pyodide's address: another
build replaces it) half a second after the worker first rests, and the next visits start from it (`useBytecode`,
`keepBytecode`). It is only a saving: without Cache Storage Python compiles again, the sources are always there (the code
panel and the tracebacks read them), and a start that fails forgets it, so "Try again" begins from the sources. A storage
that does not answer within 1 s (`STORAGE_LIMIT`) is left alone for that visit; an entry cut short is deleted and kept anew.

`ready` sends `boot {saved, language: navigator.language, motion}` before any other request; `failed`,
or an error answer to `boot`, says `loading_failed` (what happened and what to do) with "Try again" (a reload: the
address keeps the chapter) and the technical text closed behind `web.error_details`, under the chapter's name alone: the
title, the meter and the stage go (`.loading.failed`), while a slow download keeps them; these words, the slow download's and the
unsupported browser's follow the language chosen meanwhile. Without cover.json the
loading screen stays until boot answers; it appears only after 400 ms (`WAIT_CARD`), so a quick start never flashes it.

### The address
The cover is the page's own address (no hash); a chapter is `#/<n>`, `n` its `bar.chapters[].label` ("1" to "6"),
mapped to `chapters[].number` for `open`. The page writes `history.state = {page: "numerical-fundamentals", place,
base}`:
- At the start the hash asked for is remembered and the entry becomes the cover's (`replaceState`, `base: true`: one
  more Back leaves the site); after the first view a chapter asked for is opened and pushed over it, so Back from a
  chapter linked to lands on the cover. A reload of an entry the page pushed keeps it (the base is under it): the same
  chapter after boot, in the language kept, no entry added.
- After every answer whose place (cover, or chapter n) differs from the address: `pushState` that place; but not for an
  answer to the address itself (Back, Forward, a hash typed by hand: `popstate` and `hashchange`, one handler), which
  only replaces an address that names no chapter by the cover's.
- Back with a layer open (`NF.layers`: the About sheet, the layer apart, a code sheet, a note) closes the top layer, as
  Esc does, and pushes the place again: the chapter stays. On the base entry a layer gives itself an entry when it
  opens, so Back closes it there too instead of leaving the site; a layer closed by Esc or its close mark leaves that
  entry behind (one Back then stays on the same address).
- `document.title`: the chapter's title, " · ", `view.app`; on the cover `view.app`. The place is not kept in
  localStorage: the hash survives a reload.

### The bar
48 px, the web's own since 2.0. At the left the course's mark and name (a button to the cover, `aria-current` there);
on a chapter the six chapters as pills: a dot (filled once the chapter was visited), the number and a name; the
current one tinted in the accent, `aria-current="page"`, the chapter's heading the tooltip. The row takes the first of
these forms that fits, measured on the row as laid out: the name beside the mark, the current chapter's `title` and
the others' `brief`; then the current one's `brief`; then without the course's name; then the others by number; then
every one by number (a number alone is named by the chapter's heading). The cover has no bar: its own head holds the name,
the language and About. At the right the language as a group of two, PT | EN
(`role="radiogroup"`, one tab stop, the arrows choose; Portuguese, the course's own, first), the names never
translated; a choice sends `language`; after it About, an icon (`.bar-about`, measured with the row: when it is narrow
the names shorten, About stays) that opens the cover's sheet over the chapter. The arrows (and Home, End) move along the mark and the pills; Tab reaches each.
On a phone: one 44 px row (the safe areas kept at its sides), every target 44 x 44 px: the mark, the chapters by
number (the current one by its `brief` when the row holds it whole, else its number too: at 360 px "4 Interpolation"
does not fit). Never an ellipsis. In a chapter the phone's bar is the chapter's own row:
Back (to the cover), "n Title" (one line, an ellipsis), then lab.js's icons in its slot (`.bar-lab`): ▶ "How it works"
(while the state offers a scene and `NF.scene` exists) and View code; the chapters, the language and About are the cover's.

### The cover
Since 2026-12-24 (the author's request) the cover says little and lets the reader try. No bar: the course's name in two
weights takes its place (its first word 600, the rest 400), with one sentence under it; at the right PT | EN and About
(an icon). Then six PANELS, 3 x 2 (2 x 3 under 1200 px), at most 1344 px wide: a small number, the chapter's name and a
drawing, nothing else; then the author's rights. The book and the version are in About. A panel is a `<button>` named
by the chapter's heading and described by its state; a click always opens the chapter.
- One panel is the next step: an accent edge and its arrow in a filled disc. It is the first on a first visit, then the
  chapter opened last, which also says "Where you left off". The other chapters visited have a green check (its word is
  the panel's description). A first visit speaks of no progress, and nothing is ever locked.
- The DRAWINGS (`NF.drawings = {all, draw(svg, index, pointer), sheet()}`) are computed in the page, because the cover
  stands before Python: two lines and their crossing; Newton's tangents on x^3 - 2x - 5 = 0; five points, their least
  squares line and the squares of the residuals; 1/(1 + 25x^2) and its polynomial by five points; trapezoids; Euler on
  y' = -2y. Each `compute(setting)` gives only the method's numbers, and `tests/test_web_drawings.py` runs them in Node
  and compares them with the package's cores: a change to one is a change to both. No number is written on the cover.
- Colours: white where the hand acts, cyan what answers, slate what is given (a node or a start that stays, too), a
  dark blue the areas.
- Under a mouse the white point follows the pointer and the rest is computed again at each move (the line, the first
  guess, the nearest point's height, the inner nodes; the number of trapezoids, 1 to 12, and Euler's step by the place
  across the panel); when it leaves, the drawing is as it was. A finger holds nothing. The curve changes only by the
  reader's hand: the one motion is the cyan lines' reveal (1 s) the first time the cover is seen, none with reduced motion.
Keys while the cover is shown and no layer is open: the digits 1 to 6 open a chapter, the arrows go from panel to panel
across the grid as laid out (starting from the next step). Back from a chapter the focus is on the next step's panel.
The About sheet: from the right edge over the page (the cover, or a desktop's chapter and its bar; a layer of its own
outside `#app`), the page dimmed (`--scrim`), every field of `bar.about.sheet`, the
profile's link in a new tab; Esc, its close button or a press outside close it; the focus goes to its close button,
stays inside while it is open (Tab cycles), and comes back to the button that opened it; a chapter is as it was.
On a phone PT | EN and About are a row over the name, and the panels one column of rows at least 112 px tall: the words
at the left, the drawing running out at the right; only the next step keeps its arrow and a visited chapter its check.
The About sheet takes the whole screen.

### The chapter's bench
A chapter is a BENCH: one screen that holds the lab whole, as the approved canvases of 2.0. lab.js builds it from the
lab's view and `lab.bench` (`web/bench.py`); nothing in it is ever locked and nothing is a verdict.

On a DESKTOP (`body[data-layout="desktop"]`, `.desk`) the screen under the bar is two columns that never scroll as a
page:
- the ASIDE (`.desk-aside`, 312 px, scrolls inside itself): the chapter's overline and heading; the QUESTION card
  (`.question-card`: `bench.question`, under it the state's `note` as a live line, and "About the experiment"); the
  CONTROLS (`.desk-controls`): each control as label and value on one line over its widget (a slider's ends under
  its track; the options of a `buttons` control an equal grid, `.segmented.options`; the lessons of a `series` one
  numbered steps, `.steps`: see "Lessons and options" below), and under the control that `bench.scenes[0].place` names (`PLACES` in lab.js says which one when a
  state offers no scene) the RULE LINES (`.rules-group`, named `texts.methods`: a hue's dot and the rule in the
  page's face, the prose's colour) and the BLOCK (`.bench-block`: `digits`, `weights` or `ruler`, plain HTML, sizes
  set as custom properties, a hue by its palette name through `data-hue`); the "How it works" pill (`.scene-pill`) sits on that control's label
  line, shown only while `NF.scene` exists, and calls `NF.scene.open({key, name, chapter, over, from})` (`over`: the
  main column the card stands over; `from`: the pill, where the focus goes back on close); then the
  COMMANDS (`.desk-commands`, in the lab's order); at the foot (`.desk-foot`, always in sight) the chapter's main
  command, filled, and under it Restore and View code. A layer apart keeps its main command among the others.
- the MAIN column (`.desk-main`): the FIGURE card (`.desk-figure`, the figure as large as the room allows, the alert on
  its top right corner), the STRIP under it (`.desk-strip`, `bench.strip`: text, chips or bars, separated by thin
  rules; no items, no strip) and the table. The code panel splits this column only.
"About the experiment" opens a popover (`.about-pop`, a non-modal dialog anchored under its button, at most 440 px
wide, kept inside the window): the chapter's lead, the lab's lead, the measures (each metric's title, value and
detail) and the caption. Esc, its close button or a press outside close it; the focus goes in and comes back to the
button.

LESSONS AND OPTIONS. A `buttons` control is one of two things, and the view says which (`series`, from
`bench.SERIES`, a set of (laboratory, control) pairs; never from the words): the LESSONS of a chapter, told in an order
(first understand, then explore the methods, then check the conditioning; fit points, approximate the function,
explore the basis), or OPTIONS side by side (the methods, a strategy, a rule, a function, a basis, a count).
- Lessons (`.steps`, lab.js `steps`): numbered steps joined by a line, the one on screen filled in the accent and its
  name bold; every step can be chosen at any time (nothing is locked, no step is marked done, no "next"). A radio group
  (one tab stop, the arrows move and choose), each step `aria-posinset`/`aria-setsize` ("1 of 3"), the number itself
  hidden from the reader. The desktop's aside: one step under another, the line running down through the numbers; a
  phone: one row of equal steps, the number over its name. Labelled "Lesson".
- Options (`.segmented.options`): an equal grid on the segmented track, the chosen one's pill sliding to it. Up to 3
  options share one row (a long name wraps inside its cell); more take the most columns whose cells hold every name on
  one line, among the counts that leave no option alone on a last row (4: one row of four, else two by two), measured
  by lab.js's `arrange` with the names' bold width once per width of the track. On a phone: label | grid, the label's
  column 72 px, so the grids of a dock start at one edge.

On a PHONE in portrait at least 560 px tall (`BENCH_FROM`) the chapter is the WORKBENCH (`.lab-bench`, the chapter
section `.bench`, `body.lab-benched`), one screen that never scrolls as a page, under the chapter's bar ("The bar"):
- the TABS (`.bench-tabs`, a tablist, automatic activation): Figure | The experiment, and Errors in chapter 5 (it
  turns the lab's own errors command on; Figure turns it off; a toggle is sent only when the choice differs from the
  state last asked for, so a double tap or a quick run of the arrows ends on the tab chosen). The scrolling page has no
  tabs: there the errors command stays a chip.
- Figure (`.bench-panel.bench-figure`): the STAGE (`.bench-stage`: the figure at the screen's width, asked with
  `size.height: null`, and the table; it scrolls inside itself, `overscroll-behavior: contain`, the lower edge fading
  while more lies below, `.more`; the plots of `meta.plots` keep the finger, the rest pans the stage); the STRIP
  (`.bench-strip`, 40 px, only with `bench.strip` items: one line that scrolls sideways, its right edge fading); the
  DOCK sheet (`.bench-dock` with its grabber, a group named `texts.controls`: every control,
  the other commands as chips, the four arrows of a lab that drags; no pill, no rule line, no block; its height is
  its content's, at most `--dock-most` = max(96, min(0.38 x bench, bench - tabs - strip - foot - 340)) px,
  `DOCK_FLOOR`, `DOCK_SHARE`, `STAGE_GOOD`, `settleBench`, then it scrolls); the FOOT (`.bench-foot`, 64 px: Restore
  and the main commands, else the first other one). A foot never holds Restore alone in chapter 1: in its lessons with
  no next step (`PLACES`' `step`, a control not on show) Restore is the first of the chips and there is no foot.
- The experiment (`.bench-experiment`): the question, the note, the rule lines each with its pill, the block, the
  links to the laboratories apart, then what the desktop's popover holds.
In landscape or on a shorter screen the scrolling page keeps the same parts in the same order (figure, table, strip,
controls, commands, the experiment). The laboratories apart take the same frame inside their layer: on a desktop
its head (overline, heading, ✕) over a `.desk`; on a phone a row (Back, the heading, View code) over a workbench. A
change of arrangement (a rotation, a resize across 560 px of height or the phone's widths) builds the screen again
and closes the popover and the code sheet first, so nothing is left inert.

### How it works
A "How it works" scene shows the method behind a laboratory on a small fixed example, without numbers to read: the
picture moves, a caption of one or two sentences says each stage, and the reader returns to the lab for the numbers.
There are 19, one for every method the benches can choose (the four of chapter 1 and its conditioning, fixed point and
Newton, the fit to points, the approximation of a function and the orthogonal bases, the interpolating polynomial,
the piecewise lines and Hermite, the three quadrature rules, Euler and RK4, the fill-in); `cg_convergence` offers none
(its method is chapter 1's `cg` scene).
- THE FORMAT: `web/scenes/model.py`'s docstring is the model (a scene of 3 to 5 stages, each at least 3 s, at most
  40 s in all; one region of 480 x 320 layout px; items line, polyline, polygon, circle, rect, mark and text with
  tracks linear, smooth or step; inks by palette name; text roles tag, word and formula; no number of more than 2
  significant digits, no caption over 110 characters). A scene module of `web/scenes/` (`linear`, `sparse`, `roots`,
  `fitting`, `interpolation`, `integration`, `ode`) registers `SCENES = {key: builder}`; its texts, both languages,
  are the JSON beside it (`<key>.title`, `<key>.example`, `<key>.stage.<n>`, `<key>.tag.<name>`). The geometry comes
  only from the course's cores and the labs' constants. `tests/test_web_scenes.py` checks every rule.
- THE BUILD: `build.write_scenes` runs every builder in CPython and writes `scenes/<language>/<key>.json`
  (`model.to_json`, deterministic); nothing of `web/scenes/` is in app.zip. The keys written are stamped into scene.js.
- THE OFFER: `bench.scenes` names the scenes the state on screen offers (`bench.SCENE_OF`, from the reading of "View
  code"); a key the build did not write is not offered (`NF.scene.offers`). On a desktop the pill "How it works"
  stands on the label line of the control that `place` names (chapter 6: on each rule line); on a phone the bar's ▶
  opens the first, and "The experiment" carries a pill under each rule line.
- THE PLAYER (`scene.js`, `NF.scene.open({key, name, chapter, over, from})`): fetches the scene once per language,
  paints it on a `<canvas>` at the device's ratio and evaluates the tracks exactly as `model.py` does. Desktop: a
  dialog card over the main column (at most 760 px, 20 px inside it), a scrim over that column only, the aside
  readable and inert; phone: a bottom sheet, the canvas fitted to the width (no text under 11 CSS px), the bench
  inert. The card: "How it works · Chapter n", the title, the example, ✕; the canvas; the caption (the stage's number
  in the accent, a live region two lines high); play or pause ("Play again" at the end), previous and next stage, the
  progress bar cut at the stages, "Stage n of N". No clock, no stage list, no number. It plays once and rests on the
  last frame; with reduced motion it opens paused at stage 1's end and the stages show their ends. Space pauses, the
  arrows change the stage; Esc, ✕ and Back close it (`NF.layers`); the focus stays inside and returns to the pill.
  Opening or closing a scene never changes the laboratory. A layer apart that arrives while a scene is open (its
  command was pressed, then a pill, before Python answered) closes the scene first, so the layer is the top one.

### Look, keyboard, accessibility
- Colours only from `theme.css` and style.css's own tokens (`:root`: a colour literal only in a custom property's
  declaration, the depth a `color-mix` of `--shade`); the page's type scale in px (`--fs-*`), the radii 6 (a field), 8
  (a command), 12 (a card), 16 (a sheet), 999 (a pill); the laboratory's sizes in the desktop's points; the faces
  Selawik (Segoe UI's metrics) and the symbols it lacks, served by the site; Cambria and Consolas from the system.
- One focus ring everywhere (`:focus-visible`, 2 px accent).
- Tooltips: after 600 ms of rest, at once along a row once one was shown, at once for the keyboard's focus, on a long
  press (500 ms) on touch; they stay while the pointer is on them, go with Esc, a press or a scroll (WCAG 1.4.13); the
  same words are the element's `aria-description` unless they are its name.
- The error dialog: a native modal `<dialog>`, `texts.error` (what to do next: go on, or reload), the technical text
  behind `texts.error_details` (a `<details>`, textContent), `texts.close`; its heights in `dvh` (a `vh` line first),
  `overscroll-behavior: contain`; on a phone its button and summary 44 px tall. The loading screen's failure folds its
  technical text the same way (`.dialog-details`).
- Hover only under `@media (hover: hover)` (a hover sticks after a tap; `tests/test_web_build.py` parses both sheets);
  one press for the page's buttons: `scale: 0.96` in 150 ms ease-out (the bar, the lab's commands; a cover
  panel 0.98), no tap highlight. The tooltip has the lamp note's edge (1 px `--theme-field-border`, 6 px radius),
  14 px text on a phone. Under `forced-colors: active` the mask icons are `CanvasText` and the busy marks `Highlight`.
- Motion only under `prefers-reduced-motion: no-preference`; with reduce nothing slides, rises or eases.
- Phone targets are at least 44 px tall; the bar's text never wraps. Text that wraps to three lines or more on a phone
  (the About texts, the loading sentence) has a line height of 1.45.
