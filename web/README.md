# Numerical Fundamentals on the web

The same course in a browser, on a desktop or a phone, as a static site: no server. The application's own Python package
runs in the browser in [Pyodide](https://pyodide.org) (CPython compiled to WebAssembly) in a Web Worker, so every number
and every picture comes from the same code as the desktop window; the page only shows them and sends what the reader
does. This file is the design record and THE contract between the Python side and the page.

## The map
```
web/
    bridge.py          the Python side, without Qt: what gui/ does with the laboratories, ported (below)
    build.py           the build: writes web/dist/ (see "The build")
    fonts/             the page's faces (see "The build")
    shell/
        index.html     the page
        app.js         the page's core: the queue, the bar, the tooltip, the errors, window.NF (see "The shell")
        cover.js       the cover and its About sheet
        lab.js         the chapter, its laboratory and the layer apart
        code.js        the code panel
        worker.js      the Web Worker: Pyodide, NumPy, matplotlib, app.zip unpacked, bridge.Bridge()
        style.css      the base look, the bar, the cover
        lab.css        the chapter, the laboratory, the layer apart, the code panel
```

## The bridge
`bridge.py` plays the window's part with the window's rules and names, so the two read side by side:

| bridge.py | the desktop | what it keeps |
|---|---|---|
| `Bridge` | `gui/main_window.MainWindow`, `gui/cover.CoverView` | cover or chapter, the language, `lab_states` (per chapter, in memory), the code panel, the layer apart |
| `View` | `gui/lab_views.LabView` | one laboratory: its settings and state, the frames, the pointer, its own figure |
| `Apart` | `gui/lab_window.LabWindow` | a laboratory apart (`APART`: `fill_in`, `cg_convergence`) with its own code panel |
| `Code` | `gui/widgets.CodePanel` | open or not, the reading on show, the function chosen |
| `Canvas` | the QtAgg canvas | the figure's Agg canvas; `draw_idle` only marks it |

It imports only Qt-free modules: the cores, `explorers/`, `cover.py`, `palette.py`, `chapters.py`, `i18n/`, and from
`gui/` exactly `chapter_pages`, `pages_*`, `code_notes`, `lab_code`, `localize`, `prose` (app.zip must ship them). It never
imports PySide6, `fundamentals_ui.code`, a Qt module of `gui/` or `validation/` (`tests/test_web.py` checks it in a process
where PySide6 cannot be imported). What the page needs of the Qt modules (the cover's colours, the window's
numbers) is copied into the bridge and checked against the window's modules by a test that runs wherever the window
tests run.

Deliberate differences from the desktop (each small, each said here):
- A laboratory apart is a full-screen LAYER over the page (bar included), at most one, not a second window. `open` and
  `home` close it (forgotten, as a closed window is); a language change brings it back with its settings, and with its
  code panel still open (the desktop's new window starts with the panel closed).
- "View code" in a laboratory apart opens its code. On the desktop the command finds no `Lab.link` in
  `FillInLab`/`ConjugateGradientLab` and does nothing (an open question for the owner); the bridge falls back to the
  code for any command with `Action.opens`.
- Frames run on the page's clock (a token per motion, below) instead of a QTimer; `motion` comes from the page's
  `prefers-reduced-motion` instead of Windows' animation setting.
- The desktop's log window is the view's `error`.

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
| `restore` | | the lab's initial state (only when `restore.shown`) |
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
persist        {language}          keep it (localStorage) and give it back as boot's `saved`
texts          {busy, error, error_details, close, chapters, nudge, nudge_left, nudge_right, nudge_up, nudge_down,
                info, info_new, controls, metrics}
                                   the page's own words (web.json); nudge*: a phone's four arrow buttons; info: the
                                   workbench's "i" (its name and its sheet's title), info_new: what its name adds while
                                   the note changed unread, controls and metrics: the dock's and the strip's group names.
                                   What the page says before Python runs is texts.json's (see "The start").
geometry       the window's numbers (below), the same in every view
bar            {home: {label, tip, current}, chapters: [{number, label, full, short, tip, current}],
                language: {label, current, options: [{code, name}]}}
                   full "1  Linear systems", short "1  Systems", label "1": the bar shows the first form that fits
                   (full, short, number only); tip: the chapter's heading. Home keeps only its icon under
                   geometry.bar.home_words_from px. language.label: the box's tooltip and accessible name;
                   options: the box's languages (names never translated).
cover          null | {purpose, title, lead, cards: [card], about, last}
                   purpose: the kicker over the title; last: the chapter key the arrow keys start from
    card       {chapter, number "01", digit "1" (its key on the keyboard), title, role, name (accessible name),
                picture: {window: [x0, x1, y0, y1], marks: [{kind "line"|"area"|"dots", color "#RRGGBB" (its role's),
                          width (px, before bold), dashed, hollow, points: [[x, y], ...]}]}}
    about      {about, about_tip (the "i" button's name and tip), about_title, about_close, about_close_mark,
                author_label, author_name, author_note, author_link, author_url (open in a new tab, rel=noopener),
                literature_label, book_title, book_authors, book_edition, book_note, book_cited, version}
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
        kind "buttons"  names [str], index        a segmented control; label shown only when not ""
        kind "slider"   index, top (largest index offered), text (the value shown beside it),
                        ends [left, right] or [] (written at its two ends), width (its least width, px),
                        quiet (it has shortcuts: the shortcut buttons, then a 64 px slider and a quiet value),
                        fine_tip (the small slider's tip), shortcuts [{text, checked, tip}]
actions    [action]    in the lab's order
    action   {key, label, tip, visible, enabled, toggle, checked, playing (a "run" that plays: its label is then Pause),
              style, place, apart}
        apart   true when the command opens a laboratory apart: the page sends it with `size: null` (nothing is drawn
                at the chapter's box), shows the layer, measures its figure and asks `render`
        style   "link" (View code, a link's look), "primary" (the main command: large, filled), "quiet" (grey text),
                "chip" (a command under the figure), "plot" (a plot command, checkable when toggle)
        place   "top": beside the controls (or beside the lab's title, below); "tools": with Restore
restore    {shown, label, tip}       a quiet command with the reset icon, last of the tools
lead       HTML        one sentence beside the controls (its own line when commands_below); "" hides it
metrics    [{title (HTML), value (HTML), kind, tip, color, detail (HTML), detail_kind}]
               kind/detail_kind: plain | accent | error | ok | warning; color: a dot "●" before the title in it, "" none
note       {text (HTML), label}      the lamp: hidden when text is ""; its tooltip is text; click/Enter shows it
caption    {text (HTML), label, tip} "Measures": a toggle, CLOSED at first, shown only when text is not ""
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
layout     {commands_below, tools_row, table_beside, stretch, tools_inside, extras_inside, tools_wrap, height,
            least}      height: the lab's own; least: its least height at the width last drawn (null before)
```

How LabView places a lab (`layout`), which the page follows:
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
  `meta.height`); the bridge turns them into device pixels from the bottom, as the desktop's canvas gives them to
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
  (the motion ended). Any change that stops the motion on the desktop (a control, a command, a drag, a key, Restore,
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
- `source` is the function without its docstring, the text the desktop's panel shows; `key` ("roots.newton_phi": the
  last part of its module, a dot, its name) is its entry in the build's `code.json`, whose tokens colour it (the build
  writes the same source). Hovering or focusing a part highlights its `lines` (the desktop's line colour, full width)
  and scrolls the first into view. `locations`: "name  (path/of/its/file.py)" under the parts. `reference`: the book.
- Placement (`geometry.code`): beside the lab, `width` px, from a window `beside_from` px wide; narrower, under the lab,
  `below_least` to `below_most` px tall (a third of the room). The layer apart's panel stands beside its lab.

### `geometry`
The window's numbers the scripts place things by, copied from its Qt modules (tested against them):
- `cover`: `gui/cover.py`'s `COLUMN` ... `BUTTON` in lower case (the journey's column, the thread's rail and nodes, the
  cards' paddings, radius, pictures, rows, their arrival and the About sheet's width). A card's lift (`LIFT`) is
  style.css's own number (checked against the window's); its press is every button's 0.96, not the window's `SINK`.
- `picture`: how `gui/cover.paint_picture` paints the marks in a box of the card: x = left + (px - x0)/(x1 - x0) w, y =
  bottom - (py - y0)/(y1 - y0) h; `bold` = min(max(h / stroke, 1), bold_most); clip to the box grown by 6 px; "area":
  filled in its colour at alpha `area_alpha` + `area_alpha_lit` x lit (lit 0..1 under the pointer), no outline; "line":
  `width` x bold, round caps and joins, `dashed` with flat caps and the dash `dash` in units of the line's width (Qt's;
  on a canvas `setLineDash([3 w, 3 w])`); "dots": circles of radius `dot_radius` x bold with an outline `dot_pen` x bold,
  `hollow` an outline in the colour over the card's ground, else filled in the colour with an outline in the ground. The
  picture's opacity is 0.86 + 0.14 lit.
- `bar.home_words_from` and `code` (above). The numbers only the style sheets use stay in them: the chapter's column
  (1320 px, `gui/page_views.OVERVIEW_COLUMN`) and its lead's width, the table beside the figure (330 px,
  `gui/lab_views.BESIDE_WIDTH`; these two checked against the window's), the commands' heights, the quiet slider's
  width. The bridge keeps for itself the number of commands that makes the tools wrap (`MANY_COMMANDS`) and a slider's
  least width (`SLIDER_WIDTH`, sent as the control's `width`).

### Timings (CPython 3.12 on the author's Windows machine; Pyodide is several times slower)
Importing the bridge: 0.4 s. Opening a chapter and drawing its lab at 1100 x 700: 0.09 to 0.25 s (roots the slowest);
a phone's figure (390 px, ratio 2): 0.06 to 0.17 s; a hover that changes what is under the pointer redraws the whole
figure (chapters 1, 4 and 5: 0.07 to 0.09 s); opening the code panel: 5 ms. The conjugate gradient apart is the slowest
by far: its first state runs the method on every grid of its slider (n up to 256) with and without Jacobi, 1.6 s with
its draw; another tolerance pays that again (1.1 s), another side or scale 0.4 s (`explorers/linear_systems_cg.runs`
keeps 64 runs). The whole `tests/test_web.py` runs in about 15 s.

## The build
`python web/build.py` writes `web/dist/` (git-ignored; emptied first, and only when it is a folder the build wrote) with
the standard library, the project's packages and the fontTools that comes with matplotlib; it imports PySide6 only for
the code's tokens and the desktop's theme. Every file it writes, and its format, is in `build.py`'s docstring:
- the shell's eight files, stamped with the build's fingerprint (`?v=BUILD` on every address of the site's own files),
  Pyodide's pinned address, the version and the Content-Security-Policy (a `<meta>`: GitHub Pages sets no header);
- `app.zip`: the modules of `numerical_fundamentals/` and `fundamentals_ui/` that need no Qt (the rule is computed from
  their imports: `build.left_out`), without `validation/`, the catalogs, and `bridge.py`;
- `texts.json` (the loading screen's words, `build.BOOT_TEXTS`, in both languages), `code.json` (every function a
  reading can show, coloured), `theme.css` (the desktop's colours and type scale as custom properties), `version.json`;
- `fonts/` (Selawik and the subset of DejaVu for the symbols it lacks, with their licences), `icons/`, `.nojekyll`.
The same sources give the same bytes (`tests/test_web_build.py` builds twice).

## The shell
Plain ES2020 in four scripts, one strict IIFE each, loaded with `defer` in this order; no framework, no build step, no
inline script or style (the Content-Security-Policy refuses them), texts through `textContent` but for the fields
marked HTML above.

| file | what it draws | owns |
|---|---|---|
| `app.js` | the loading screen, the chapter bar, the tooltip, the error dialog, the busy note | the worker and its queue, `window.NF`, the arrangement, the address and the history, Esc and Alt+Home |
| `cover.js` | the cover and its About sheet | `NF.screens.cover`, the digits 1 to 6 and the arrows on the cover |
| `lab.js` | the chapter, its laboratory, the layer apart (`#apart`) | `NF.screens.chapter`, `NF.size`, `NF.lab`, the figure's pointer and keys |
| `code.js` | the code panel (beside, under, or a phone's sheet) | `NF.code`, the panel's parts and functions |
| `style.css` | the faces, the base (`[hidden]` hides whatever its display), focus rings, loading, bar, tooltip, dialog, cover, About | its own custom properties (`--face`, `--line`, `--ease`, ...) |
| `lab.css` | the chapter, the laboratory, the layer apart, the code panel | its own faces for numbers and code (`--lab-serif`, `--lab-mono`, with the symbols' face) |

### `window.NF`
The one global, defined by `app.js` before the screens load; the scripts use nothing else of the page's. Two members
are added by lab.js and code.js for each other: `NF.lab = {html(node, text), tip(node, text, html)}` (lab.js: an
HTML field set only when it changed, a tooltip set only when it changed) and `NF.code = {render(host, code, where)}`
(code.js: a code panel in `host` drawn, or with `code` closed or null, hidden and forgotten).
- `el(tag, attrs, ...children)`: an element. `attrs`: `class`, `id`, `text` (textContent), `html` (innerHTML: a field
  marked HTML only), `dataset: {...}`, `on: {event: handler}`, any other key an attribute (`false`, `null`, `undefined`
  left out, `true` an empty attribute). A `style` key throws: style through `element.style.setProperty`, which the
  policy allows. Children: nodes, strings or arrays of them; null skipped.
- `icon(name)`: a `span.icon` (16 px, `currentColor`, a CSS mask of `icons/<name>.svg?v=BUILD`): the files of
  `numerical_fundamentals/gui/assets/icons/`.
- `tip(element, text, options)`: the page's tooltip (below); empty text removes it; again replaces it;
  `{html: true}` only for a field marked HTML.
- `ask(request, options)`: queues `{op, ...}`; one request in flight, in order. `options.replace = "<kind>"`: a request
  of that kind still waiting is dropped and this one goes to the end (the latest wins: pointer moves, resizes, drags).
  At sending, a request without `size` gets `NF.size()` when `NF.size` is a function returning non-null. The answer
  comes back through the screens' `show`.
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
  chooses the workbench or the scrolling page by the viewport's shape (below, "The phone's workbench").
- `reducedMotion()`: `prefers-reduced-motion: reduce` (sent as `motion: false` in `boot`).
- `busy(on)`: the bar's note (`texts.busy`), shown when a request has been in flight for 400 ms; app.js calls it
  around every request; `#screen` gets `aria-busy`. On a phone a sweeping 2 px line instead of the words, outside `#app`
  (`.busy-line`, z-index 50: over the layer apart's 40 and the code sheet's 45), under the bar, or at the viewport's top
  edge when `NF.layers` is not empty as it shows.
- `announce(text)`: a polite live region.
- `layers`: a stack of `{close()}`: whoever opens a layer (the About sheet, the layer apart, a phone's code sheet)
  pushes; Esc closes the top one (app.js pops it first); a layer closed otherwise removes itself.
- `rove(group)`: the one tab stop of a `[role="radiogroup"]` on its checked `[role="radio"]`; the arrows, Home and End
  move along the group and click what they reach, unless a handler of the group already took the key
  (`event.defaultPrevented`).
- `timings`: `{op, ms, worker, pixels}` of the last 200 answers (for measuring; the console has the start's).

### The start
`texts.json` gives the loading screen its words in the language kept (localStorage), else the browser's; a browser
without `Worker` or `WebAssembly` is told so (and which browsers will do). The worker's five stages (`worker.js`
`STAGES`: Python, NumPy, matplotlib, app.zip, the bridge) each post `progress {stage, fraction, next, step, steps,
expected}`: the bar jumps to `fraction`, then creeps toward `next` (an ease-out in `requestAnimationFrame` that slows
and never passes 90 % of the way, so a stage longer than `expected` still moves; with reduced motion it only jumps), and
`web.loading_step` ("Step {n} of {total}") under it changes once per stage, the one live region (stages are said, not
percentages). `ready` sends `boot {saved, language: navigator.language, motion}` before any other request; `failed`,
or an error answer to `boot`, says `loading_failed` with the reason and "Try again" (a reload). The first view hides
the loading screen.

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
  Esc does, and pushes the place again: the chapter stays. On the base cover Back leaves the site even with the About
  sheet open (no entry is pushed for a layer).
- `document.title`: the chapter's title, " · ", `view.app`; on the cover `view.app`. The place is not kept in
  localStorage: the hash survives a reload.

### The bar
As the window's (`gui/main_window.build_toolbar`, `fit_chapter_bar`; `gui/style.py`'s ModeBar): Home with the
application's icon, its word from `geometry.bar.home_words_from` px of window; the six chapters, each showing the first
of `full`, `short`, `label` with which ALL of them fit the row, measured on the row as laid out (the row is tried in each
form, the window's rule: one form for all), the current one in the accent, underlined, semibold, `aria-current="page"`,
the chapter's heading its tooltip and accessible description; a number alone is named by the full name. The language
box at the right end: a native `<select>` (the system's own list, keyboard and screen reader) made transparent over the
window's look (the name shown, as wide as the widest name, and its caret); `bar.language.label` its name and tooltip;
a choice sends `language`. The arrows (and Home, End) move along Home and the chapters; Tab reaches each.
On a phone: one 44 px row (the safe areas kept at its sides), every target 44 x 44 px: Home's icon, the chapters by
number, the language by its code ("EN", "PT"; its `<select>` at 16 px so that iOS does not zoom on focus). The current
chapter shows its short name only when the row holds it whole beside five 44 px tabs (measured: 430 px holds "5
Integração", 390 px "2  Roots"; at 430 px "3  Mín. quadrados" is "3"), else its number, underlined and `aria-current` alike; never
an ellipsis. Under 360 px eight 44 px targets do not fit: the six tabs share what is left (38 px at 320).

### The cover
`gui/cover.py`'s numbers from `geometry.cover`: from `wide` px of room the title's column (`lede_share` of the column,
`lede_least` to `lede_most`) stands beside the journey (`stage_gap` apart, the whole at most `column` wide, centred),
the title a little above the journey's middle (the window's stretches 2 : 3); narrower, the title above and the column
at most `path_width`. A card's height shares the first screen up to `row_most` (or `row_narrow` when the page
scrolls), never less than the tallest card's texts; every title stands at the same height. A card's picture is
`picture_share` of the card up to `picture_most`, none in a card narrower than `picture_least_card`; it is painted on a
`<canvas>` of device pixels by `geometry.picture`'s rules (`paint_picture`: the box grown by 6 px, `bold`, areas,
lines with round caps and joins or dashed with flat caps, dots outlined in the card's ground), again when the card is
lit, resized or the screen's density changes. A card is a `<button>` named by the chapter's heading and described by
its role; lit (ground, node, sentence, picture, the arrow "→") under the pointer or the keyboard's focus, lifted
(the window's `LIFT`) under the pointer, sunk to 0.96 while pressed: the lit, hover and press values are registered custom
properties (`@property --lit` ...) eased as the window's springs (350 and 160 ms), and the canvas follows `--lit` in
script. On a desktop the cards arrive one after another (`stagger_ms`, `rise`) the first time the cover is seen. Keys while the
cover is shown and no layer is open: the digits (`card.digit`) open a chapter, the arrows go from card to card starting
from `cover.last`. The "i" button (top right) opens the About sheet: `panel_width` wide from the right edge over the
cover's whole height, the cover dimmed (the window's `QColor(8, 10, 12, 165)`, named `--about-scrim`), every field of
`cover.about`, the profile's link in a new tab (`rel="noopener noreferrer"`); Esc, its close button or a press outside
close it; the focus goes to its close button, stays inside while it is open (Tab cycles), and comes back to the "i".
On a phone the cover keeps only what leads into a chapter (the owner's choice: no additional information there): the
title on one line beside the "i", without the kicker (it repeats the title) or the lead (the About sheet's kind of
reading), and without the thread and its nodes; then six compact rows 8 px apart, each one button at least 64 px tall:
its picture at the left (88 x 64 px, painted for that box at the screen's density), its title and role at the right,
wrapped, never cut. At 390 x 844 and 360 x 780 the six fit the first screen; at 320 x 640 the roles take four lines
and the cover scrolls a third of a screen. The About sheet keeps everything and takes the whole screen.

### The phone's workbench
On a phone (`body[data-layout="phone"]`) in portrait (`innerHeight > innerWidth`) at least 560 px tall (`BENCH_FROM`),
a chapter is ONE SCREEN THAT NEVER SCROLLS AS A PAGE, as Statistical Fundamentals' phone bench: the lab card is the
bench (`.lab-bench`, the chapter section `.bench`, `body.lab-benched`), filling the room under the bar; in landscape or
on a shorter screen the scrolling page (`lab.js`'s head comment) stays exactly as it was, and the desktop is untouched
(checked: every visible element of every chapter and of the layer apart at 1500 x 900, and of every chapter at 700 x
375, has the same box and text before and after). Top to bottom:
- the ROW (`.bench-row`, 44 px): the chapter's title on one line (an ellipsis; the bar shows only the numbers), then
  44 x 44 px icon buttons 8 px apart (`.bench-icon`): Restore (`reset`, when `restore.shown`), "i" (when the lab has a
  lead, a note or a caption), View code (`book`, the "link" commands). Their labels are read, not shown, and their
  tooltips come on a long press.
- the STAGE (`.bench-stage`): the figure at the screen's width, asked with `size.height: null` as on any phone, and the
  table under it; it takes the room the others leave and scrolls inside itself (`overscroll-behavior: contain`), its
  lower edge fading while more lies below (`.more`). The finger keeps its rules (the plots of `meta.plots` hold it,
  the rest pans the stage). Neither a control nor a command moves its scroll; a rebuild of the same lab (a language)
  keeps it, and the dock's; another chapter starts at the top.
- the STRIP (`.bench-strip`, 48 px, only with metrics): the metrics on one line, each its title over its value (a
  detail beside the value), scrolling sideways, its right edge fading while more lies there; a labelled group
  (`texts.metrics`), a tab stop for the keyboard's scroll, no live region.
- the DOCK (`.bench-dock`, a group named `texts.controls`): every control (a segmented one on its line, its label
  beside it while both fit; a slider label | track | value; the check boxes) and every command but the main ones as
  chips (a "quiet" or "plot" command docked looks like a chip; pressed: filled with the accent and bolder), then the
  four arrows of a lab that drags. Its height is its content's, at most `--dock-most` = max(96, min(0.38 x bench,
  bench - row - strip - foot - 340)) px (`DOCK_FLOOR`, `DOCK_SHARE`, `STAGE_GOOD` in lab.js, `settleBench`): on a tall
  phone everything shows without scrolling the dock; on a small one the dock gives way first so that the stage keeps
  340 px, down to two rows (96 px), then the stage. Beyond its most it scrolls, its lower edge fading.
- the FOOT (`.bench-foot`, 57 px with its 4 px paddings, only while a "primary" command is on show): the primary
  commands filled, 48 px tall, side by side in equal widths (a label that changes keeps the width), the bottom
  safe-area inset under them. Without a foot the dock keeps that inset.
"i" opens a sheet over the bench's lower part (`.bench-sheet`, at most 64 % of it): a modal dialog titled
`texts.info`, the bench's other parts and the bar inert, pushed on `NF.layers` (Esc and Back close it, so does a press
outside it), the focus on its close button and back on "i" when it closes. It holds what is read, not operated: the
lab's lead, the note of the state (the lamp's look, named `note.label`), the caption under "Measures". While the note
differs from the one last read there, "i" carries a dot at its corner and its name adds `texts.info_new`; nothing opens
by itself. The laboratories apart take the same form in their layer: its header is the row (the heading, Restore, "i",
View code, and Close as a 44 px "✕"). A change of arrangement (a rotation, a resize across 560 px of height or the
phone's widths) builds the screen again and closes the "i" sheet and the code sheet first, so nothing is left inert.
Measured in the Browser pane (Chromium, emulated touch): the document never scrolls; at 375 x 812 the dock holds every
control of every chapter's first state without scrolling; at 360 x 640 the stage keeps 340 px.

### Look, keyboard, accessibility
- Colours only from `theme.css`; sizes in the desktop's points (`pt`, 4/3 px), from the window's modules; the faces
  Selawik (Segoe UI's metrics) and the symbols it lacks, served by the site; Cambria and Consolas from the system.
- One focus ring everywhere (`:focus-visible`, 2 px accent); a card's ring is the window's, inside the card.
- Tooltips: after 600 ms of rest, at once along a row once one was shown, at once for the keyboard's focus, on a long
  press (500 ms) on touch; they stay while the pointer is on them, go with Esc, a press or a scroll (WCAG 1.4.13); the
  same words are the element's `aria-description` unless they are its name.
- The error dialog: a native modal `<dialog>`, `texts.error` (what to do next: go on, or reload), the technical text
  behind `texts.error_details` (a `<details>`, textContent), `texts.close`; its heights in `dvh` (a `vh` line first),
  `overscroll-behavior: contain`; on a phone its button and summary 44 px tall.
- Hover only under `@media (hover: hover)` (a hover sticks after a tap; `tests/test_web_build.py` parses both sheets);
  one press for the page's buttons: `scale: 0.96` in 150 ms ease-out (the bar, the "i", the lab's commands; a cover card
  by its `--press`), no tap highlight. The tooltip has the lamp note's edge (1 px `--theme-field-border`, 6 px radius),
  14 px text on a phone. Under `forced-colors: active` the mask icons are `CanvasText` and the busy marks `Highlight`.
- Motion only under `prefers-reduced-motion: no-preference`; with reduce nothing slides, rises or eases.
- Phone targets are at least 44 px tall; the bar's text never wraps. Text that wraps to three lines or more on a phone
  (a card's role, the About texts, the loading sentence) has a line height of 1.45.
