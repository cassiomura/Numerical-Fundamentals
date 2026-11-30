/*
 * Numerical Fundamentals, the web version: the CHAPTER screen, its LABORATORY and the LAYER APART
 * (window.NF.screens.chapter), the page's side of gui/page_views.OverviewView (the chapter's page), gui/lab_views.LabView
 * (a laboratory at work), gui/lab_window.LabWindow (a laboratory apart: here a full-screen layer) and
 * gui/main_window.arrange_panel (the code panel beside or under the page; its body is code.js's NF.code). Nothing is
 * computed here: every number, word and picture comes in the bridge's view (web/README.md, "The view"); this file only
 * places them, paints the figure and sends what the reader does.
 *
 * Structure. Two SURFACES, each a laboratory with its own figure: "chapter" (in section#chapter) and "apart" (in
 * div#apart). A surface keeps one <canvas> for its whole life (moved into each new tree), so that the picture survives
 * a rebuild. The chapter screen on a desktop is a fixed-height split under the bar: the page (a scroll container: the
 * column of OverviewView, at most geometry.page.overview_column wide, its overline, title, lead and the lab card) and
 * the code panel beside it (geometry.code.width px from a window geometry.code.beside_from px wide) or under it
 * (below_least..below_most px, a third of the room). The lab card follows `layout` as LabView does (README, "How
 * LabView places a lab"): the controls in a flowing row, the commands by their place, the figure, the strip (metrics,
 * the lamp, "Measures"), the table and the caption. The figure fills the room the first screen leaves (the window's
 * fit_first_screen), never less than the lab's least height (then the page scrolls).
 *
 * The incremental update. show() is called after every answer (a pointer move that changed the picture included): the
 * page header is built once per (chapter, language, arrangement), the lab card once per signature of its structure
 * (the controls, the commands, the layout's fixed flags, the language), and then only patched: values, visibility,
 * enabled states, labels, the metrics and the table (rebuilt only when their content changed), the picture. A rebuild
 * puts the keyboard's focus back on the element with the same data-focus key. NF.size measures the topmost surface's
 * figure box; after each answer (and on every resize, ResizeObserver) the box is measured again and a "render" is asked
 * only when the picture on screen was drawn for another size.
 *
 * The figure. A canvas of meta.pixel_width x meta.pixel_height device pixels shown at their CSS size and moved by the
 * fraction of a device pixel its box starts at (crisp, never resampled), painted with putImageData. Pointer: move,
 * press, release, leave in CSS pixels of the figure as drawn ("pointer" moves replace each other; a press and a release
 * never do), the pointer captured on a press, touch: true for fingers and pens (whose moves count only while pressed).
 * Keys: the figure is focusable; the four arrows send "key". Frames: an answer with lab.playing waits its ms and asks
 * frame {token} (one timer per surface, the newest answer replacing it).
 *
 * Three arrangements (arrangement()): "desktop", and two on a phone (body[data-layout="phone"]): the WORKBENCH ("bench")
 * in portrait from BENCH_FROM px of height, and the scrolling page ("phone") in landscape or on a shorter screen.
 *
 * The workbench: one screen that never scrolls as a page (the lab card is the bench, .lab-bench, filling the room under
 * the bar, or the layer apart's whole screen), top to bottom: the ROW (44 px: the chapter's or the layer's name on one
 * line, then 44 px icon buttons: Restore, "i", View code, and the layer's Close); the STAGE (the figure at the screen's
 * width, drawn at the lab's least height for it, and the table under it, scrolling inside itself, its lower edge fading
 * while more lies below); the STRIP (the metrics on one line that scrolls sideways, its right edge fading); the DOCK
 * (every control and every command but the main ones: the choices, the sliders, the check boxes, the chips, the four
 * arrows; its own content's height, at most DOCK_SHARE of the bench and never so tall that the stage keeps less than
 * STAGE_GOOD (on a small phone the dock gives way first), but never less than DOCK_FLOOR: settleBench); the FOOT (the
 * "primary" commands, filled, side by side).
 * "i" opens a sheet over the bench's lower part (a modal dialog: the rest and the bar inert, NF.layers, Esc and Back
 * close it, so does a press outside; the focus goes in and comes back to "i") holding what is read, not operated: the
 * lab's lead, the note of the state, the caption ("Measures"); a dot on "i" (and its name) says the note changed since
 * the sheet was last open. Neither a control nor a command moves the stage's scroll (the reader keeps the part of the
 * figure looked at); a rebuild (a language) keeps the stage's and the dock's scroll.
 *
 * The scrolling page (a phone in landscape, or a short one): a page that scrolls with the document, as the window's own
 * page does, built in the order it is seen (the DOM's order is the focus's): the chapter's title alone (no overline, no
 * lead paragraph, no lab title); the segmented controls (what the figure shows); the lab's lead sentence; the figure
 * at the screen's full width, drawn at that width, its height the lab's least for it (size.height null); the primary
 * commands full width under it; the sliders (label | track | value) and check boxes; the metrics in two columns; the
 * other commands as one wrapping row of chips (with, for a lab that drags, four buttons that send the arrows: touch's
 * alternative to a drag); the lamp and "Measures"; the caption; the table scrolling sideways in its own box. The
 * finger (both phone arrangements): the figure
 * scrolls the page (pan-y) and a tap still reaches the lab; only over its PLOTS (meta.plots, grown by PLOT_GROW, never
 * within EDGE_LANE of the screen's right edge) a lab that drags keeps the finger (transparent boxes, touch-action:
 * none). The code panel is a full-screen sheet (code.js), the layer apart a full-screen page of its own whose header
 * (and its close button) stays on top while it scrolls.
 *
 * The keyboard. Segmented controls are radio groups with one tab stop (NF.rove; the arrows move and choose, app.js);
 * sliders are native ranges; every command is a button (a disabled one is aria-disabled, its tooltip still readable);
 * the lamp shows the note on Enter or a click (a small note that Esc closes, through NF.layers); the figure answers
 * the arrows. The layer apart takes the focus on its heading, makes the page under it inert, closes by its button or
 * Esc (NF.layers), and gives the focus back to the command that opened it.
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
  const KEYS = { ArrowLeft: "left", ArrowRight: "right", ArrowUp: "up", ArrowDown: "down" };
  // The workbench (web/README.md, "The phone's workbench"): a phone in portrait at least BENCH_FROM px tall; the dock
  // takes its content's height, at most DOCK_SHARE of the bench, and gives way while the stage keeps under STAGE_GOOD
  // px, but never under DOCK_FLOOR (two rows); FADE_SLACK px of more beyond an edge before it fades.
  const BENCH_FROM = 560, DOCK_SHARE = 0.38, STAGE_GOOD = 340, DOCK_FLOOR = 96, FADE_SLACK = 2;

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
                painted: false, timer: 0, fitTimer: 0, asked: "", caption: false, down: false, root: null, column: null,
                card: null, code: null, codeMode: "", split: null, note: null, noteAway: null, alertSaid: "",
                info: null, infoAway: null, infoBehind: [], infoBar: false, noteSeen: "", kept: null };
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

  // A surface's page built again: its old page is no longer watched, and its old code panel and "i" sheet are closed (a
  // phone's sheet gives back the bar and the page it made inert), so that nothing of the tree replaced stays alive.
  function forget(s) {
    closeInfo(s, true);
    if (s.root && observed.delete(s.root)) observer.unobserve(s.root);
    if (s.code) NF.code.render(s.code, null);
    s.root = s.code = null;
  }

  function topSurface() {
    if (!state.shown) return null;
    if (state.apartOpen && surfaces.apart.nodes) return surfaces.apart;
    return surfaces.chapter.nodes ? surfaces.chapter : null;
  }

  // ---------------------------------------------------------------- the figure's box
  // The box the topmost figure may take: its width; its height the room the first screen leaves after everything
  // else on the page (a desktop), or null (a phone: the lab's least height for that width).
  function measure(s) {
    if (!s || !s.nodes || !s.box.isConnected) return null;
    const width = s.box.clientWidth;
    if (!width) return null;
    const ratio = window.devicePixelRatio || 1;
    if (NF.phone()) return { width: Math.floor(width), height: null, ratio };
    const others = s.column.offsetHeight - s.nodes.figRow.offsetHeight;   // the column's margins (its padding) included
    const room = s.root.clientHeight - others;
    // The width the box will have once the figure takes its height: with the page's scroll bar if the lab's least
    // height does not fit the room, else without it (a scroll bar that only comes and goes between two answers would
    // ask for a third picture).
    const least = s.meta && s.meta.least ? s.meta.least : s.lab.layout.least || s.lab.layout.height;
    s.root.style.setProperty("overflow-y", room < least ? "scroll" : "hidden");
    const settled = s.box.clientWidth;
    s.root.style.removeProperty("overflow-y");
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
  // choices is a radio group (one tab stop, NF.rove); a slider's shortcuts are plain buttons, pressed when the value is
  // theirs (no pill while the value is another).
  function segmented(names, radio, label, focus, choose) {
    const pill = el("span", { class: "segment-pill", "aria-hidden": "true", hidden: true });
    const node = el("div", { class: "segmented" + (radio ? "" : " shortcuts"), role: radio ? "radiogroup" : "group",
                             "aria-label": label || null }, pill);
    const group = { node, pill, buttons: [], radio, at: "", chosen: -1 };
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

  function check(group, index) {
    group.buttons.forEach((button, i) => {
      const on = i === index;
      button.setAttribute(group.radio ? "aria-checked" : "aria-pressed", String(on));
      button.classList.toggle("checked", on);
    });
    if (group.radio) NF.rove(group.node);
    placePill(group);
  }

  function placePill(group) {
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
  function control(c, phone) {
    const kinds = { check: "lab-check-control", buttons: "lab-buttons", slider: "lab-slider-control" };
    const group = el("div", { class: "lab-control " + (kinds[c.kind] || "") + (c.alone ? " alone" : "") + (c.below ? " below" : "") });
    const parts = { group, kind: c.kind, key: c.key };
    if (c.kind === "check") {
      parts.input = el("input", { type: "checkbox", class: "lab-check-box", dataset: { focus: "c:" + c.key },
                                  on: { change: (event) => NF.ask({ op: "control", key: c.key, value: event.target.checked }) } });
      group.append(el("label", { class: "lab-check" }, parts.input, el("span", { class: "lab-check-text" }, c.label)));
    } else if (c.kind === "buttons") {
      if (c.label) group.append(el("span", { class: "lab-control-label" }, c.label));
      parts.segments = segmented(c.names, true, c.label || c.tip, "c:" + c.key,
                                 (index) => NF.ask({ op: "control", key: c.key, value: index }));
      group.append(parts.segments.node);
    } else {
      sliderParts(c, parts, phone);
    }
    return parts;
  }

  // A slider: its label, the shortcut buttons and a 64 px quiet slider (a `quiet` one), or the slider at its least width
  // between its two `ends`; then the value it shows. The native range runs over the values' indexes. On a phone one row,
  // label | track | value (a quiet one's shortcuts and track share the middle), its `ends` in small words under the track.
  function sliderParts(c, parts, phone) {
    const group = parts.group;
    group.classList.toggle("quiet", !!c.quiet);
    group.append(el("span", { class: c.below ? "lab-scrub-label" : "lab-control-label" }, c.label));
    if (c.quiet) {
      parts.shortcuts = segmented(c.shortcuts.map((shortcut) => shortcut.text), false, c.label, "p:" + c.key,
                                  (index) => NF.ask({ op: "pick", key: c.key, index }));
      group.append(parts.shortcuts.node);
    }
    parts.input = el("input", { class: "lab-range" + (c.quiet ? " quiet" : c.below ? " scrub" : ""), type: "range", min: "0",
                                max: String(c.top), step: "1", value: String(c.index), "aria-label": c.label,
                                dataset: { focus: "c:" + c.key } });
    if (!c.quiet) parts.input.style.setProperty("--slider-width", c.width + "px");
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
    const ends = c.ends && c.ends.length === 2 && !c.quiet;
    if (phone) {
      if (parts.shortcuts) group.append(el("div", { class: "lab-quiet-track" }, parts.shortcuts.node, parts.input), parts.value);
      else group.append(parts.input, parts.value);
      if (ends) {
        group.append(el("div", { class: "lab-control-ends" },
                        el("span", { class: "lab-control-end" }, c.ends[0]), el("span", { class: "lab-control-end" }, c.ends[1])));
      }
    } else if (ends) {
      group.append(el("span", { class: "lab-control-end" }, c.ends[0]), parts.input,
                   el("span", { class: "lab-control-end" }, c.ends[1]), parts.value);
    } else {
      group.append(parts.input, parts.value);
    }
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
  // A command: a button with its label; with `mark`, the workbench's 44 px icon button (its label read, not shown).
  function command(a, mark) {
    const label = el("span", { class: "lab-command-label" + (mark ? " visually-hidden" : "") });
    const button = el("button", { class: mark ? "bench-icon bench-" + a.style : "lab-command lab-" + a.style, type: "button",
                                  dataset: { focus: "a:" + a.key, style: a.style },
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
                          label, mark ? NF.icon(mark) : null);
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

  function restoreButton(restore, bench) {
    if (bench) {                                                    // the workbench's row: the icon, its label read
      return el("button", { class: "bench-icon bench-restore", type: "button", dataset: { focus: "restore" },
                            on: { click: () => NF.ask({ op: "restore" }) } },
                el("span", { class: "lab-command-label visually-hidden" }, restore.label), NF.icon("reset"));
    }
    const button = el("button", { class: "lab-command lab-quiet lab-restore", type: "button", dataset: { focus: "restore" },
                                  on: { click: () => NF.ask({ op: "restore" }) } },
                          NF.icon("reset"), el("span", { class: "lab-command-label" }, restore.label));
    return button;
  }

  // ---------------------------------------------------------------- the lamp: the note of the state, on demand
  function lampButton(s) {
    const button = el("button", { class: "lab-lamp", type: "button", "aria-expanded": "false", dataset: { focus: "lamp" },
                                  "aria-controls": "lab-note-" + s.name,
                                  on: { click: () => (s.note ? closeNote(s) : openNote(s)) } }, NF.icon("idea"));
    return button;
  }

  // A phone's note opens in the page's flow, above its lamp: the page moves by the note's height so that the lamp stays
  // under the finger (and back when it closes).
  function keepLamp(s, change) {
    const lamp = s.nodes && s.nodes.lamp;
    if (!NF.phone() || !lamp || !lamp.isConnected) {
      change();
      return;
    }
    const before = lamp.getBoundingClientRect().top;
    change();
    const moved = lamp.getBoundingClientRect().top - before;
    for (let node = lamp.parentElement; node && moved; node = node.parentElement) {
      const overflow = getComputedStyle(node).overflowY;
      if ((overflow === "auto" || overflow === "scroll") && node.scrollHeight > node.clientHeight) {
        node.scrollTop += moved;
        return;
      }
    }
  }

  function openNote(s) {
    const n = s.nodes;
    if (!n || !s.lab || !s.lab.note.text) return;
    keepLamp(s, () => { n.notePop.hidden = false; });
    n.lamp.setAttribute("aria-expanded", "true");
    s.note = { close: () => closeNote(s) };
    NF.layers.push(s.note);
    const away = (event) => {
      if (!n.notePop.contains(event.target) && !n.lamp.contains(event.target)) closeNote(s);
    };
    s.noteAway = away;
    document.addEventListener("pointerdown", away, true);
  }

  function closeNote(s) {
    if (!s.note) return;
    const at = NF.layers.indexOf(s.note);                           // Esc took it off already, or it is still there
    if (at >= 0) NF.layers.splice(at, 1);
    s.note = null;
    document.removeEventListener("pointerdown", s.noteAway, true);
    if (s.nodes) {
      keepLamp(s, () => { s.nodes.notePop.hidden = true; });
      s.nodes.lamp.setAttribute("aria-expanded", "false");
    }
  }

  // ---------------------------------------------------------------- the strip's parts
  function metric(m) {
    const title = el("div", { class: "metric-title" });
    if (m.color) {
      const dot = el("span", { class: "metric-dot", "aria-hidden": "true" }, "●");
      dot.style.setProperty("color", m.color);
      title.append(dot);
    }
    const name = el("span", { class: "metric-name" });
    setHTML(name, m.title);
    title.append(name);
    const value = el("div", { class: "metric-value", dataset: { kind: m.kind || "plain" } });
    setHTML(value, m.value);
    const node = el("div", { class: "lab-metric" }, title, value);
    if (m.detail) {
      const detail = el("div", { class: "metric-detail", dataset: { kind: m.detail_kind || "plain" } });
      setHTML(detail, m.detail);
      node.append(detail);
    }
    if (m.tip) tip(node, m.tip);
    return node;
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

  // ---------------------------------------------------------------- the lab card: built once, then patched
  function signatureOf(lab, extra) {
    const L = lab.layout;
    return JSON.stringify([extra, L.commands_below, L.tools_row, L.table_beside, L.tools_inside, L.extras_inside, L.tools_wrap,
      lab.controls.map((c) => [c.key, c.kind, c.label, c.names, c.ends, c.quiet, c.width, c.alone, c.below,
                               c.shortcuts && c.shortcuts.map((shortcut) => shortcut.text)]),
      lab.actions.map((a) => [a.key, a.style, a.place, a.toggle]), lab.restore.shown, lab.restore.label,
      lab.note.label, lab.caption.label]);
  }

  function buildLab(s, lab, title, mode, head) {
    const L = lab.layout;
    const bench = mode === "bench", phone = mode !== "desktop";
    closeNote(s);
    closeInfo(s, true);
    const n = s.nodes = { controls: {}, actions: {}, groups: [], metricsSaid: null, tableSaid: null };
    const tops = [], tools = [], links = [];
    for (const a of lab.actions) {
      const button = bench && a.style === "link" ? command(a, "book") : command(a);   // the workbench: View code in the row
      n.actions[a.key] = button;
      (bench && a.style === "link" ? links : a.place === "top" ? tops : tools).push(button);
    }
    if (lab.restore.shown) n.restore = restoreButton(lab.restore, bench);
    if (lab.restore.shown && !bench) tools.push(n.restore);
    const row = [], below = [], choices = [], settings = [];
    for (const c of lab.controls) {
      const parts = control(c, phone);
      n.controls[c.key] = parts;
      if (parts.segments) n.groups.push(parts.segments);
      if (parts.shortcuts) n.groups.push(parts.shortcuts);
      (c.below ? below : row).push(parts.group);
      (c.kind === "buttons" ? choices : settings).push(parts.group);
    }
    n.controlsRow = el("div", { class: "lab-controls" }, ...(phone ? choices : row));
    n.lead = el("div", { class: "lab-lead", hidden: true });
    n.figRow = el("div", { class: "lab-figure-row" }, s.box);
    n.metrics = el("div", { class: "lab-metrics" });
    n.lamp = lampButton(s);
    n.notePop = el("div", { class: "lab-note", id: "lab-note-" + s.name, role: "note", hidden: true });
    n.measures = el("button", { class: "lab-command lab-quiet lab-measures", type: "button", "aria-pressed": "false",
                                dataset: { focus: "measures" },
                                on: { click: () => {
                                  s.caption = !s.caption;
                                  showCaption(s);
                                  if (s.caption && NF.phone()) {           // it opens under the fold: brought into view
                                    n.caption.scrollIntoView({ block: "nearest", behavior: NF.reducedMotion() ? "auto" : "smooth" });
                                  }
                                } } },
                    el("span", { class: "lab-command-label" }, lab.caption.label));
    n.lamp.setAttribute("aria-label", lab.note.label);
    n.caption = el("div", { class: "lab-caption", hidden: true });
    n.table = el("div", { class: "lab-table", hidden: true, tabindex: "0", role: "region" });
    const end = n.end = el("div", { class: "lab-strip-end" }, n.lamp, n.notePop, n.measures);   // the note right after its lamp
    n.title = title ? el("h2", { class: "lab-title" }, title) : null;
    const parts = [];
    if (bench) {
      benchParts(s, lab, head, [...tops, ...tools], choices, settings, links);
      return;
    }
    if (phone) {
      // The reading order (lab.js's header): what the figure shows, why, the figure, its commands, its settings, the
      // numbers, the rest. No lab title: the chapter's title above says it.
      const all = [...tops, ...tools];
      const primaries = all.filter((button) => button.dataset.style === "primary");
      const others = all.filter((button) => button.dataset.style !== "primary");
      if (lab.draggable) others.push(nudgeGroup());
      n.rows = [n.controlsRow];
      parts.push(n.controlsRow, n.lead, n.figRow);
      if (primaries.length) parts.push(n.primaries = el("div", { class: "lab-primaries" }, ...primaries));
      if (settings.length) parts.push(n.settings = el("div", { class: "lab-controls lab-settings" }, ...settings));
      n.strip = el("div", { class: "lab-strip" }, n.metrics);
      parts.push(n.strip);
      if (others.length) parts.push(n.tools = el("div", { class: "lab-tools wrap" }, ...others));
      parts.push(end, n.caption, n.table);
      n.rows.push(n.primaries, n.settings, end);
    } else if (L.commands_below) {
      const extras = el("div", { class: "lab-extras" }, ...tops);
      n.tools = el("div", { class: "lab-tools" }, ...tools);
      if (n.title) parts.push(el("div", { class: "lab-title-row beside" }, n.title, L.extras_inside ? null : extras));
      parts.push(L.extras_inside ? el("div", { class: "lab-top" }, n.controlsRow, extras) : n.controlsRow);
      parts.push(n.lead, n.figRow);
      const strip = el("div", { class: "lab-strip" }, n.metrics);
      if (below.length) parts.push(el("div", { class: "lab-moving" }, n.tools, ...below));
      else strip.append(n.tools);
      strip.append(end);
      parts.push(strip, n.caption);
    } else {
      n.tools = el("div", { class: "lab-tools" + (L.tools_wrap ? " wrap" : "") }, ...tools);
      if (n.title) parts.push(el("div", { class: "lab-title-row top" }, n.title, L.tools_inside ? null : n.tools));
      if (L.tools_inside && L.tools_row) parts.push(el("div", { class: "lab-tools-row" }, n.tools));
      n.controlsRow.append(n.lead);
      if (L.tools_inside && !L.tools_row) {
        n.tools.classList.add("pushed");
        n.controlsRow.append(n.tools);
      }
      parts.push(n.controlsRow);
      if (L.table_beside) {
        n.table.classList.add("beside");
        n.figRow.append(n.table);
        n.figRow.classList.add("with-table");
      }
      parts.push(n.figRow);
      if (below.length) parts.push(el("div", { class: "lab-moving" }, ...below));
      parts.push(el("div", { class: "lab-strip" }, n.metrics, end));
      if (!L.table_beside) parts.push(n.table);
      parts.push(n.caption);
    }
    s.card.replaceChildren(...parts);
    s.card.classList.toggle("commands-below", !!L.commands_below);
  }

  // ---------------------------------------------------------------- the workbench (a phone in portrait)
  // The bench is s.card itself: the row, the stage, the strip, the dock, the foot and the "i" sheet over them.
  // head: {name: the chapter's h1 or the layer's heading, close: the layer's close button or null}.
  function benchParts(s, lab, head, commands, choices, settings, links) {
    const n = s.nodes, texts = NF.texts || {};
    const primaries = commands.filter((button) => button.dataset.style === "primary");
    const chips = commands.filter((button) => button.dataset.style !== "primary");
    if (lab.draggable) chips.push(nudgeGroup());
    n.info = el("button", { class: "bench-icon bench-info", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false",
                            "aria-controls": "lab-info-" + s.name, dataset: { focus: "info" },
                            on: { click: () => (s.info ? closeInfo(s) : openInfo(s)) } },
                    el("span", { class: "bench-info-glyph", "aria-hidden": "true" }, "i"),
                    el("span", { class: "bench-info-mark", "aria-hidden": "true" }),
                    el("span", { class: "visually-hidden" }, texts.info || ""),
                    n.infoNew = el("span", { class: "visually-hidden", hidden: true }, ", " + (texts.info_new || "")));
    tip(n.info, texts.info);
    n.info.removeAttribute("aria-description");                    // the tooltip's words are its name already
    const buttons = [n.restore, n.info, ...links, head.close].filter(Boolean);
    n.row = el("div", { class: "bench-row" }, head.name, el("div", { class: "bench-tools" }, ...buttons));
    n.stage = el("div", { class: "bench-stage" }, n.figRow, n.table);
    n.strip = el("div", { class: "bench-strip", role: "group", "aria-label": texts.metrics || null }, n.metrics);
    n.metrics.tabIndex = 0;                                          // a line that scrolls sideways: the keyboard's too
    n.chips = el("div", { class: "lab-tools wrap bench-chips" }, ...chips);
    n.dock = el("div", { class: "bench-dock", role: "group", "aria-label": texts.controls || null },
                ...choices, ...settings, n.chips);
    n.foot = el("div", { class: "bench-foot" }, ...primaries);
    n.sheet = infoSheet(s, lab, texts);
    n.stage.addEventListener("scroll", () => fold(n.stage, false), { passive: true });
    n.dock.addEventListener("scroll", () => fold(n.dock, false), { passive: true });
    n.metrics.addEventListener("scroll", () => fold(n.metrics, true), { passive: true });
    s.card.replaceChildren(n.row, n.stage, n.strip, n.dock, n.foot, n.sheet);
  }

  function infoSheet(s, lab, texts) {
    const n = s.nodes, id = "lab-info-" + s.name;
    n.infoClose = el("button", { class: "bench-icon bench-sheet-close", type: "button", "aria-label": texts.close || null,
                                 on: { click: () => closeInfo(s) } }, el("span", { "aria-hidden": "true" }, "✕"));
    n.infoLead = el("div", { class: "bench-sheet-lead" });
    n.infoNoteText = el("div", { class: "bench-sheet-note-text" });
    n.infoNote = el("div", { class: "bench-sheet-note", role: "note", "aria-label": lab.note.label }, NF.icon("idea"), n.infoNoteText);
    n.infoCaptionHead = el("h3", { class: "bench-sheet-heading" }, words(lab.caption.label).replace(/^[^\p{L}]+/u, ""));
    n.infoCaption = el("div", { class: "bench-sheet-caption" });
    return el("div", { class: "bench-sheet", id, role: "dialog", "aria-modal": "true", "aria-labelledby": id + "-title", hidden: true },
              el("div", { class: "bench-sheet-head" }, el("h2", { class: "bench-sheet-title", id: id + "-title" }, texts.info || ""),
                 n.infoClose),
              el("div", { class: "bench-sheet-body" }, n.infoLead, n.infoNote, n.infoCaptionHead, n.infoCaption));
  }

  // The patch of the workbench after every answer: the sheet's words, the mark on "i", which parts are on show.
  function updateBench(s, lab) {
    const n = s.nodes;
    setHTML(n.infoLead, lab.lead);
    n.infoLead.hidden = !lab.lead;
    setHTML(n.infoNoteText, lab.note.text);
    n.infoNote.hidden = !lab.note.text;
    setHTML(n.infoCaption, lab.caption.text);
    n.infoCaptionHead.hidden = n.infoCaption.hidden = !lab.caption.text;
    n.info.hidden = !(lab.lead || lab.note.text || lab.caption.text);
    if (s.info) s.noteSeen = lab.note.text;                        // read as it changes
    const marked = !!lab.note.text && lab.note.text !== s.noteSeen;
    n.info.classList.toggle("marked", marked);
    n.infoNew.hidden = !marked;
    if (n.info.hidden && s.info) closeInfo(s);
    n.strip.hidden = !lab.metrics.length;
    n.chips.hidden = ![...n.chips.children].some((child) => !child.hidden);
    n.dock.hidden = ![...n.dock.children].some((child) => !child.hidden);
    n.foot.hidden = ![...n.foot.children].some((child) => !child.hidden);
    s.card.classList.toggle("footless", n.foot.hidden);
    settleBench(s);
  }

  // The dock's most: DOCK_SHARE of the bench, less while the stage would keep under STAGE_GOOD, never under DOCK_FLOOR.
  function settleBench(s) {
    const n = s.nodes;
    if (!n || !n.dock || !s.card || !s.card.isConnected) return;
    const room = s.card.clientHeight;
    if (!room) return;
    const fixed = n.row.offsetHeight + n.strip.offsetHeight + n.foot.offsetHeight;   // a hidden part measures 0
    const most = Math.floor(Math.max(DOCK_FLOOR, Math.min(DOCK_SHARE * room, room - fixed - STAGE_GOOD)));
    const said = most + "px";
    if (s.card.style.getPropertyValue("--dock-most") !== said) s.card.style.setProperty("--dock-most", said);
    foldBench(s);
  }

  function foldBench(s) {
    const n = s.nodes;
    if (!n || !n.dock) return;
    fold(n.stage, false);
    fold(n.dock, false);
    fold(n.metrics, true);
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

  function putBack(s, kept) {
    const n = s.nodes;
    if (!kept || !n || !n.stage) return;
    n.stage.scrollTop = kept.stage;
    n.dock.scrollTop = kept.dock;
    foldBench(s);
  }

  // "i": the sheet opened over the bench's lower part, everything else and the bar inert, the focus on its close button.
  function openInfo(s) {
    const n = s.nodes;
    if (!n || !n.sheet || s.info || !s.lab) return;
    n.sheet.hidden = false;
    n.info.setAttribute("aria-expanded", "true");
    s.infoBehind = [...s.card.children].filter((child) => child !== n.sheet && !child.inert);
    for (const child of s.infoBehind) child.inert = true;
    const bar = document.getElementById("bar");
    s.infoBar = !!bar && !bar.inert;
    if (s.infoBar) bar.inert = true;
    s.info = { close: () => closeInfo(s) };
    NF.layers.push(s.info);
    s.noteSeen = s.lab.note.text;
    n.info.classList.remove("marked");
    n.infoNew.hidden = true;
    const away = (event) => { if (!n.sheet.contains(event.target)) closeInfo(s); };
    s.infoAway = away;
    document.addEventListener("pointerdown", away, true);
    n.infoClose.focus({ preventScroll: true });
  }

  // quiet: closed because its tree goes (a rebuild, another arrangement): the focus is left to whoever rebuilds.
  function closeInfo(s, quiet) {
    if (!s.info) return;
    const at = NF.layers.indexOf(s.info);                           // Esc or Back took it off already, or it is still there
    if (at >= 0) NF.layers.splice(at, 1);
    s.info = null;
    document.removeEventListener("pointerdown", s.infoAway, true);
    s.infoAway = null;
    for (const child of s.infoBehind) child.inert = false;
    s.infoBehind = [];
    const bar = document.getElementById("bar");
    if (s.infoBar && bar) bar.inert = false;
    s.infoBar = false;
    const n = s.nodes;
    if (!n || !n.sheet) return;
    n.sheet.hidden = true;
    n.info.setAttribute("aria-expanded", "false");
    if (!quiet && n.info.isConnected) n.info.focus({ preventScroll: true });
  }

  function showCaption(s) {
    const n = s.nodes, lab = s.lab;
    if (!n || !lab) return;
    const written = !!lab.caption.text;
    n.measures.hidden = !written;
    n.measures.setAttribute("aria-pressed", String(s.caption && written));
    n.measures.classList.toggle("checked", s.caption && written);
    n.caption.hidden = !(written && s.caption);
  }

  // The lab's own sentence only (a phone too: never the chapter's lead, whose paragraph a phone hides).
  function updateLab(s, lab, name) {
    const n = s.nodes;
    s.lab = lab;
    for (const c of lab.controls) updateControl(n.controls[c.key], c);
    for (const a of lab.actions) updateCommand(n.actions[a.key], a);
    if (n.restore) tip(n.restore, lab.restore.tip);
    setHTML(n.lead, lab.lead);
    n.lead.hidden = !lab.lead;
    const metrics = JSON.stringify(lab.metrics);
    if (n.metricsSaid !== metrics) {
      n.metricsSaid = metrics;
      n.metrics.replaceChildren(...lab.metrics.map(metric));
    }
    n.lamp.hidden = !lab.note.text;
    tip(n.lamp, lab.note.text, true);
    if (lab.note.text) setHTML(n.notePop, lab.note.text);
    else closeNote(s);
    tip(n.measures, lab.caption.tip);
    setHTML(n.caption, lab.caption.text);
    showCaption(s);
    const table = JSON.stringify(lab.table);
    if (n.tableSaid !== table) {
      n.tableSaid = table;
      n.table.replaceChildren(...(lab.table ? [tableNode(lab.table)] : []));
    }
    n.table.hidden = !lab.table;
    n.table.setAttribute("aria-label", plain(name));
    if (n.tools) n.tools.hidden = ![...n.tools.children].some((child) => !child.hidden);
    if (n.rows) {                                                   // a phone: a row with nothing on show takes no room
      for (const node of n.rows) if (node) node.hidden = ![...node.children].some((child) => !child.hidden && !child.matches(".lab-note"));
      n.strip.hidden = !lab.metrics.length;
    }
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
    if (n.dock) updateBench(s, lab);
    placePlots(s);
  }

  function focusKey() {
    const node = document.activeElement;
    return node && node.dataset && node.dataset.focus && (screen.contains(node) || layer.contains(node)) ? node.dataset.focus : "";
  }

  function refocus(s, key) {
    if (!key || !s.card) return;
    const again = s.card.querySelector(`[data-focus="${CSS.escape(key)}"]`);
    if (again && !again.hidden) again.focus({ preventScroll: true });
  }

  // A surface's lab: built when its structure changed (another lab, language, arrangement), then patched. The same lab
  // built again on the workbench keeps its stage's and its dock's scroll (s.kept: taken before its page was replaced).
  function labIn(s, lab, title, name, key, mode, head) {
    if (s.labKey !== key) {                                         // another laboratory: its picture is still to come
      s.labKey = key;
      s.meta = null;
      s.painted = false;
      s.asked = "";
      s.caption = false;
      s.noteSeen = "";
      s.kept = null;
    }
    const signature = signatureOf(lab, [key, NF.view.language, mode, title]);
    if (signature !== s.signature) {
      const focused = focusKey();
      const kept = s.kept || remember(s);
      s.kept = null;
      buildLab(s, lab, title, mode, head);
      s.signature = signature;
      updateLab(s, lab, name);
      if (mode === "bench") putBack(s, kept);
      refocus(s, focused);
    } else {
      updateLab(s, lab, name);
    }
    watch(s, s.box);
  }

  // ---------------------------------------------------------------- the code panel's place
  function codeMode(apart) {
    if (NF.phone()) return "sheet";
    return apart || window.innerWidth >= NF.geometry.code.beside_from ? "beside" : "below";
  }

  function placeCode(s, code, apart) {
    const g = NF.geometry.code;
    const mode = codeMode(apart);
    const open = !!(code && code.open);
    s.split.dataset.code = open ? mode : "";
    s.split.style.setProperty("--code-width", g.width + "px");
    if (mode === "below") {
      const room = s.split.clientHeight || window.innerHeight;
      s.split.style.setProperty("--code-height", Math.min(g.below_most, Math.max(g.below_least, Math.floor(room / 3))) + "px");
    }
    NF.code.render(s.code, code, { mode, behind: s.root });
    const opened = open && s.codeMode !== mode;
    s.codeMode = open ? mode : "";
    if (opened && mode === "below" && s.card) {                    // main_window.focus_experiment: the lab, not the header
      s.root.scrollTop += s.card.getBoundingClientRect().top - s.root.getBoundingClientRect().top;
    }
  }

  // ---------------------------------------------------------------- the chapter's page
  function chapterPage(view, mode) {
    const ch = view.chapter;
    const s = surfaces.chapter;
    const bench = mode === "bench";
    const key = [ch.number, view.language, mode].join("|");
    screen.classList.toggle("bench", bench);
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
      n.title = el("h1", { class: "lab-heading" + (bench ? " bench-name" : ""), tabindex: "-1" });
      n.lead = el("div", { class: "lab-page-lead" });
      if (bench) {                                                  // the workbench: the lab card is the whole screen
        s.card = s.column = s.root = el("div", { class: "lab-bench" });
        n.head = { name: n.title, close: null };
      } else {
        s.card = el("div", { class: "lab-card" });
        s.column = el("div", { class: "lab-column" }, n.overline, n.title, n.lead, s.card);
        s.root = el("div", { class: "lab-page" }, s.column);
        n.head = null;
      }
      s.code = el("aside", { class: "code-panel", hidden: true });
      s.split = el("div", { class: "lab-split" + (bench ? " bench-split" : "") }, s.root, s.code);
      s.signature = "";
      screen.replaceChildren(s.split);
      watch(s, s.root);
    }
    const n = state.page;
    setText(n.overline, ch.overline);
    setText(n.title, ch.title);
    setHTML(n.lead, ch.lead);
    labIn(s, ch.lab, bench ? "" : ch.lab_title, ch.lab_title || ch.title, ch.lab_key, mode, n.head);
    placeCode(s, view.code, false);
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
  function apartPage(view, mode) {
    const a = view.apart;
    const s = surfaces.apart;
    const bench = mode === "bench";
    const opening = !state.apartOpen;
    if (opening) {
      state.apartOpen = true;
      state.apartOpener = state.opener && state.opener.isConnected ? state.opener : document.activeElement;
      layer.hidden = false;
      app.inert = true;
      document.body.classList.add("lab-apart-open");
    }
    layer.classList.toggle("bench", bench);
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
      n.heading = el("h1", { class: "lab-heading" + (bench ? " bench-name" : ""), id: "apart-heading", tabindex: "-1" });
      n.close = el("button", { class: bench ? "bench-icon apart-close" : "apart-close", type: "button", dataset: { focus: "apart-close" },
                               on: { click: () => closeApart() } },
                   el("span", { class: "apart-close-mark", "aria-hidden": "true" }, "✕"),
                   el("span", { class: "apart-close-label" + (bench ? " visually-hidden" : "") }));
      if (bench) {                                                  // the workbench: its row is the layer's header
        s.card = s.column = s.root = el("div", { class: "lab-bench apart-bench" });
      } else {
        s.card = el("div", { class: "lab-card" });
        s.column = el("div", { class: "lab-column apart-column" },
                      el("div", { class: "apart-head" }, el("div", { class: "apart-titles" }, n.overline, n.heading), n.close), s.card);
        s.root = el("div", { class: "lab-page apart-page" }, s.column);
      }
      s.code = el("aside", { class: "code-panel", hidden: true });
      s.split = el("div", { class: "lab-split apart-split" + (bench ? " bench-split" : "") }, s.root, s.code);
      s.signature = "";
      layer.replaceChildren(s.split);
      layer.setAttribute("aria-labelledby", "apart-heading");
      watch(s, s.root);
    }
    const n = state.apartNodes;
    setText(n.overline, a.overline);
    setText(n.heading, a.heading);
    setText(n.close.lastElementChild, a.close.label);
    tip(n.close, a.close.tip);
    layer.setAttribute("aria-label", a.title);
    labIn(s, a.lab, "", a.heading, a.lab_key, mode, bench ? { name: n.heading, close: n.close } : null);
    placeCode(s, a.code, true);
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
    closeNote(s);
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
    placePills(surfaces.chapter);
    placePills(surfaces.apart);
    placePlots(surfaces.chapter);
    placePlots(surfaces.apart);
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
      closeNote(s);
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
    placeCode(surfaces.chapter, state.view.code, false);
    if (state.apartOpen && state.view.apart) placeCode(surfaces.apart, state.view.apart.code, true);
    settle();
  });
})();
