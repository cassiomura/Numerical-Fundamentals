/*
 * Numerical Fundamentals, the web version: the CHAPTER screen, its laboratory as a BENCH, and the LAYER APART
 * (window.NF.screens.chapter): the page's side of gui/lab_views.LabView (a laboratory at work), gui/lab_window.LabWindow
 * (a laboratory apart: here a full-screen layer) and gui/main_window.arrange_panel (the code panel; its body is code.js's
 * NF.code). Nothing is computed here: every number, word and picture comes in the bridge's view (web/README.md, "The
 * view"; the bench's own readings in lab.bench, web/bench.py); this file only places them, paints the figure and sends
 * what the reader does.
 *
 * Structure. Two SURFACES, each a laboratory with its own figure: "chapter" (in section#chapter) and "apart" (in
 * div#apart). A surface keeps one <canvas> for its whole life (moved into each new tree), so that the picture survives
 * a rebuild. Three arrangements (arrangement()):
 *
 * The DESKTOP bench, under the bar (or under the layer's own head): an ASIDE of ASIDE_WIDTH px that scrolls on its own
 * (the chapter's overline and title; the QUESTION card: bench.question over the lab's note, and "About this
 * experiment", a popover anchored to its button with what the first screen leaves out: the chapter's lead, the lab's
 * lead, the measures and the caption; the lab's CONTROLS in its order, each with its label line (the "How it works"
 * pill at its right when a scene of bench.scenes is placed on it), the RULE lines of bench.rules and the BLOCK of
 * bench.block under the control PLACES names; the COMMANDS; the FOOT: the chapter's main command, filled, over Restore
 * and View code), and the MAIN column: the FIGURE card, as large as the room leaves it, then the STRIP (bench.strip on
 * one line; no items, no strip) and the table. The code panel splits the main column: beside the figure from geometry.code.beside_from px of window, else
 * under it, so the aside and its controls stay whole.
 *
 * The phone's WORKBENCH (a phone in portrait from BENCH_FROM px of height): one screen that never scrolls as a page. The
 * bar (app.js) says back, the chapter's number and title, and holds this file's two icons: "How it works" (the first
 * scene offered) and View code (the layer apart has the same row of its own: close, heading, the two icons). Under it a
 * TABLIST: Figure | The experiment (chapter 5: Figure | Errors | The experiment, where Errors is the lab's own toggle
 * on, Figure off: one stage). The panel Figure: the STAGE (the figure at the panel's width, drawn at the lab's least
 * height for it, and the table under it, scrolling inside itself, its lower edge fading while more lies below), the
 * STRIP (bench.strip on one line that scrolls sideways), the DOCK sheet (every control and the other commands; its own
 * content's height, at most DOCK_SHARE of the panel and never so tall that the stage keeps less than STAGE_GOOD, never
 * less than DOCK_FLOOR: settleBench) and the FOOT (Restore, then the lab's primary commands or, without any, its first
 * other one; no foot in a lesson with no next step, whose Restore is the first of the chips: placeRestore). The panel
 * The experiment: the question, the note, the rule lines each with its pill, the block, the
 * commands that open a laboratory apart, and the About contents.
 *
 * The scrolling PAGE (a phone in landscape, or a short one): the same parts in the same order, as a page that scrolls
 * with the document: the figure at the screen's width, the strip, the controls, the commands, then the experiment.
 *
 * The incremental update. show() is called after every answer (a pointer move that changed the picture included): the
 * page is built once per (chapter, language, arrangement), the lab once per signature of its structure (the controls,
 * the commands, the layout's fixed flags, the language), and then only patched: values, visibility, enabled states,
 * labels, the bench's readings (rebuilt only when their content changed, their nodes kept so that a focused pill keeps
 * the focus), the table, the picture. A rebuild puts the keyboard's focus back on the element with the same data-focus
 * key. NF.size measures the topmost surface's figure box; after each answer (and on every resize, ResizeObserver) the
 * box is measured again and a "render" is asked only when the picture on screen was drawn for another size.
 *
 * The figure. A canvas of meta.pixel_width x meta.pixel_height device pixels shown at their CSS size and moved by the
 * fraction of a device pixel its box starts at (crisp, never resampled), painted with putImageData. Pointer: move,
 * press, release, leave in CSS pixels of the figure as drawn ("pointer" moves replace each other; a press and a release
 * never do), the pointer captured on a press, touch: true for fingers and pens (whose moves count only while pressed).
 * Keys: the figure is focusable; the four arrows send "key". Frames: an answer with lab.playing waits its ms and asks
 * frame {token} (one timer per surface, the newest answer replacing it). On a phone the figure scrolls the page (or
 * the stage: pan-y) and a tap still reaches the lab; only over its PLOTS (meta.plots, grown by PLOT_GROW, never within
 * EDGE_LANE of the screen's right edge) a lab that drags keeps the finger; four arrow buttons send the keys.
 *
 * The keyboard. Segmented controls are radio groups with one tab stop (NF.rove; the arrows move and choose, app.js);
 * the phone's tablist moves with the arrows too; sliders are native ranges; every command is a button (a disabled one
 * is aria-disabled, its tooltip still readable); the figure answers the arrows. The About popover and the layer apart
 * close with Esc (NF.layers) and give the focus back to what opened them; a "How it works" scene is NF.scene's
 * (scene.js), opened only when that script is there (else no pill is shown).
 */
"use strict";
(() => {
  const NF = window.NF;
  const el = (...args) => NF.el(...args);
  const RESIZE_MS = 90;                  // gui/lab_views: a resized figure is drawn again once the size rests
  const PLOT_GROW = 12;                  // CSS pixels: a plot's box for the finger, grown so that a point at its edge is caught
  const EDGE_LANE = 12;                  // CSS pixels: beside a figure that drags, the screen's right edge always scrolls
  const NUDGE_DELAY = 400, NUDGE_EVERY = 250;   // ms: a held arrow button repeats every NUDGE_EVERY after NUDGE_DELAY
  const NUDGES = [["left", "←"], ["up", "↑"], ["down", "↓"], ["right", "→"]];
  const LEAST_WIDTH = 120;               // bridge.LEAST_WIDTH
  const MOST_RATIO = 2;                  // bridge.MOST_RATIO
  const ONE_ROW = 3;                     // the options of a choice that always share one row (arrange)
  const meter = document.createElement("canvas").getContext("2d");     // the names' widths, unwrapped (arrange)
  const KEYS = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down" };
  // The workbench (web/README.md, "The chapter's bench"): a phone in portrait at least BENCH_FROM px tall; the dock
  // takes its content's height, at most DOCK_SHARE of the panel, and gives way while the stage keeps under STAGE_GOOD
  // px, but never under DOCK_FLOOR (two rows); FADE_SLACK px of more beyond an edge before it fades.
  const BENCH_FROM = 560, DOCK_SHARE = 0.38, STAGE_GOOD = 340, DOCK_FLOOR = 96, FADE_SLACK = 2;
  // The desktop's popover "About this experiment": at most POP_WIDTH px wide, POP_GAP px from its button, and opened
  // above it when less than POP_LEAST px are left below.
  const POP_WIDTH = 440, POP_GAP = 8, POP_LEAST = 240, POP_MARGIN = 16;
  // Where the bench's rule lines and its block stand (web/README.md, "The bench"): under the first of these controls
  // on show ("rules": a group of their own at the top of the controls, each line with its pill), unless the first scene
  // names its place. A lab's toggle the phone shows as a tab ("Errors"). step: the control on show only in the lesson that
  // has a next step; in the others a phone's Restore goes up to the chips (placeRestore).
  const PLACES = {
    "linear.overview": { rules: ["method", "stage"], step: "method" },
    "linear.fill_in": { rules: ["order"] },
    "roots.overview": { rules: ["method"], block: "method" },
    "least_squares.overview": { rules: ["mode"] },
    "interpolation.overview": { rules: ["strategy"] },
    "integration.overview": { rules: ["method"], block: "method", tab: "errors" },
    "ode.overview": { rules: ["rules"], block: "rate" },
  };
  // The palette names the bench speaks (bench.py's HUES and the ruler's white): lab.css's --hue-<NAME>.
  const HUES = new Set(["BLUE", "GOLD", "GREEN", "TEAL", "RED", "SLATE", "PURPLE", "YELLOW", "WHITE"]);
  const CACHE_MOST = 64;                 // the bench's nodes kept by their content, forgotten past this many
  const TAB_INSET = 3;                   // px: the chosen tab's raised ground inside its 44 px target, on the groove

  const screen = document.getElementById("chapter");
  const layer = document.getElementById("apart");
  const app = document.getElementById("app");
  screen.classList.add("lab-screen");

  // ---------------------------------------------------------------- the bridge's HTML and the tooltips
  // A field marked HTML comes from the app's own code and catalogs, without a style attribute (the bridge takes Qt's
  // inline styles out of prose_html; lab.css sets the leading they gave).
  const shownHTML = new WeakMap(), tips = new WeakMap();

  function words(text) {
    return String(text === undefined || text === null ? "" : text);
  }

  function setHTML(node, text) {                                    // only for the fields web/README.md marks HTML
    const html = words(text);
    if (shownHTML.get(node) === html) return;
    shownHTML.set(node, html);
    node.innerHTML = html;
  }

  function setText(node, text) {
    const said = words(text);
    if (node.textContent !== said) node.textContent = said;
  }

  function plain(text) {                                            // an HTML field's words (an accessible name)
    const template = document.createElement("template");
    template.innerHTML = words(text);
    return (template.content.textContent || "").replace(/\s+/g, " ").trim();
  }

  function tip(node, text, html) {
    const said = (html ? "h" : "t") + words(text);
    if (tips.get(node) === said) return;
    tips.set(node, said);
    NF.tip(node, words(text), html ? { html: true } : undefined);
  }

  NF.lab = { html: setHTML, tip };                                  // shared with code.js

  // ---------------------------------------------------------------- the surfaces
  const state = {
    view: null, shown: false, mode: "", header: "", page: null,
    apartOpen: false, apartKey: "", apartNodes: null, apartLayer: null, apartOpener: null, closing: false,
    opener: null,
  };
  const surfaces = { chapter: makeSurface("chapter"), apart: makeSurface("apart") };
  const observed = new Map();
  const observer = window.ResizeObserver ? new ResizeObserver((entries) => {
    for (const entry of entries) {
      const s = observed.get(entry.target);
      if (s) later(s);
    }
  }) : null;

  function makeSurface(name) {
    const canvas = el("canvas", { class: "lab-canvas", tabindex: "0", role: "img", width: 1, height: 1,
                                  "aria-keyshortcuts": "ArrowLeft ArrowRight ArrowUp ArrowDown" });
    const alert = el("div", { class: "lab-alert", hidden: true });
    const plots = el("div", { class: "lab-plots", "aria-hidden": "true" });
    const box = el("div", { class: "lab-figure" }, canvas, plots, alert);
    const s = { name, canvas, box, alert, plots, plotsSaid: "", lab: null, labKey: "", signature: "", nodes: null, meta: null,
                painted: false, timer: 0, fitTimer: 0, asked: "", down: false, root: null, card: null, code: null,
                codeMode: "", split: null, alertSaid: "", about: null, aboutAway: null, tab: "figure", kept: null };
    wireFigure(s);
    return s;
  }

  // The arrangement: "desktop"; on a phone the workbench in portrait from BENCH_FROM px of height, else the page that
  // scrolls (landscape, or a short screen).
  function arrangement() {
    if (!NF.phone()) return "desktop";
    return window.innerHeight > window.innerWidth && window.innerHeight >= BENCH_FROM ? "bench" : "phone";
  }

  function watch(s, node) {
    if (!observer || !node || observed.get(node) === s) return;
    observed.set(node, s);
    observer.observe(node);
  }

  // A surface's page built again: its old page is no longer watched, and its old code panel and About popover are
  // closed (a phone's code sheet gives back the bar and the page it made inert), so that nothing of the tree replaced
  // stays alive.
  function forget(s) {
    closeAbout(s, true);
    for (const [node, owner] of observed) {
      if (owner === s && node !== s.box) {
        observed.delete(node);
        observer.unobserve(node);
      }
    }
    if (s.code) NF.code.render(s.code, null);
    s.root = s.code = null;
  }

  function topSurface() {
    if (!state.shown) return null;
    if (state.apartOpen && surfaces.apart.nodes) return surfaces.apart;
    return surfaces.chapter.nodes ? surfaces.chapter : null;
  }

  // ---------------------------------------------------------------- the figure's box
  // The box the topmost figure may take: its width; its height the figure card's room (a desktop: the card fills what
  // the main column leaves), or null (a phone: the lab's least height for that width). A box not on show (the phone's
  // other tab) asks nothing. Nor does a tree built for another arrangement than the viewport's now (a resize across the
  // phone's widths, measured by the ResizeObserver before NF.onLayout builds the screen again): the new tree measures.
  function measure(s) {
    if (!s || !s.nodes || !s.box.isConnected || arrangement() !== state.mode) return null;
    const width = s.box.clientWidth;
    if (!width) return null;
    const ratio = window.devicePixelRatio || 1;
    if (state.mode !== "desktop") return { width: Math.floor(width), height: null, ratio };
    const card = s.nodes.figureCard;
    if (!card) return null;
    const room = card.clientHeight;
    // The width the box will have once the figure takes its height: with the card's scroll bar if the lab's least
    // height does not fit the room, else without it (a scroll bar that only comes and goes between two answers would
    // ask for a third picture).
    const least = s.meta && s.meta.least ? s.meta.least : s.lab.layout.least || s.lab.layout.height;
    card.style.setProperty("overflow-y", room < least ? "scroll" : "hidden");
    const settled = s.box.clientWidth;
    card.style.removeProperty("overflow-y");
    return { width: Math.floor(settled || width), height: Math.max(Math.floor(room), 1), ratio };
  }

  NF.size = () => measure(topSurface());

  // The picture on screen drawn for the box as it is now (the bridge's own rounding and clamps)?
  function matches(s, want) {
    const meta = s.meta;
    if (!meta || !meta.width) return false;
    const ratio = Math.min(Math.max(want.ratio, 1), MOST_RATIO);
    const width = Math.max(Math.round(want.width), LEAST_WIDTH);
    if (width !== meta.width || Math.abs(ratio - meta.ratio) > 1e-6) return false;
    if (want.height === null || !s.lab || !s.lab.layout.stretch) return true;
    return Math.max(Math.round(want.height), meta.least) === meta.height;
  }

  function fit(s) {
    if (!s || s !== topSurface()) return;
    const want = measure(s);
    if (!want) return;
    if (matches(s, want)) {
      s.asked = "";
      return;
    }
    const key = s.labKey + JSON.stringify(want);
    if (s.asked === key) return;                                   // asked already: its answer is on its way
    s.asked = key;
    NF.ask({ op: "render" }, { replace: "render" });
  }

  function later(s) {
    clearTimeout(s.fitTimer);
    s.fitTimer = setTimeout(() => {
      settleBench(s);
      placePills(s);
      placePlots(s);
      placeAbout(s);
      foldStrip(s);
      fit(s);
    }, RESIZE_MS);
  }

  // ---------------------------------------------------------------- the picture
  function paint(s, meta, pixels) {
    if (!meta || !meta.width) return;
    s.meta = meta;
    const canvas = s.canvas;
    s.box.style.setProperty("height", meta.height + "px");
    const ratio = meta.ratio || 1;
    const width = meta.pixel_width ? meta.pixel_width / ratio : meta.width;
    const height = meta.pixel_height ? meta.pixel_height / ratio : meta.height;
    canvas.style.setProperty("width", width + "px");
    canvas.style.setProperty("height", height + "px");
    if (pixels && meta.pixel_width) {
      if (canvas.width !== meta.pixel_width) canvas.width = meta.pixel_width;
      if (canvas.height !== meta.pixel_height) canvas.height = meta.pixel_height;
      const context = canvas.getContext("2d");
      context.putImageData(new ImageData(new Uint8ClampedArray(pixels), meta.pixel_width, meta.pixel_height), 0, 0);
      s.painted = true;
    } else if (meta.same && !s.painted) {                           // the bridge thinks the page has it: it has not
      NF.ask({ op: "render", force: true }, { replace: "render" });
    }
    align(s);
    placePlots(s);
    foldBench(s);
  }

  // A phone keeps the finger only over the plots of a figure that drags (meta.plots: [x, y, width, height] in CSS pixels
  // of the figure as drawn): a transparent box over each, grown by PLOT_GROW, never past the figure nor within
  // EDGE_LANE of the screen's right edge (a lane that always scrolls). Elsewhere the figure scrolls the page, or on the
  // workbench its stage (pan-y).
  function placePlots(s) {
    const meta = s.meta;
    const wanted = NF.phone() && s.lab && s.lab.draggable && s.painted && meta && Array.isArray(meta.plots) && s.box.isConnected;
    let boxes = [];
    if (wanted) {
      const screenRight = document.documentElement.clientWidth || window.innerWidth;
      const right = Math.min(meta.width, screenRight - EDGE_LANE - s.box.getBoundingClientRect().left);
      boxes = meta.plots.map(([x, y, w, h]) => {
        const left = Math.max(0, x - PLOT_GROW), top = Math.max(0, y - PLOT_GROW);
        const width = Math.min(right, x + w + PLOT_GROW) - left, height = Math.min(meta.height, y + h + PLOT_GROW) - top;
        return width > 0 && height > 0 ? [left, top, width, height].map((v) => Math.round(v)) : null;
      }).filter(Boolean);
    }
    const said = JSON.stringify(boxes);
    if (said === s.plotsSaid) return;
    s.plotsSaid = said;
    s.plots.replaceChildren(...boxes.map(([left, top, width, height]) => {
      const node = el("div", { class: "lab-plot-box" });
      node.style.setProperty("left", left + "px");
      node.style.setProperty("top", top + "px");
      node.style.setProperty("width", width + "px");
      node.style.setProperty("height", height + "px");
      return node;
    }));
  }

  // On a screen of 1.25 or 1.5 device pixels per CSS pixel a box may start between two device pixels: the canvas is
  // moved by that fraction, so that its pixels lie on the screen's and stay crisp.
  function align(s) {
    const canvas = s.canvas;
    canvas.style.removeProperty("transform");
    const meta = s.meta;
    const ratio = window.devicePixelRatio || 1;
    if (!meta || !meta.pixel_width || Math.abs(meta.ratio - Math.min(ratio, MOST_RATIO)) > 1e-6) return;
    const box = canvas.getBoundingClientRect();
    const dx = (Math.round(box.left * ratio) - box.left * ratio) / ratio;
    const dy = (Math.round(box.top * ratio) - box.top * ratio) / ratio;
    if (Math.abs(dx) > 0.001 || Math.abs(dy) > 0.001) {
      canvas.style.setProperty("transform", `translate(${dx.toFixed(3)}px, ${dy.toFixed(3)}px)`);
    }
  }

  // ---------------------------------------------------------------- the pointer and the keys on the figure
  function point(s, event) {
    const meta = s.meta;
    const box = s.canvas.getBoundingClientRect();
    if (!meta || !meta.width || !box.width || !box.height) return null;
    return { x: (event.clientX - box.left) * meta.width / box.width, y: (event.clientY - box.top) * meta.height / box.height };
  }

  // The pointer is heard on the figure's box (s.box), so that a press on the canvas and one on a plot's box (placePlots)
  // are one and the same; its coordinates are always the canvas's as drawn. A finger outside the plots presses (a tap
  // still reaches the lab) and, when it moves, scrolls the page: the browser then cancels it, which sends the release.
  function wireFigure(s) {
    const canvas = s.canvas, area = s.box;
    const touch = (event) => event.pointerType !== "mouse";
    const send = (kind, event, options) => {
      const at = point(s, event);
      if (!at) return false;
      NF.ask({ op: "pointer", kind, x: round(at.x), y: round(at.y), touch: touch(event) }, options);
      return true;
    };
    area.addEventListener("pointerdown", (event) => {
      if (event.button !== 0 || s !== topSurface() || !s.painted) return;
      if (!send("press", event)) return;
      s.down = true;
      if (!touch(event)) canvas.focus({ preventScroll: true });     // the desktop: a press gives the figure the keys
      try {
        area.setPointerCapture(event.pointerId);
      } catch (error) {
        /* the pointer is gone already */
      }
    });
    area.addEventListener("pointermove", (event) => {
      if (s !== topSurface() || !s.painted || (touch(event) && !s.down)) return;
      send("move", event, { replace: "pointer" });
    });
    const up = (event) => {
      if (!s.down) return;
      s.down = false;
      if (!send("release", event)) NF.ask({ op: "pointer", kind: "release", x: 0, y: 0, touch: touch(event) });
    };
    area.addEventListener("pointerup", up);
    area.addEventListener("pointercancel", up);
    area.addEventListener("lostpointercapture", up);
    area.addEventListener("pointerleave", (event) => {
      if (touch(event) || s.down || s !== topSurface() || !s.meta) return;
      NF.ask({ op: "pointer", kind: "leave", x: 0, y: 0, touch: false }, { replace: "pointer" });
    });
    canvas.addEventListener("keydown", (event) => {
      const key = KEYS[event.key];
      if (!key || event.altKey || event.ctrlKey || event.metaKey || s !== topSurface()) return;
      event.preventDefault();
      NF.ask({ op: "key", key });
    });
    area.addEventListener("contextmenu", (event) => { if (s.down) event.preventDefault(); });
  }

  function round(value) {
    return Math.round(value * 100) / 100;
  }

  // ---------------------------------------------------------------- frames, the page's clock
  function schedule(s, lab) {
    clearTimeout(s.timer);
    s.timer = 0;
    if (!lab || !lab.playing) return;
    const { token, ms } = lab.playing;
    s.timer = setTimeout(() => {
      s.timer = 0;
      NF.ask({ op: "frame", token });
    }, Math.max(0, Number(ms) || 0));
  }

  // ---------------------------------------------------------------- the segmented controls
  // gui/lab_views.Segmented: the buttons on one dark track, the chosen one a lighter pill that slides to it. A group of
  // choices is a radio group (one tab stop, NF.rove) of OPTIONS side by side: an equal grid that never leaves one option
  // alone on a last row (columns()); a slider's shortcuts are plain buttons, pressed when the value is theirs (no pill
  // while the value is another).
  function segmented(names, radio, label, focus, choose) {
    const pill = el("span", { class: "segment-pill", "aria-hidden": "true", hidden: true });
    const node = el("div", { class: "segmented" + (radio ? " options" : " shortcuts"), role: radio ? "radiogroup" : "group",
                             "aria-label": label || null }, pill);
    const group = { node, pill, buttons: [], radio, at: "", chosen: -1, width: -1 };
    if (radio) setColumns(group, names.length <= ONE_ROW ? names.length : 2);   // settled once it is laid out (arrange)
    group.buttons = names.map((name, index) => {
      const button = el("button", { class: "segment", type: "button", dataset: { focus: focus + ":" + index },
                                    role: radio ? "radio" : null, "aria-checked": radio ? "false" : null,
                                    "aria-pressed": radio ? null : "false",
                                    on: { click: () => {
                                      if (radio && button.getAttribute("aria-checked") === "true") return;
                                      if (radio) check(group, index);          // at once; the answer confirms it
                                      choose(index);
                                    } } },
                         el("span", { class: "segment-text" }, el("span", {}, name),         // and its bold width, kept (lab.css)
                            el("span", { class: "segment-bold", "aria-hidden": "true" }, name)));
      node.append(button);
      return button;
    });
    return group;
  }

  // The LESSONS of a chapter (a `series` control: web/bench.py's SERIES): steps in an order, each with its number, joined
  // by a line; the one on screen filled. Every step can be chosen at any time (nothing is locked, nothing is marked
  // done): a radio group like the options, its steps read "1 of 3" (aria-posinset, aria-setsize). A column on the
  // desktop's aside, a row on a phone (lab.css).
  function steps(names, label, focus, choose) {
    const node = el("div", { class: "steps", role: "radiogroup", "aria-label": label || null });
    const group = { node, pill: null, buttons: [], radio: true };
    group.buttons = names.map((name, index) => {
      const button = el("button", { class: "step", type: "button", role: "radio", "aria-checked": "false",
                                    "aria-posinset": String(index + 1), "aria-setsize": String(names.length),
                                    dataset: { focus: focus + ":" + index },
                                    on: { click: () => {
                                      if (button.getAttribute("aria-checked") === "true") return;
                                      check(group, index);
                                      choose(index);
                                    } } },
                         el("span", { class: "step-mark", "aria-hidden": "true" }, String(index + 1)),
                         el("span", { class: "step-name" }, name));
      node.append(button);
      return button;
    });
    return group;
  }

  function check(group, index) {
    group.buttons.forEach((button, i) => {
      const on = i === index;
      button.setAttribute(group.radio ? "aria-checked" : "aria-pressed", String(on));
      button.classList.toggle("checked", on);
    });
    if (group.radio) NF.rove(group.node);
    placePill(group);
  }

  // The options' grid: up to ONE_ROW options share one row (a long name wraps inside its cell); more take the most
  // columns whose cells hold every name on one line, among the counts that leave no option alone on a last row (4: four
  // in a row, else two by two). Measured once per width of the track, with the names' bold width (a phone's chosen one).
  function setColumns(group, columns) {
    group.node.style.setProperty("--columns", String(columns));
    group.columns = columns;
  }

  function arrange(group) {
    const count = group.buttons.length;
    if (!group.radio || !group.pill || count <= ONE_ROW) return;
    const width = group.node.clientWidth;
    if (!width || width === group.width) return;
    group.width = width;
    const style = getComputedStyle(group.node), cell = getComputedStyle(group.buttons[0]);
    const inner = width - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight);
    const gap = parseFloat(style.columnGap) || 0;
    const room = parseFloat(cell.paddingLeft) + parseFloat(cell.paddingRight) + 2;
    meter.font = `${cell.fontStyle} 600 ${cell.fontSize} ${cell.fontFamily}`;
    const widest = Math.max(...group.buttons.map((button) => meter.measureText(button.firstElementChild.firstElementChild.textContent).width));
    let columns = 1;
    for (let c = count; c >= 2; c -= 1) {
      if (count % c === 1) continue;                                // one option alone on the last row: never
      columns = c;
      if (widest + room <= (inner - gap * (c - 1)) / c) break;
    }
    if (columns !== group.columns) setColumns(group, columns);
  }

  function placePill(group) {
    if (!group.pill) return;
    arrange(group);
    const chosen = group.buttons.findIndex((button) => button.classList.contains("checked"));
    const button = group.buttons[chosen];
    if (!button || !group.node.offsetParent) {
      group.pill.hidden = !button;
      if (!button) group.at = "";
      return;
    }
    const at = [button.offsetLeft, button.offsetTop, button.offsetWidth, button.offsetHeight].join(" ");
    if (at === group.at && !group.pill.hidden) return;
    const slide = group.at !== "" && chosen !== group.chosen && !NF.reducedMotion();
    group.pill.classList.toggle("still", !slide);
    group.pill.style.setProperty("--x", button.offsetLeft + "px");
    group.pill.style.setProperty("--y", button.offsetTop + "px");
    group.pill.style.setProperty("--w", button.offsetWidth + "px");
    group.pill.style.setProperty("--h", button.offsetHeight + "px");
    group.pill.hidden = false;
    group.at = at;
    group.chosen = chosen;
  }

  function placePills(s) {
    if (!s.nodes) return;
    for (const group of s.nodes.groups) placePill(group);
  }

  // ---------------------------------------------------------------- the controls
  // A control as the lab gives it. On the desktop's aside (mode "desktop") every control has a LABEL LINE over it (its
  // label, a slider's value at the right, the "How it works" pill's slot at the end) and, under it, a slot for the
  // bench's rule lines and block (`after`); a slider's track takes the aside's width, its `ends` in small words under
  // it. On a phone (both arrangements) as before: a segmented control with its label beside it, a slider label | track
  // | value.
  function control(c, mode) {
    const kinds = { check: "lab-check-control", buttons: "lab-buttons", slider: "lab-slider-control" };
    const aside = mode === "desktop";
    const group = el("div", { class: "lab-control " + (kinds[c.kind] || "") + (c.alone ? " alone" : "") + (c.below ? " below" : "") +
                                     (aside ? " aside-control" : "") });
    const parts = { group, kind: c.kind, key: c.key, worded: !!c.label };
    if (aside) {
      parts.pillSlot = el("span", { class: "control-pill", hidden: true });
      parts.head = el("div", { class: "control-head" });
      parts.after = el("div", { class: "control-after", hidden: true });
    }
    if (c.kind === "check") {
      parts.input = el("input", { type: "checkbox", class: "lab-check-box", dataset: { focus: "c:" + c.key },
                                  on: { change: (event) => NF.ask({ op: "control", key: c.key, value: event.target.checked }) } });
      const box = el("label", { class: "lab-check" }, parts.input, el("span", { class: "lab-check-text" }, c.label));
      if (aside) {
        parts.head.append(box, parts.pillSlot);
        group.append(...[parts.head, parts.after].filter(Boolean));
        parts.worded = true;
      } else {
        group.append(box);
      }
    } else if (c.kind === "buttons") {
      const label = c.label ? el("span", { class: "lab-control-label" }, c.label) : null;
      const choose = (index) => NF.ask({ op: "control", key: c.key, value: index });
      parts.segments = c.series ? steps(c.names, c.label || c.tip, "c:" + c.key, choose)       // lessons in an order
                                : segmented(c.names, true, c.label || c.tip, "c:" + c.key, choose);   // options side by side
      if (c.series) group.classList.add("lab-steps");
      if (aside) {
        parts.head.append(label || el("span", { class: "control-spring" }), parts.pillSlot);
        group.append(...[parts.head, parts.segments.node, parts.after].filter(Boolean));
      } else {
        if (label) group.append(label);
        group.append(parts.segments.node);
      }
    } else {
      sliderParts(c, parts, mode);
    }
    return parts;
  }

  // A slider: its label, the shortcut buttons and a 64 px quiet slider (a `quiet` one), or the slider between its two
  // `ends`; then the value it shows. The native range runs over the values' indexes.
  function sliderParts(c, parts, mode) {
    const group = parts.group;
    const phone = mode !== "desktop";
    group.classList.toggle("quiet", !!c.quiet);
    const label = el("span", { class: c.below ? "lab-scrub-label" : "lab-control-label" }, c.label);
    if (c.quiet) {
      parts.shortcuts = segmented(c.shortcuts.map((shortcut) => shortcut.text), false, c.label, "p:" + c.key,
                                  (index) => NF.ask({ op: "pick", key: c.key, index }));
    }
    parts.input = el("input", { class: "lab-range" + (c.quiet ? " quiet" : c.below ? " scrub" : ""), type: "range", min: "0",
                                max: String(c.top), step: "1", value: String(c.index), "aria-label": c.label,
                                dataset: { focus: "c:" + c.key } });
    if (!c.quiet && phone) parts.input.style.setProperty("--slider-width", c.width + "px");
    parts.input.addEventListener("input", () => {
      fill(parts.input);
      NF.ask({ op: "control", key: c.key, value: Number(parts.input.value) }, { replace: "slider" });
    });
    parts.input.addEventListener("pointerdown", () => { parts.dragging = true; });
    const release = () => { parts.dragging = false; };
    parts.input.addEventListener("pointerup", release);
    parts.input.addEventListener("pointercancel", release);
    parts.input.addEventListener("change", release);
    parts.value = el("span", { class: "lab-value" + (c.quiet ? " quiet" : ""), "aria-hidden": "true" });
    const ends = c.ends && c.ends.length === 2 && !c.quiet ?
      el("div", { class: "lab-control-ends" }, el("span", { class: "lab-control-end" }, c.ends[0]),
         el("span", { class: "lab-control-end" }, c.ends[1])) : null;
    if (!phone) {                                                   // the aside: label line, then the track, its ends under it
      parts.head.append(label, parts.value, parts.pillSlot);
      const track = el("div", { class: "lab-track" }, parts.shortcuts ? parts.shortcuts.node : null, parts.input);
      group.append(...[parts.head, track, ends, parts.after].filter(Boolean));
      return;
    }
    group.append(label);
    if (parts.shortcuts) group.append(el("div", { class: "lab-quiet-track" }, parts.shortcuts.node, parts.input), parts.value);
    else group.append(parts.input, parts.value);
    if (ends) group.append(ends);
  }

  function fill(input) {                                            // the part of the track travelled (lab.css's --fill)
    const top = Number(input.max) || 0;
    input.style.setProperty("--fill", top > 0 ? (100 * Number(input.value) / top).toFixed(2) + "%" : "0%");
  }

  function updateControl(parts, c) {
    if (!parts) return;
    parts.group.hidden = !c.visible;
    tip(parts.group, c.tip);
    if (c.kind === "check") {
      if (parts.input.checked !== !!c.checked) parts.input.checked = !!c.checked;
    } else if (c.kind === "buttons") {
      check(parts.segments, c.index);
    } else {
      const input = parts.input;
      if (!parts.dragging || document.activeElement !== input) {
        if (input.max !== String(c.top)) input.max = String(c.top);
        if (input.value !== String(c.index)) input.value = String(c.index);
      }
      fill(input);
      input.setAttribute("aria-valuetext", c.text);
      setText(parts.value, c.text);
      tip(input, c.quiet ? c.fine_tip : "");
      if (parts.shortcuts) {
        c.shortcuts.forEach((shortcut, index) => {
          const button = parts.shortcuts.buttons[index];
          if (!button) return;
          button.setAttribute("aria-pressed", String(!!shortcut.checked));
          button.classList.toggle("checked", !!shortcut.checked);
          tip(button, shortcut.tip);
        });
        placePill(parts.shortcuts);
      }
    }
  }

  // ---------------------------------------------------------------- the commands
  // A command: a button with its label; with `mark` (an icon), a 44 px icon button (its label read, not shown).
  function command(a, mark) {
    const label = el("span", { class: "lab-command-label" + (mark ? " visually-hidden" : "") });
    const button = el("button", { class: mark ? "bench-icon bench-" + a.style : "lab-command lab-" + a.style + (a.apart ? " lab-apart" : ""),
                                  type: "button", dataset: { focus: "a:" + a.key, style: a.style },
                                  "aria-pressed": a.toggle ? "false" : null,
                                  on: { click: () => {
                                    if (button.getAttribute("aria-disabled") === "true") return;
                                    state.opener = button;
                                    // A command that opens a layer apart draws nothing at this box: the layer's figure is
                                    // measured, then asked. It shows at once that it was pressed (busy) until the answer
                                    // comes (updateCommand).
                                    const opensLayer = button.dataset.apart === "true";
                                    if (opensLayer) button.setAttribute("aria-busy", "true");
                                    NF.ask(opensLayer ? { op: "action", key: a.key, size: null } : { op: "action", key: a.key });
                                  } } },
                          label, mark || null);
    return button;
  }

  function updateCommand(button, a) {
    if (!button) return;
    button.hidden = !a.visible;
    setText(button.firstElementChild, a.label);
    if (a.enabled) button.removeAttribute("aria-disabled");
    else button.setAttribute("aria-disabled", "true");
    if (a.toggle) {
      button.setAttribute("aria-pressed", String(!!a.checked));
      button.classList.toggle("checked", !!a.checked);
    }
    button.classList.toggle("playing", !!a.playing);
    button.dataset.apart = String(!!a.apart);                       // as the state on screen says, not as it was built
    button.removeAttribute("aria-busy");                            // an answer came
    tip(button, a.tip);
  }

  // ---------------------------------------------------------------- the arrows as buttons (a phone, a lab that drags)
  // Touch's alternative to a drag (WCAG 2.5.7): what the arrow keys do on the figure, one step per press, repeated while
  // held (every NUDGE_EVERY ms after NUDGE_DELAY; a repeat still waiting gives way to the next). Enter and Space too.
  function nudgeGroup() {
    const texts = NF.texts || {};
    const buttons = NUDGES.map(([key, mark]) => nudgeButton(key, mark, texts["nudge_" + key]));
    return el("div", { class: "lab-nudge", role: "group", "aria-label": texts.nudge || null }, ...buttons);
  }

  function nudgeButton(key, mark, name) {
    const hold = { delay: 0, every: 0, pressed: false };
    const send = (again) => NF.ask({ op: "key", key }, again ? { replace: "nudge" } : undefined);
    const stop = () => {
      clearTimeout(hold.delay);
      clearInterval(hold.every);
      hold.delay = hold.every = 0;
    };
    const button = el("button", { class: "lab-command lab-chip lab-nudge-button", type: "button", "aria-label": name || key,
                                  dataset: { focus: "nudge:" + key } },
                      el("span", { class: "lab-nudge-mark", "aria-hidden": "true" }, mark));
    button.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      stop();
      hold.pressed = true;
      send(false);
      hold.delay = setTimeout(() => {
        hold.every = setInterval(() => (button.isConnected ? send(true) : stop()), NUDGE_EVERY);
      }, NUDGE_DELAY);
    });
    for (const type of ["pointerup", "pointerleave", "pointercancel", "blur"]) button.addEventListener(type, stop);
    button.addEventListener("pointercancel", () => { hold.pressed = false; });   // no click follows
    button.addEventListener("pointerup", () => setTimeout(() => { hold.pressed = false; }, 600));
    button.addEventListener("click", () => {
      if (hold.pressed) {                                           // the pointer's press sent it already
        hold.pressed = false;
        return;
      }
      send(false);                                                  // the keyboard's Enter or Space
    });
    button.addEventListener("contextmenu", (event) => event.preventDefault());
    return button;
  }

  // Restore: on the desktop's foot the icon and its words; on the workbench's foot a 44 px icon (its label read).
  function restoreButton(restore, bench) {
    if (bench) {
      return el("button", { class: "bench-icon bench-restore", type: "button", dataset: { focus: "restore" },
                            on: { click: () => NF.ask({ op: "restore" }) } },
                el("span", { class: "lab-command-label visually-hidden" }, restore.label), NF.icon("reset"));
    }
    return el("button", { class: "lab-command lab-quiet lab-restore", type: "button", dataset: { focus: "restore" },
                          on: { click: () => NF.ask({ op: "restore" }) } },
              NF.icon("reset"), el("span", { class: "lab-command-label" }, restore.label));
  }

  function tableNode(table) {                                       // gui/lab_views.table_html
    const row = (cells, kind) => {
      const tr = el("tr", { class: kind || null });
      for (const cell of cells) {
        const td = kind === "head" ? el("th", { scope: "col" }) : el("td");
        setHTML(td, cell);
        tr.append(td);
      }
      return tr;
    };
    const body = el("tbody", {}, row(table.columns, "head"));
    table.rows.forEach((cells, index) => body.append(row(cells, index === table.chosen ? "chosen" : "")));
    if (table.total && table.total.length) body.append(row(table.total, "total"));
    return el("table", { class: "lab-table-grid" }, body);
  }

  // ---------------------------------------------------------------- the bench's readings (lab.bench), drawn in HTML
  // Plain elements: a hue is a palette NAME the style sheet maps (data-hue -> --hue), a size a custom property set here.
  function hue(node, name) {
    if (HUES.has(name)) node.dataset.hue = name;
    return node;
  }

  function share(value) {                                           // 0..1 -> "37.5%"
    return (100 * Math.min(Math.max(Number(value) || 0, 0), 1)).toFixed(2) + "%";
  }

  // A node kept by its content: the same reading gives the same node (a focused pill keeps the focus, nothing flickers).
  function kept(s, key, make) {
    const cache = s.nodes.cache;
    if (cache.has(key)) return cache.get(key);
    if (cache.size >= CACHE_MOST) cache.clear();
    const node = make();
    cache.set(key, node);
    return node;
  }

  // The strip's items: a reading (label, value), the chips of the coefficients, or the small bars of the error against n.
  function stripItem(item) {
    const node = el("div", { class: "strip-item", dataset: { kind: item.kind } }, el("span", { class: "strip-label" }, item.label));
    if (item.kind === "chips") {
      node.append(el("span", { class: "strip-chips" }, (item.chips || []).map((chip) =>
        el("span", { class: "strip-chip", dataset: { status: chip.status } }, el("b", { class: "strip-chip-name" }, chip.name), chip.word))));
    } else if (item.kind === "bars") {
      const bars = hue(el("span", { class: "strip-bars", "aria-hidden": "true" }), item.color);
      (item.bars || []).forEach((height, index) => {
        const bar = el("span", { class: "strip-bar" + (index === item.current ? " current" : "") });
        bar.style.setProperty("--h", share(height));
        bars.append(bar);
      });
      node.append(bars);
    } else {
      node.append(el("span", { class: "strip-value" }, item.value));
    }
    return node;
  }

  // The "How it works" pill: its words, its name with the method's ("How it works: Newton"); it opens NF.scene's card
  // (scene.js), which gives the focus back to it when it closes. Never changes the lab.
  function scenesReady() {
    return !!(NF.scene && typeof NF.scene.open === "function");
  }

  function offered(bench) {                                          // the scenes the build wrote (scene.js knows them)
    if (!scenesReady()) return [];
    return bench.scenes.filter((scene) => typeof NF.scene.offers !== "function" || NF.scene.offers(scene.key));
  }

  function sceneName(scene) {
    return words((NF.texts || {}).scene_named).replace("{method}", scene.name);
  }

  // Desktop: the card over the surface's main column (the chapter's, or the layer apart's); the focus back to `from`.
  function openScene(s, scene, from) {
    if (!scenesReady()) return;
    const at = state.view && state.view.chapter;
    NF.scene.open({ key: scene.key, name: scene.name, chapter: at ? at.label : "", over: (s.nodes && s.nodes.main) || null, from });
  }

  function pill(s, scene) {
    return kept(s, "pill|" + scene.key + "|" + scene.name, () => {
      const named = sceneName(scene);
      const button = el("button", { class: "scene-pill", type: "button", "aria-label": named, dataset: { focus: "pill:" + scene.key },
                                    on: { click: () => openScene(s, scene, button) } },
                        NF.icon("play"), el("span", { class: "scene-pill-text", "aria-hidden": "true" }, (NF.texts || {}).scene_button || ""));
      tip(button, named);
      return button;
    });
  }

  // A rule line: the method's formula (a dot of its hue before it), and on a line of its own pill when it carries one.
  function ruleLine(s, rule, scene) {
    return kept(s, "rule|" + JSON.stringify(rule) + "|" + (scene ? scene.key : ""), () => {
      const node = el("div", { class: "rule-line" + (scene ? " with-pill" : "") });
      if (rule.color && HUES.has(rule.color)) node.append(hue(el("span", { class: "rule-dot", "aria-hidden": "true" }), rule.color));
      node.append(el("span", { class: "rule-text" }, rule.text));
      if (scene) node.append(pill(s, scene));
      return node;
    });
  }

  // The block: the correct digits per step, the nodes and weights of the three rules, or the ruler of h·λ.
  function blockNode(s, block) {
    return kept(s, "block|" + JSON.stringify(block), () => {
      if (block.kind === "digits") return digitsBlock(block);
      if (block.kind === "weights") return weightsBlock(block);
      if (block.kind === "ruler") return rulerBlock(block);
      return el("div", { hidden: true });
    });
  }

  function digitsBlock(block) {
    const most = Number(block.most) || 1;
    const rows = block.rows.map((row) => {
      const bars = hue(el("span", { class: "digits-bars", role: "img", "aria-label": row.name + ": " + row.values.join(", ") }), row.color);
      for (const value of row.values) {
        const bar = el("span", { class: "digits-bar" });
        bar.style.setProperty("--h", share(value / most));
        bars.append(bar);
      }
      return el("div", { class: "digits-row" }, hue(el("span", { class: "block-name" }, row.name), row.color), bars);
    });
    return el("div", { class: "bench-block block-digits" }, el("div", { class: "block-title" }, block.title), ...rows);
  }

  function weightsBlock(block) {
    const rows = block.rows.map((row) => {
      const track = el("span", { class: "weights-track", "aria-hidden": "true" });
      row.nodes.forEach((at, index) => {
        const dot = el("span", { class: "weights-dot" });
        dot.style.setProperty("--x", share(at));
        dot.style.setProperty("--d", (4 + 14 * (Number(row.sizes[index]) || 0)).toFixed(1) + "px");
        track.append(dot);
      });
      return hue(el("div", { class: "weights-row" + (row.focus ? " focus" : "") }, el("span", { class: "block-name" }, row.name), track),
                 row.color);
    });
    return el("div", { class: "bench-block block-weights" }, el("div", { class: "block-title" }, block.title), ...rows);
  }

  function rulerBlock(block) {
    const most = Number(block.most) || 1;
    const at = (x) => share(x / most);
    const ruler = el("div", { class: "ruler", "aria-hidden": "true" }, el("span", { class: "ruler-line" }));
    for (const zone of block.zones) {
      if (zone.from > 0) ruler.append(place(el("span", { class: "ruler-edge" }), at(zone.from)));
      const word = place(el("span", { class: "ruler-zone" }, zone.word), at(zone.from));
      word.style.setProperty("--w", share((zone.to - zone.from) / most));
      ruler.append(word);
    }
    for (let tick = 0; tick <= most; tick += 1) ruler.append(place(el("span", { class: "ruler-tick" }, String(tick)), at(tick)));
    for (const mark of block.marks) {
      ruler.append(hue(place(el("span", { class: "ruler-mark" }), at(mark.at)), mark.color),
                   hue(place(el("span", { class: "ruler-mark-name" }, mark.name), at(mark.at)), mark.color));
    }
    ruler.append(place(el("span", { class: "ruler-dot" }), at(Math.min(Math.max(Number(block.value) || 0, 0), most))));
    const said = block.label + "; " + block.zones.map((zone) => `${zone.from}–${zone.to}: ${zone.word}`).join("; ") + "; " +
                 block.marks.map((mark) => `${mark.name} ${mark.at}`).join("; ");
    return el("div", { class: "bench-block block-ruler", role: "img", "aria-label": said },
              el("div", { class: "ruler-label", "aria-hidden": "true" }, block.label), ruler);
  }

  function place(node, x) {
    node.style.setProperty("--x", x);
    return node;
  }

  // ---------------------------------------------------------------- "About this experiment"
  // What the first screen leaves out, in this order: the chapter's lead (the chapter only), the lab's lead, the measures
  // (each its title, its value, its detail) and the caption. The desktop's popover and the phone's experiment both.
  function aboutNodes() {
    const nodes = { chapterLead: el("div", { class: "about-lead" }), labLead: el("div", { class: "about-lab-lead" }),
                    measuresHead: el("h3", { class: "about-heading" }), measures: el("div", { class: "about-measures" }),
                    caption: el("div", { class: "about-caption" }), said: "" };
    nodes.root = el("div", { class: "about-body" }, nodes.chapterLead, nodes.labLead, nodes.measuresHead, nodes.measures, nodes.caption);
    return nodes;
  }

  function fillAbout(nodes, lab, chapterLead) {
    setHTML(nodes.chapterLead, chapterLead || "");
    nodes.chapterLead.hidden = !chapterLead;
    setHTML(nodes.labLead, lab.lead);
    nodes.labLead.hidden = !lab.lead;
    setText(nodes.measuresHead, words(lab.caption.label).replace(/^[^\p{L}]+/u, ""));
    const said = JSON.stringify(lab.metrics);
    if (nodes.said !== said) {
      nodes.said = said;
      nodes.measures.replaceChildren(...lab.metrics.map((m) => {
        const title = el("span", { class: "about-measure-title" });
        const value = el("span", { class: "about-measure-value" });
        setHTML(title, m.title);
        setHTML(value, m.value);
        const line = el("p", { class: "about-measure" }, title, ": ", value);
        if (m.detail) {
          const detail = el("span", { class: "about-measure-detail" });
          setHTML(detail, m.detail);
          line.append(" · ", detail);
        }
        return line;
      }));
    }
    nodes.measuresHead.hidden = nodes.measures.hidden = !lab.metrics.length;
    setHTML(nodes.caption, lab.caption.text);
    nodes.caption.hidden = !lab.caption.text;
  }

  function chapterLead(s) {
    return s.name === "chapter" && state.view && state.view.chapter ? state.view.chapter.lead : "";
  }

  // The desktop's popover, anchored to its button: Esc (NF.layers), its close button or a press outside close it; the
  // focus goes into it and comes back to the button.
  function openAbout(s) {
    const n = s.nodes;
    if (!n || !n.aboutPop || s.about || !s.lab) return;
    fillAbout(n.about, s.lab, chapterLead(s));
    n.aboutPop.hidden = false;
    n.aboutButton.setAttribute("aria-expanded", "true");
    placeAbout(s);
    s.about = { close: () => closeAbout(s) };
    NF.layers.push(s.about);
    const away = (event) => {
      if (!n.aboutPop.contains(event.target) && !n.aboutButton.contains(event.target)) closeAbout(s, true);
    };
    s.aboutAway = away;
    document.addEventListener("pointerdown", away, true);
    n.aboutPop.focus({ preventScroll: true });
  }

  // quiet: closed by a press elsewhere or because its tree goes: the focus is left where it is.
  function closeAbout(s, quiet) {
    if (!s.about) return;
    const at = NF.layers.indexOf(s.about);                          // Esc took it off already, or it is still there
    if (at >= 0) NF.layers.splice(at, 1);
    s.about = null;
    document.removeEventListener("pointerdown", s.aboutAway, true);
    s.aboutAway = null;
    const n = s.nodes;
    if (!n || !n.aboutPop) return;
    n.aboutPop.hidden = true;
    n.aboutButton.setAttribute("aria-expanded", "false");
    if (!quiet && n.aboutButton.isConnected) n.aboutButton.focus({ preventScroll: true });
  }

  // Under its button (above it when the room below is short), at most POP_WIDTH wide, never past the window's edges.
  function placeAbout(s) {
    const n = s.nodes;
    if (!s.about || !n || !n.aboutPop || !n.aboutButton.isConnected) return;
    const button = n.aboutButton.getBoundingClientRect(), card = n.question.getBoundingClientRect();
    const width = Math.max(240, Math.min(POP_WIDTH, window.innerWidth - card.left - POP_MARGIN));
    const below = window.innerHeight - button.bottom - POP_GAP - POP_MARGIN;
    const pop = n.aboutPop.style;
    pop.setProperty("--pop-left", Math.round(card.left) + "px");
    pop.setProperty("--pop-width", Math.round(width) + "px");
    if (below >= POP_LEAST) {
      pop.setProperty("--pop-top", Math.round(button.bottom + POP_GAP) + "px");
      pop.setProperty("--pop-most", Math.round(below) + "px");
      pop.removeProperty("--pop-bottom");
    } else {
      pop.setProperty("--pop-top", "auto");
      pop.setProperty("--pop-bottom", Math.round(window.innerHeight - button.top + POP_GAP) + "px");
      pop.setProperty("--pop-most", Math.round(button.top - POP_GAP - POP_MARGIN) + "px");
    }
  }

  // ---------------------------------------------------------------- the lab: built once, then patched
  function signatureOf(lab, extra) {
    const L = lab.layout;
    return JSON.stringify([extra, L.table_beside,
      lab.controls.map((c) => [c.key, c.kind, c.label, c.names, c.ends, c.quiet, c.width, c.alone, c.below,
                               c.shortcuts && c.shortcuts.map((shortcut) => shortcut.text)]),
      lab.actions.map((a) => [a.key, a.style, a.place, a.toggle, !!a.apart]), lab.restore.shown, lab.restore.label]);
  }

  function shown(node) {                                            // a part with something on show
    return !!node && [...node.children].some((child) => !child.hidden);
  }

  function setChildren(node, children) {                            // only when they differ (a focused child keeps the focus)
    const now = [...node.children];
    if (now.length !== children.length || now.some((child, index) => child !== children[index])) node.replaceChildren(...children);
    node.hidden = !children.length;
  }

  // mode: "desktop", "bench" or "phone" (arrangement()); head: the desktop chapter's {overline, title}, a phone's layer
  // apart {tools} (its row's slot for the two icons), or null.
  function buildLab(s, lab, mode, head) {
    closeAbout(s, true);
    const desk = mode === "desktop";
    const n = s.nodes = { controls: {}, actions: {}, groups: [], cache: new Map(), tableSaid: null, stripSaid: null,
                          mode, tabKey: (PLACES[s.labKey] || {}).tab || "" };
    const texts = NF.texts || {};
    const links = [], primaries = [], others = [], aparts = [];
    for (const a of lab.actions) {
      const button = !desk && a.style === "link" ? command(a, NF.icon("code")) : command(a);   // a phone: View code an icon in the bar
      n.actions[a.key] = button;
      if (a.style === "link") links.push(button);
      else if (mode === "bench" && a.key === n.tabKey) n.tabAction = button;   // the workbench: the tab "Errors" says it
                                                                               // (the scrolling page keeps it a chip)
      else if (!desk && a.apart) aparts.push(button);
      else if (a.style === "primary") primaries.push(button);
      else others.push(button);
    }
    if (lab.restore.shown) n.restore = restoreButton(lab.restore, !desk);
    const groups = [];
    for (const c of lab.controls) {
      const parts = control(c, mode);
      n.controls[c.key] = parts;
      if (parts.segments) n.groups.push(parts.segments);
      if (parts.shortcuts) n.groups.push(parts.shortcuts);
      groups.push(parts.group);
    }
    n.figRow = el("div", { class: "lab-figure-row" }, s.box);
    n.table = el("div", { class: "lab-table", hidden: true, tabindex: "0", role: "region" });
    n.stripItems = el("div", { class: "strip-items" });
    n.stripItems.addEventListener("scroll", () => fold(n.stripItems, true), { passive: true });
    if (desk) deskParts(s, lab, head, groups, links, texts);
    else phoneParts(s, lab, mode, head, groups, { links, primaries, others, aparts }, texts);
  }

  // The desktop: the aside (the chapter's head, the question card, the controls, the commands, the foot) and the main
  // column (the figure card, the strip, the table; the code panel beside or under them).
  function deskParts(s, lab, head, groups, links, texts) {
    const n = s.nodes, L = lab.layout, id = "lab-about-" + s.name;
    n.questionText = el("p", { class: "question" });
    n.note = el("div", { class: "question-note", "aria-live": "polite" });
    n.aboutButton = el("button", { class: "about-button", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false",
                                   "aria-controls": id, dataset: { focus: "about" },
                                   on: { click: () => (s.about ? closeAbout(s) : openAbout(s)) } },
                       NF.icon("idea"), el("span", {}, texts.about || ""));
    n.about = aboutNodes();
    const close = el("button", { class: "about-pop-close", type: "button", "aria-label": texts.close || null,
                                 on: { click: () => closeAbout(s) } }, NF.icon("close"));
    n.aboutPop = el("div", { class: "about-pop", id, role: "dialog", "aria-labelledby": id + "-title", tabindex: "-1", hidden: true },
                    el("div", { class: "about-pop-head" }, el("h2", { class: "about-pop-title", id: id + "-title" }, texts.about || ""), close),
                    n.about.root);
    n.question = el("div", { class: "question-card" }, n.questionText, n.note,
                    el("div", { class: "question-foot" }, n.aboutButton), n.aboutPop);
    n.rulesList = el("div", { class: "rules-list" });
    n.rulesGroup = el("div", { class: "lab-control aside-control rules-group", hidden: true },
                      el("div", { class: "control-head" }, el("span", { class: "lab-control-label" }, texts.methods || "")), n.rulesList);
    const low = (a) => s.name === "chapter" && a.style === "primary";   // the next step: at the foot, over Restore
    const commands = lab.actions.filter((a) => a.style !== "link");
    n.commands = el("div", { class: "desk-commands" }, ...commands.filter((a) => !low(a)).map((a) => n.actions[a.key]));
    n.foot = el("div", { class: "desk-foot" }, ...commands.filter(low).map((a) => n.actions[a.key]),
                el("div", { class: "desk-foot-row" }, n.restore || null, ...links));
    const aside = n.aside = el("div", { class: "desk-aside" },
                               head && head.title ? el("div", { class: "desk-head" }, head.overline, head.title) : null,
                               n.question, el("div", { class: "desk-controls" }, n.rulesGroup, ...groups), n.commands, n.foot);
    aside.addEventListener("scroll", () => placeAbout(s), { passive: true });
    n.figureCard = el("div", { class: "desk-figure" }, n.figRow);
    if (L.table_beside) {
      n.table.classList.add("beside");
      n.figRow.append(n.table);
      n.figRow.classList.add("with-table");
    }
    n.stripBox = el("div", { class: "desk-strip", role: "group", "aria-label": texts.metrics || null }, n.stripItems);
    const stage = el("div", { class: "desk-stage" }, n.figureCard, n.stripBox, L.table_beside ? null : n.table);
    s.split = el("div", { class: "lab-split desk-split" }, stage, s.code);
    n.main = el("div", { class: "desk-main" }, s.split);
    s.card.replaceChildren(aside, n.main);
    watch(s, n.figureCard);
  }

  // A phone: the workbench (tabs: the figure's panel and the experiment's) or the scrolling page (the same parts in the
  // same order). The commands: View code an icon in the bar (or the layer's row) with "How it works"; the foot holds
  // Restore and the primary commands, or the first other one when the lab has none; the commands that open a layer
  // apart go with the experiment; the rest are chips in the dock.
  function phoneParts(s, lab, mode, head, groups, commands, texts) {
    const n = s.nodes, bench = mode === "bench";
    const foot = commands.primaries.length ? commands.primaries : commands.others.slice(0, 1);
    const chips = commands.others.filter((button) => !foot.includes(button));
    if (lab.draggable) chips.push(nudgeGroup());
    n.play = el("button", { class: "bench-icon bench-play", type: "button", dataset: { focus: "play" },
                            on: { click: () => {
                              const scene = s.lab && offered(s.lab.bench)[0];
                              if (scene) openScene(s, scene, n.play);
                            } } },
                el("span", { class: "visually-hidden" }), NF.icon("play"));
    n.barTools = [n.play, ...commands.links];
    if (head && head.tools) head.tools.replaceChildren(...n.barTools);
    n.chips = el("div", { class: "lab-tools wrap bench-chips" }, ...chips);
    n.foot = el("div", { class: bench ? "bench-foot" : "page-foot" }, n.restore || null, ...foot);
    n.experiment = experimentPanel(s, commands.aparts, bench, texts);
    if (!bench) {
      n.stripBox = el("div", { class: "page-strip", role: "group", "aria-label": texts.metrics || null }, n.stripItems);
      n.dock = el("div", { class: "page-controls", role: "group", "aria-label": texts.controls || null }, ...groups);
      s.card.replaceChildren(...[n.figRow, n.table, n.stripBox, n.dock, n.foot, n.chips, n.experiment].filter(Boolean));
      return;
    }
    n.stage = el("div", { class: "bench-stage" }, n.figRow, n.table);
    n.stripBox = el("div", { class: "bench-strip", role: "group", "aria-label": texts.metrics || null }, n.stripItems);
    n.dock = el("div", { class: "bench-dock", role: "group", "aria-label": texts.controls || null },
                el("span", { class: "bench-grabber", "aria-hidden": "true" }), ...groups, n.chips);
    n.figurePanel = el("div", { class: "bench-panel bench-figure", id: "lab-figure-" + s.name, role: "tabpanel" },
                       n.stage, n.stripBox, n.dock, n.foot);
    n.tabs = tabList(s, texts);
    n.stage.addEventListener("scroll", () => fold(n.stage, false), { passive: true });
    n.dock.addEventListener("scroll", () => fold(n.dock, false), { passive: true });
    s.card.replaceChildren(...[head && head.row, n.tabs, n.figurePanel, n.experiment].filter(Boolean));
  }

  // The experiment: the question, the note, the rule lines each with its pill (a scene no line names: its pill alone),
  // the block, the commands that open a layer apart, and what "About this experiment" holds.
  function experimentPanel(s, aparts, tabbed, texts) {
    const n = s.nodes, id = "lab-experiment-" + s.name;
    n.expQuestion = el("h2", { class: "exp-question" });
    n.expNote = el("div", { class: "exp-note" });
    n.expRules = el("div", { class: "exp-rules" });
    n.expBlock = el("div", { class: "exp-block" });
    n.expLinks = el("div", { class: "exp-links" }, ...aparts);
    n.expAbout = aboutNodes();
    return el("div", { class: "bench-experiment" + (tabbed ? " bench-panel" : ""), id, role: tabbed ? "tabpanel" : null,
                       tabindex: tabbed ? "0" : null, hidden: tabbed ? true : null },
              n.expQuestion, n.expNote, n.expRules, n.expBlock, n.expLinks,
              el("h2", { class: "exp-about-head" }, texts.about || ""), n.expAbout.root);
  }

  // ---------------------------------------------------------------- the workbench's tabs
  // Figure | The experiment (chapter 5: Figure | Errors | The experiment, Errors being the lab's own toggle on). One tab
  // stop; the arrows, Home and End move and choose (automatic activation).
  function tabList(s, texts) {
    const n = s.nodes;
    const tabs = [["figure", texts.tab_figure], ...(n.tabAction ? [["errors", texts.tab_errors]] : []), ["experiment", texts.tab_experiment]];
    n.tabButtons = tabs.map(([tab, label]) => el("button", {
      class: "bench-tab", type: "button", role: "tab", id: `lab-tab-${s.name}-${tab}`, "aria-selected": "false", tabindex: "-1",
      "aria-controls": tab === "experiment" ? "lab-experiment-" + s.name : "lab-figure-" + s.name, dataset: { tab, focus: "tab:" + tab },
      on: { click: () => chooseTab(s, tab) } }, el("span", { class: "bench-tab-text" }, label || tab)));
    const list = el("div", { class: "bench-tabs", role: "tablist" }, el("span", { class: "segment-pill bench-tab-pill", "aria-hidden": "true" }),
                    ...n.tabButtons);
    list.addEventListener("keydown", (event) => {
      const buttons = n.tabButtons, at = buttons.indexOf(document.activeElement);
      if (at < 0) return;
      const to = { ArrowLeft: at - 1, ArrowRight: at + 1, Home: 0, End: buttons.length - 1 }[event.key];
      if (to === undefined) return;
      event.preventDefault();
      const next = buttons[(to + buttons.length) % buttons.length];
      next.focus();
      chooseTab(s, next.dataset.tab);
    });
    return list;
  }

  function chooseTab(s, tab) {
    const n = s.nodes;
    if (!n || !n.tabs) return;
    if (tab !== "experiment" && n.tabAction) {                      // Figure and Errors: one stage, the lab's toggle off or on
      const want = tab === "errors";                                // against the state last asked for, not the last shown:
      if (want !== toggleWanted(n)) {                               // a double tap or a quick arrow run sends one toggle
        n.tabWant = want;
        NF.ask({ op: "action", key: n.tabKey });
      }
    }
    s.tab = tab;
    showTab(s);
  }

  // The errors toggle as the reader last asked for it while an answer is still to confirm it (n.tabWant), else as shown.
  function toggleWanted(n) {
    return n.tabWant !== undefined ? n.tabWant : n.tabAction.getAttribute("aria-pressed") === "true";
  }

  function showTab(s) {
    const n = s.nodes;
    if (!n || !n.tabs) return;
    const tab = s.tab;
    for (const button of n.tabButtons) {
      const on = button.dataset.tab === tab;
      button.setAttribute("aria-selected", String(on));
      button.tabIndex = on ? 0 : -1;
      if (on) {
        n.figurePanel.setAttribute("aria-labelledby", button.id);
        if (tab === "experiment") n.experiment.setAttribute("aria-labelledby", button.id);
      }
    }
    const away = tab === "experiment";
    n.figurePanel.hidden = away;
    n.experiment.hidden = !away;
    placeTab(s);
    if (!away) {
      settleBench(s);
      later(s);
    }
  }

  function placeTab(s) {                                            // the chosen tab's raised ground (no slide: a panel changes at once)
    const n = s.nodes;
    const button = n && n.tabButtons && n.tabButtons.find((b) => b.getAttribute("aria-selected") === "true");
    const ground = n && n.tabs && n.tabs.firstElementChild;
    if (!button || !ground || !button.offsetParent) return;
    ground.style.setProperty("--x", button.offsetLeft + TAB_INSET + "px");
    ground.style.setProperty("--y", button.offsetTop + TAB_INSET + "px");
    ground.style.setProperty("--w", button.offsetWidth - 2 * TAB_INSET + "px");
    ground.style.setProperty("--h", button.offsetHeight - 2 * TAB_INSET + "px");
  }

  // ---------------------------------------------------------------- the bench's readings in place
  // The desktop's aside: the rule lines and the block under the control PLACES names (the first scene's place first),
  // each scene's pill on its control's label line, or on its rule line in the group "Methods".
  function arrangeAside(s, lab) {
    const n = s.nodes, b = lab.bench, places = PLACES[s.labKey] || {}, scenes = offered(b);
    const visible = (key) => key === "rules" || lab.controls.some((c) => c.key === key && c.visible);
    const want = new Map([[n.rulesList, []]]);
    for (const parts of Object.values(n.controls)) {
      want.set(parts.pillSlot, []);
      want.set(parts.after, []);
    }
    const first = scenes[0] && scenes[0].place;
    const where = (first && (first === "rules" || n.controls[first]) ? first : "") || (places.rules || []).find(visible) || "";
    const slot = (key) => (key === "rules" ? n.rulesList : n.controls[key] ? n.controls[key].after : null);
    const rulesAt = slot(where);
    for (const rule of b.rules) {
      const scene = where === "rules" ? scenes.find((x) => x.place === "rules" && x.name === rule.name) : null;
      if (rulesAt) want.get(rulesAt).push(ruleLine(s, rule, scene || null));
    }
    for (const scene of scenes) {
      const parts = scene.place !== "rules" && n.controls[scene.place];
      if (parts && !want.get(parts.pillSlot).length) want.get(parts.pillSlot).push(pill(s, scene));
    }
    if (b.block) {
      const blockAt = slot(places.block) || rulesAt;
      if (blockAt) want.get(blockAt).push(blockNode(s, b.block));
    }
    for (const [node, children] of want) setChildren(node, children);
    n.rulesGroup.hidden = !want.get(n.rulesList).length;
    for (const parts of Object.values(n.controls)) parts.head.hidden = !parts.worded && parts.pillSlot.hidden;
  }

  function fillExperiment(s, lab) {
    const n = s.nodes, b = lab.bench, scenes = offered(b);
    setText(n.expQuestion, b.question);
    n.expQuestion.hidden = !b.question;
    setHTML(n.expNote, lab.note.text);
    n.expNote.hidden = !lab.note.text;
    const named = scenes.some((scene) => scene.place === "rules");
    const used = new Set();
    const lines = b.rules.map((rule, index) => {
      const scene = named ? scenes.find((x) => x.place === "rules" && x.name === rule.name) : index === 0 ? scenes[0] : null;
      if (scene) used.add(scene);
      return ruleLine(s, rule, scene || null);
    });
    const alone = scenes.filter((scene) => !used.has(scene)).slice(0, named ? 0 : 1);
    if (alone.length) lines.push(kept(s, "pills|" + alone.map((scene) => scene.key).join(), () =>
      el("div", { class: "rule-line pills-only" }, ...alone.map((scene) => pill(s, scene)))));
    setChildren(n.expRules, lines);
    setChildren(n.expBlock, b.block ? [blockNode(s, b.block)] : []);
    n.expLinks.hidden = !shown(n.expLinks);
    fillAbout(n.expAbout, lab, chapterLead(s));
  }

  // The two icons of a phone's bar (or of the layer's row): "How it works" (the first scene offered) and View code.
  function updatePlay(s, lab) {
    const n = s.nodes, scene = offered(lab.bench)[0];
    n.play.hidden = !scene;
    if (!scene) return;
    const named = sceneName(scene);
    setText(n.play.firstElementChild, named);
    tip(n.play, named);
  }

  function dockBar() {                                              // the chapter's icons in the bar's slot (app.js draws it)
    const s = surfaces.chapter, n = s.nodes;
    if (!state.shown || !n || !n.barTools || state.mode === "desktop") return;
    const slot = document.querySelector("#bar .bar-lab");
    if (!slot) return;
    for (const node of n.barTools) node.classList.add("bar-button");   // app.js's arrows go along the bar's buttons
    setChildren(slot, n.barTools);
    slot.hidden = false;
  }

  // A phone: a foot that would hold Restore alone takes its height from the figure. In a lesson with no next step (PLACES'
  // step) Restore is the first of the chips instead, and the foot goes.
  function placeRestore(s, lab) {
    const n = s.nodes, step = (PLACES[s.labKey] || {}).step;
    if (n.mode === "desktop" || !n.restore || !step) return;
    const home = lab.controls.some((c) => c.key === step && c.visible) ? n.foot : n.chips;
    if (n.restore.parentElement !== home) home.prepend(n.restore);
  }

  // ---------------------------------------------------------------- the patch after every answer
  function updateLab(s, lab, name) {
    const n = s.nodes;
    s.lab = lab;
    for (const c of lab.controls) updateControl(n.controls[c.key], c);
    for (const a of lab.actions) updateCommand(n.actions[a.key], a);
    if (n.restore) tip(n.restore, lab.restore.tip);
    if (n.questionText) {
      setText(n.questionText, lab.bench.question);
      n.questionText.hidden = !lab.bench.question;
      setHTML(n.note, lab.note.text);
      n.note.hidden = !lab.note.text;
    }
    const strip = JSON.stringify(lab.bench.strip);
    if (n.stripSaid !== strip) {
      n.stripSaid = strip;
      n.stripItems.replaceChildren(...lab.bench.strip.map(stripItem));
    }
    n.stripBox.hidden = !lab.bench.strip.length;
    if (n.rulesList) arrangeAside(s, lab);
    if (n.expQuestion) fillExperiment(s, lab);
    if (s.about) fillAbout(n.about, lab, chapterLead(s));
    placeRestore(s, lab);
    if (n.commands) n.commands.hidden = !shown(n.commands);
    if (n.chips) n.chips.hidden = !shown(n.chips);
    if (n.foot) n.foot.hidden = !shown(n.foot);
    if (n.dock && n.dock.classList.contains("page-controls")) n.dock.hidden = !shown(n.dock);
    const table = JSON.stringify(lab.table);
    if (n.tableSaid !== table) {
      n.tableSaid = table;
      n.table.replaceChildren(...(lab.table ? [tableNode(lab.table)] : []));
    }
    n.table.hidden = !lab.table;
    n.table.setAttribute("aria-label", plain(name));
    const alert = lab.alert;
    s.alert.hidden = !alert;
    if (alert) {
      setText(s.alert, alert.text);
      s.alert.dataset.kind = alert.warning ? "warning" : "info";
      if (alert.text !== s.alertSaid) NF.announce(alert.text);
    }
    s.alertSaid = alert ? alert.text : "";
    const canvas = s.canvas;
    if (lab.cursor) s.box.style.setProperty("cursor", lab.cursor);         // the canvas and the plots' boxes inherit it
    else s.box.style.removeProperty("cursor");
    s.box.classList.toggle("drags", !!lab.draggable);
    s.box.classList.toggle("holding", !!lab.holding);
    const phone = NF.phone();
    tip(canvas, phone ? "" : lab.tip);
    if (phone && lab.tip) canvas.setAttribute("aria-description", lab.tip);   // no tooltip on a phone, the words kept
    else if (phone) canvas.removeAttribute("aria-description");
    const label = [plain(name), plain(lab.lead)].filter(Boolean).join(". ");
    if (canvas.getAttribute("aria-label") !== label) canvas.setAttribute("aria-label", label);
    if (!s.meta) {                                                  // the first picture to come: its room kept meanwhile
      s.box.style.setProperty("height", (lab.layout.least || lab.layout.height) + "px");
    }
    if (n.play) updatePlay(s, lab);
    if (n.tabs) {
      if (n.tabAction && (n.tabWant === (n.tabAction.getAttribute("aria-pressed") === "true") || NF.settled())) {
        n.tabWant = undefined;                                      // confirmed, or nothing more to come: the lab's own state
      }
      if (n.tabAction && s.tab !== "experiment") s.tab = toggleWanted(n) ? "errors" : "figure";
      if (s.tab === "errors" && !n.tabAction) s.tab = "figure";
      showTab(s);
    }
    settleBench(s);
    placePlots(s);
  }

  // ---------------------------------------------------------------- the workbench's sizes and edges
  // The dock's most: DOCK_SHARE of the figure's panel, less while the stage would keep under STAGE_GOOD, never under
  // DOCK_FLOOR.
  function settleBench(s) {
    const n = s.nodes;
    if (!n || !n.figurePanel || !s.card || !s.card.isConnected || n.figurePanel.hidden) return;
    const room = n.figurePanel.clientHeight;
    if (!room) return;
    const fixed = n.stripBox.offsetHeight + n.foot.offsetHeight;   // a hidden part measures 0
    const most = Math.floor(Math.max(DOCK_FLOOR, Math.min(DOCK_SHARE * room, room - fixed - STAGE_GOOD)));
    const said = most + "px";
    if (s.card.style.getPropertyValue("--dock-most") !== said) s.card.style.setProperty("--dock-most", said);
    foldBench(s);
  }

  function foldBench(s) {
    const n = s.nodes;
    if (!n) return;
    fold(n.stage, false);
    fold(n.dock, false);
    fold(n.stripItems, true);
    placeTab(s);
  }

  function foldStrip(s) {
    if (s.nodes) fold(s.nodes.stripItems, true);
  }

  // A scroller with more beyond its edge says so: the class "more" fades that edge (lab.css).
  function fold(node, across) {
    if (!node || !node.isConnected) return;
    const more = across ? node.scrollLeft + node.clientWidth < node.scrollWidth - FADE_SLACK
                        : node.scrollTop + node.clientHeight < node.scrollHeight - FADE_SLACK;
    node.classList.toggle("more", more);
  }

  // The stage's and the dock's scroll, kept across a rebuild of the same lab (a language, another set of controls).
  function remember(s) {
    const n = s.nodes;
    return n && n.stage && n.stage.isConnected ? { stage: n.stage.scrollTop, dock: n.dock.scrollTop } : null;
  }

  function putBack(s, scroll) {
    const n = s.nodes;
    if (!scroll || !n || !n.stage) return;
    n.stage.scrollTop = scroll.stage;
    n.dock.scrollTop = scroll.dock;
    foldBench(s);
  }

  function focusKey() {
    const node = document.activeElement;
    const ours = node && (screen.contains(node) || layer.contains(node) || (node.closest && node.closest("#bar .bar-lab")));
    return ours && node.dataset && node.dataset.focus ? node.dataset.focus : "";
  }

  function refocus(s, key) {
    if (!key || !s.card) return;
    const again = s.card.querySelector(`[data-focus="${CSS.escape(key)}"]`) ||
                  (s.nodes && s.nodes.barTools ? s.nodes.barTools.find((node) => node.dataset.focus === key) : null);
    if (again && !again.hidden) again.focus({ preventScroll: true });
  }

  // A surface's lab: built when its structure changed (another lab, language, arrangement), then patched. The same lab
  // built again on the workbench keeps its stage's and its dock's scroll and its tab (s.kept: taken before its page was
  // replaced).
  function labIn(s, lab, name, key, mode, head) {
    if (s.labKey !== key) {                                         // another laboratory: its picture is still to come
      s.labKey = key;
      s.meta = null;
      s.painted = false;
      s.asked = "";
      s.kept = null;
      s.tab = "figure";
    }
    const signature = signatureOf(lab, [key, NF.view.language, mode]);
    if (signature !== s.signature) {
      const focused = focusKey();
      const scroll = s.kept || remember(s);
      s.kept = null;
      buildLab(s, lab, mode, head);
      s.signature = signature;
      updateLab(s, lab, name);
      if (mode === "bench") putBack(s, scroll);
      if (s === surfaces.chapter) dockBar();
      refocus(s, focused);
    } else {
      updateLab(s, lab, name);
    }
    watch(s, s.box);
  }

  // ---------------------------------------------------------------- the code panel's place
  // A desktop: beside the figure from geometry.code.beside_from px of window, else under it (a third of the room); a
  // phone: a sheet over the page (code.js).
  function codeMode() {
    if (NF.phone()) return "sheet";
    return window.innerWidth >= NF.geometry.code.beside_from ? "beside" : "below";
  }

  function placeCode(s, code) {
    if (!s.split) return;
    const g = NF.geometry.code;
    const mode = codeMode();
    const open = !!(code && code.open);
    s.split.dataset.code = open ? mode : "";
    s.split.style.setProperty("--code-width", g.width + "px");
    if (mode === "below") {
      const room = s.split.clientHeight || window.innerHeight;
      s.split.style.setProperty("--code-height", Math.min(g.below_most, Math.max(g.below_least, Math.floor(room / 3))) + "px");
    }
    NF.code.render(s.code, code, { mode, behind: s.root });
    s.codeMode = open ? mode : "";
  }

  // ---------------------------------------------------------------- the chapter's page
  function chapterPage(view, mode) {
    const ch = view.chapter;
    const s = surfaces.chapter;
    const bench = mode === "bench";
    const key = [ch.number, view.language, mode].join("|");
    screen.classList.toggle("bench", bench);
    screen.dataset.mode = mode;
    document.body.classList.toggle("lab-benched", bench);
    if (state.header !== key) {
      const before = state.header.split("|");
      const another = before[0] !== String(ch.number);
      state.header = key;
      if (another && screen.parentElement) screen.parentElement.scrollTop = 0;   // another chapter: from its top
      s.kept = !another && before[2] === "bench" ? remember(s) : null;        // the same chapter again: where it was
      forget(s);
      const n = state.page = { focus: another };
      n.overline = el("p", { class: "lab-overline" });
      n.title = el("h1", { class: "lab-heading" + (mode !== "desktop" ? " visually-hidden" : ""), tabindex: "-1" });   // a phone's bar says it
      s.code = el("aside", { class: "code-panel", hidden: true });
      if (mode === "desktop") {                                     // the bench fills the screen: buildLab makes its split
        s.card = s.root = el("div", { class: "desk" });
        s.split = null;
        n.head = { overline: n.overline, title: n.title };
        screen.replaceChildren(s.root);
      } else if (bench) {                                           // the workbench: the bar says the chapter (its title read)
        s.card = s.root = el("div", { class: "lab-bench" });
        s.split = el("div", { class: "lab-split bench-split" }, s.root, s.code);
        n.head = { row: n.title };
        screen.replaceChildren(s.split);
      } else {                                                      // the scrolling page: its title (read), then the lab
        s.card = el("div", { class: "lab-card page-card" });
        s.root = el("div", { class: "lab-page" }, el("div", { class: "lab-column" }, n.title, s.card));
        s.split = el("div", { class: "lab-split" }, s.root, s.code);
        n.head = null;
        screen.replaceChildren(s.split);
      }
      s.signature = "";
      watch(s, s.root);
    }
    const n = state.page;
    setText(n.overline, ch.overline);
    setText(n.title, ch.title);
    labIn(s, ch.lab, ch.lab_title || ch.title, ch.lab_key, mode, n.head);
    placeCode(s, view.code);
    dockBar();
    // Another chapter: its title takes the focus, so that a screen reader hears where it is (a phone always; a desktop
    // only when the focus was lost with the screen it was on: a press in the bar keeps the bar's arrows).
    if (n.focus) {
      n.focus = false;
      const at = document.activeElement;
      const lost = !at || at === document.body || !at.isConnected || !at.getClientRects().length;   // gone, or hidden with its screen
      if (!view.apart && (mode !== "desktop" || lost)) n.title.focus({ preventScroll: true });
    }
  }

  // ---------------------------------------------------------------- the layer apart
  // The same bench in a full-screen layer: on a desktop under a head of its own (the overline and the heading, Close);
  // on a phone under a row like the bar (Close, the heading, "How it works", View code).
  function apartPage(view, mode) {
    const a = view.apart;
    const s = surfaces.apart;
    const bench = mode === "bench", desk = mode === "desktop";
    const opening = !state.apartOpen;
    if (opening) {
      if (NF.scene) NF.scene.close(true);                           // a scene opened while the layer was on its way: closed
      state.apartOpen = true;                                       // first, so the layer is the top one and never inert
      state.apartOpener = state.opener && state.opener.isConnected ? state.opener : document.activeElement;
      layer.hidden = false;
      app.inert = true;
      document.body.classList.add("lab-apart-open");
    }
    layer.classList.toggle("bench", bench);
    layer.dataset.mode = mode;
    if (!state.apartLayer) state.apartLayer = { close: () => closeApart() };
    if (!NF.layers.includes(state.apartLayer)) NF.layers.push(state.apartLayer);
    const key = [a.key, view.language, mode].join("|");
    if (state.apartKey !== key) {
      const before = state.apartKey.split("|");
      state.apartKey = key;
      s.kept = before[0] === a.key && before[2] === "bench" ? remember(s) : null;
      forget(s);
      const n = state.apartNodes = {};
      n.overline = el("p", { class: "lab-overline" });
      n.heading = el("h1", { class: "lab-heading" + (desk ? "" : " bench-name"), id: "apart-heading", tabindex: "-1" });
      n.close = el("button", { class: desk ? "apart-close" : "bench-icon apart-close", type: "button", dataset: { focus: "apart-close" },
                               on: { click: () => closeApart() } },
                   desk ? el("span", { class: "apart-close-mark", "aria-hidden": "true" }, "✕") : NF.icon("back"),
                   el("span", { class: "apart-close-label" + (desk ? "" : " visually-hidden") }));
      s.code = el("aside", { class: "code-panel", hidden: true });
      if (desk) {
        s.card = s.root = el("div", { class: "desk apart-desk" });
        s.split = null;
        n.head = null;
        layer.replaceChildren(el("div", { class: "apart-head" }, el("div", { class: "apart-titles" }, n.overline, n.heading), n.close), s.root);
      } else {
        const tools = el("div", { class: "bench-tools" });
        const row = el("div", { class: "bench-row" }, n.close, n.heading, tools);
        if (bench) {
          s.card = s.root = el("div", { class: "lab-bench apart-bench" });
          n.head = { row, tools };
          s.split = el("div", { class: "lab-split apart-split bench-split" }, s.root, s.code);
          layer.replaceChildren(s.split);
        } else {
          s.card = el("div", { class: "lab-card page-card" });
          s.root = el("div", { class: "lab-page apart-page" }, el("div", { class: "lab-column apart-column" }, s.card));
          n.head = { tools };
          s.split = el("div", { class: "lab-split apart-split" }, s.root, s.code);
          layer.replaceChildren(row, s.split);
        }
      }
      s.signature = "";
      layer.setAttribute("aria-labelledby", "apart-heading");
      watch(s, s.root);
    }
    const n = state.apartNodes;
    setText(n.overline, a.overline);
    setText(n.heading, a.heading);
    setText(n.close.lastElementChild, a.close.label);
    tip(n.close, a.close.tip);
    layer.setAttribute("aria-label", a.title);
    labIn(s, a.lab, a.heading, a.lab_key, mode, n.head);
    placeCode(s, a.code);
    if (opening) {
      layer.scrollTop = 0;                                          // a phone's layer scrolls itself: from its top, every time
      s.root.scrollTop = 0;
      n.heading.focus({ preventScroll: true });
    }
  }

  // Close the layer apart: the chapter's figure is measured for the answer, which draws it again.
  function closeApart() {
    if (!state.apartOpen || state.closing) return;
    state.closing = true;
    const size = measure(surfaces.chapter);
    NF.ask(size ? { op: "apart_close", size } : { op: "apart_close" });
  }

  function apartGone() {
    state.closing = false;
    if (!state.apartOpen) return;
    state.apartOpen = false;
    const s = surfaces.apart;
    forget(s);
    clearTimeout(s.timer);
    clearTimeout(s.fitTimer);
    s.timer = 0;
    s.nodes = null;
    s.signature = "";
    s.labKey = "";
    s.meta = null;
    s.painted = false;
    state.apartKey = "";
    state.apartNodes = null;
    const at = NF.layers.indexOf(state.apartLayer);
    if (at >= 0) NF.layers.splice(at, 1);
    layer.hidden = true;
    layer.classList.remove("bench");
    layer.replaceChildren();
    app.inert = false;
    document.body.classList.remove("lab-apart-open");
    const back = state.apartOpener;
    state.apartOpener = null;
    if (back && back.isConnected && !back.hidden) back.focus({ preventScroll: true });
    else if (surfaces.chapter.canvas.isConnected) surfaces.chapter.canvas.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- the screen
  function show(view, picture) {
    if (!view || !view.chapter) return;
    state.view = view;
    const mode = arrangement();
    state.mode = mode;
    state.shown = true;
    screen.hidden = false;
    chapterPage(view, mode);
    if (view.apart) apartPage(view, mode);
    else apartGone();
    const meta = (picture && picture.meta) || {};
    if (meta.surface && surfaces[meta.surface] && surfaces[meta.surface].nodes) paint(surfaces[meta.surface], meta, picture.pixels);
    schedule(surfaces.chapter, view.chapter.lab);
    schedule(surfaces.apart, view.apart && view.apart.lab);
    settle();
  }

  // After an answer or a resize, the layout as it now is (measuring it lays it out): the pills on their segments, the
  // figure on whole device pixels, and a new picture asked when the box is not the one the picture was drawn for.
  function settle() {
    if (!state.shown) return;
    dockBar();
    for (const s of Object.values(surfaces)) {
      placePills(s);
      placePlots(s);
      placeAbout(s);
      foldStrip(s);
    }
    const s = topSurface();
    if (s) {
      align(s);
      fit(s);
    }
  }

  function hide() {
    state.shown = false;
    state.header = "";                                              // the page is built again (from its top) on return
    screen.hidden = true;
    screen.classList.remove("bench");
    document.body.classList.remove("lab-benched");
    apartGone();
    forget(surfaces.chapter);                                       // its code panel too (Alt+Home over a phone's sheet)
    surfaces.chapter.nodes = null;
    for (const s of Object.values(surfaces)) {
      closeAbout(s, true);
      clearTimeout(s.timer);
      s.timer = 0;
      s.meta = null;
      s.painted = false;
      s.asked = "";
      s.labKey = "";
    }
  }

  NF.screens.chapter = { show, hide };

  NF.onLayout(() => {
    if (!state.shown || !state.view) return;
    if (arrangement() !== state.mode) {                             // turned into another arrangement: built again
      show(state.view, { pixels: null, meta: {} });
      return;
    }
    placeCode(surfaces.chapter, state.view.code);
    if (state.apartOpen && state.view.apart) placeCode(surfaces.apart, state.view.apart.code);
    settle();
  });
})();
