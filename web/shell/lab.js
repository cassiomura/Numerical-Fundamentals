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
 * The phone (body[data-layout="phone"]): a page that scrolls with the document, as the window's own page does, built
 * in the order it is seen (the DOM's order is the focus's): the chapter's title alone (no overline, no lead paragraph,
 * no lab title); the segmented controls (what the figure shows); the lab's lead sentence; the figure at the screen's
 * full width, drawn at that width, its height the lab's least for it (size.height null); the primary commands full
 * width under it; the sliders (label | track | value) and check boxes; the metrics in two columns; the other commands
 * as one wrapping row of chips (with, for a lab that drags, four buttons that send the arrows: touch's alternative to
 * a drag); the lamp and "Measures"; the caption; the table scrolling sideways in its own box. The finger: the figure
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

  const screen = document.getElementById("chapter");
  const layer = document.getElementById("apart");
  const app = document.getElementById("app");
  screen.classList.add("lab-screen");

  // ---------------------------------------------------------------- the bridge's HTML and the tooltips
  // A field marked HTML comes from the app's own code and catalogs; its paragraphs carry Qt's inline style (prose_html:
  // line-height, margin), which the Content-Security-Policy refuses: they are taken out, and lab.css sets the leading.
  const STYLED = /\sstyle\s*=\s*(?:"[^"]*"|'[^']*')/gi;
  const shownHTML = new WeakMap(), tips = new WeakMap();

  function clean(text) {
    return String(text === undefined || text === null ? "" : text).replace(STYLED, "");
  }

  function setHTML(node, text) {                                    // only for the fields web/README.md marks HTML
    const html = clean(text);
    if (shownHTML.get(node) === html) return false;
    shownHTML.set(node, html);
    node.innerHTML = html;
    return true;
  }

  function setText(node, text) {
    const words = String(text === undefined || text === null ? "" : text);
    if (node.textContent !== words) node.textContent = words;
  }

  function plain(text) {                                            // an HTML field's words (an accessible name)
    const template = document.createElement("template");
    template.innerHTML = clean(text);
    return (template.content.textContent || "").replace(/\s+/g, " ").trim();
  }

  function tip(node, text, html) {
    const said = (html ? "h" : "t") + (text || "");
    if (tips.get(node) === said) return;
    tips.set(node, said);
    NF.tip(node, html ? clean(text) : String(text || ""), html ? { html: true } : undefined);
  }

  NF.lab = { html: setHTML, text: setText, plain, tip, clean };    // shared with code.js

  // ---------------------------------------------------------------- the surfaces
  const state = {
    view: null, shown: false, phone: null, header: "", page: null,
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
                card: null, code: null, split: null, note: null, alertSaid: "" };
    wireFigure(s);
    return s;
  }

  function watch(s, node) {
    if (!observer || !node || observed.get(node) === s) return;
    observed.set(node, s);
    observer.observe(node);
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
  }

  // A phone keeps the finger only over the plots of a figure that drags (meta.plots: [x, y, width, height] in CSS pixels
  // of the figure as drawn): a transparent box over each, grown by PLOT_GROW, never past the figure nor within
  // EDGE_LANE of the screen's right edge (a lane that always scrolls). Elsewhere the figure scrolls the page (pan-y).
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
    group.append(el("span", { class: c.below ? "lab-scrub-label" : "lab-control-label", id: null }, c.label));
    if (c.quiet) {
      parts.shortcuts = segmented(c.shortcuts.map((shortcut) => shortcut.text), false, c.label, "p:" + c.key,
                                  (index) => NF.ask({ op: "pick", key: c.key, index }));
      group.append(parts.shortcuts.node);
    }
    parts.input = el("input", { class: "lab-range" + (c.quiet ? " quiet" : c.below ? " scrub" : ""), type: "range", min: "0",
                                max: String(c.top), step: "1", value: String(c.index), "aria-label": c.label,
                                dataset: { focus: "c:" + c.key } });
    if (!c.quiet) parts.input.style.setProperty("--slider-width", (c.width || 110) + "px");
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
  function command(a) {
    const button = el("button", { class: "lab-command lab-" + a.style, type: "button", dataset: { focus: "a:" + a.key, style: a.style },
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
                          el("span", { class: "lab-command-label" }));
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

  function restoreButton(restore) {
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

  function buildLab(s, lab, title, phone) {
    const L = lab.layout;
    closeNote(s);
    const n = s.nodes = { controls: {}, actions: {}, groups: [], metricsSaid: null, tableSaid: null };
    const tops = [], tools = [];
    for (const a of lab.actions) {
      const button = command(a);
      n.actions[a.key] = button;
      (a.place === "top" ? tops : tools).push(button);
    }
    if (lab.restore.shown) tools.push(n.restore = restoreButton(lab.restore));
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

  function showCaption(s) {
    const n = s.nodes, lab = s.lab;
    if (!n || !lab) return;
    const written = !!lab.caption.text;
    n.measures.hidden = !written;
    n.measures.setAttribute("aria-pressed", String(s.caption && written));
    n.measures.classList.toggle("checked", s.caption && written);
    n.caption.hidden = !(written && s.caption);
  }

  // `lead`: the purpose sentence a phone shows where the lab has none of its own (the chapter's lead, whose paragraph
  // a phone hides): one sentence above the figure, always.
  function updateLab(s, lab, name, lead) {
    const n = s.nodes;
    s.lab = lab;
    for (const c of lab.controls) updateControl(n.controls[c.key], c);
    for (const a of lab.actions) updateCommand(n.actions[a.key], a);
    if (n.restore) tip(n.restore, lab.restore.tip);
    lead = lab.lead || "";                                         // a phone shows the lab's own sentence, never the chapter's
    setHTML(n.lead, lead);
    n.lead.hidden = !lead;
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
      s.box.style.setProperty("height", (lab.layout.least || lab.layout.height || 300) + "px");
    }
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

  // A surface's lab: built when its structure changed (another lab, language, arrangement), then patched.
  function labIn(s, lab, title, name, key, phone, lead) {
    if (s.labKey !== key) {                                         // another laboratory: its picture is still to come
      s.labKey = key;
      s.meta = null;
      s.painted = false;
      s.asked = "";
      s.caption = false;
    }
    const signature = signatureOf(lab, [key, NF.view && NF.view.language, phone, title]);
    if (signature !== s.signature) {
      const focused = focusKey();
      buildLab(s, lab, title, phone);
      s.signature = signature;
      updateLab(s, lab, name, lead);
      refocus(s, focused);
    } else {
      updateLab(s, lab, name, lead);
    }
    watch(s, s.box);
  }

  // ---------------------------------------------------------------- the code panel's place
  function codeMode(apart) {
    if (NF.phone()) return "sheet";
    const g = (NF.geometry && NF.geometry.code) || { beside_from: 1200 };
    return apart || window.innerWidth >= g.beside_from ? "beside" : "below";
  }

  function placeCode(s, code, apart) {
    const g = (NF.geometry && NF.geometry.code) || { width: 520, below_least: 180, below_most: 240 };
    const mode = codeMode(apart);
    const open = !!(code && code.open);
    s.split.dataset.code = open ? mode : "";
    s.split.style.setProperty("--code-width", g.width + "px");
    if (mode === "below") {
      const room = s.split.clientHeight || window.innerHeight;
      s.split.style.setProperty("--code-height", Math.min(g.below_most, Math.max(g.below_least, Math.floor(room / 3))) + "px");
    }
    if (NF.code) NF.code.render(s.code, code, { mode, behind: s.root, surface: s.name });
    const opened = open && s.codeMode !== mode;
    s.codeMode = open ? mode : "";
    if (opened && mode === "below" && s.card) {                    // main_window.focus_experiment: the lab, not the header
      s.root.scrollTop += s.card.getBoundingClientRect().top - s.root.getBoundingClientRect().top;
    }
  }

  // ---------------------------------------------------------------- the chapter's page
  function chapterPage(view, phone) {
    const ch = view.chapter;
    const s = surfaces.chapter;
    const key = [ch.number, view.language, phone].join("|");
    if (state.header !== key) {
      const another = state.header.split("|")[0] !== String(ch.number);
      state.header = key;
      if (another && screen.parentElement) screen.parentElement.scrollTop = 0;   // another chapter: from its top
      const n = state.page = { focus: another };
      n.overline = el("p", { class: "lab-overline" });
      n.title = el("h1", { class: "lab-heading", tabindex: "-1" });
      n.lead = el("div", { class: "lab-page-lead" });
      s.card = el("div", { class: "lab-card" });
      s.column = el("div", { class: "lab-column" }, n.overline, n.title, n.lead, s.card);
      s.root = el("div", { class: "lab-page" }, s.column);
      s.code = el("aside", { class: "code-panel", hidden: true });
      s.split = el("div", { class: "lab-split" }, s.root, s.code);
      s.signature = "";
      screen.replaceChildren(s.split);
      watch(s, s.root);
    }
    const n = state.page;
    setText(n.overline, ch.overline);
    setText(n.title, ch.title);
    setHTML(n.lead, ch.lead);
    labIn(s, ch.lab, ch.lab_title, ch.lab_title || ch.title, ch.lab_key, phone, ch.lead);
    placeCode(s, view.code, false);
    // Another chapter: its title takes the focus, so that a screen reader hears where it is (a phone always; a desktop
    // only when the focus was lost with the screen it was on: a press in the bar keeps the bar's arrows).
    if (n.focus) {
      n.focus = false;
      const at = document.activeElement;
      const lost = !at || at === document.body || !at.isConnected || !at.getClientRects().length;   // gone, or hidden with its screen
      if (!view.apart && (phone || lost)) n.title.focus({ preventScroll: true });
    }
  }

  // ---------------------------------------------------------------- the layer apart
  function apartPage(view, phone) {
    const a = view.apart;
    const s = surfaces.apart;
    const opening = !state.apartOpen;
    if (opening) {
      state.apartOpen = true;
      state.apartOpener = state.opener && state.opener.isConnected ? state.opener : document.activeElement;
      layer.hidden = false;
      app.inert = true;
      document.body.classList.add("lab-apart-open");
    }
    if (!state.apartLayer) state.apartLayer = { close: () => closeApart() };
    if (!NF.layers.includes(state.apartLayer)) NF.layers.push(state.apartLayer);
    const key = [a.key, view.language, phone].join("|");
    if (state.apartKey !== key) {
      state.apartKey = key;
      const n = state.apartNodes = {};
      n.overline = el("p", { class: "lab-overline" });
      n.heading = el("h1", { class: "lab-heading", id: "apart-heading", tabindex: "-1" });
      n.close = el("button", { class: "apart-close", type: "button", dataset: { focus: "apart-close" }, on: { click: () => closeApart() } },
                   el("span", { class: "apart-close-mark", "aria-hidden": "true" }, "✕"), el("span", { class: "apart-close-label" }));
      s.card = el("div", { class: "lab-card" });
      s.column = el("div", { class: "lab-column apart-column" },
                    el("div", { class: "apart-head" }, el("div", { class: "apart-titles" }, n.overline, n.heading), n.close), s.card);
      s.root = el("div", { class: "lab-page apart-page" }, s.column);
      s.code = el("aside", { class: "code-panel", hidden: true });
      s.split = el("div", { class: "lab-split apart-split" }, s.root, s.code);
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
    labIn(s, a.lab, "", a.heading, a.lab_key, phone);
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
    if (NF.code) NF.code.render(s.code, null, { mode: "beside", surface: "apart" });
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
    const phone = NF.phone();
    state.phone = phone;
    state.shown = true;
    screen.hidden = false;
    chapterPage(view, phone);
    if (view.apart) apartPage(view, phone);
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
    apartGone();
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
    if (NF.phone() !== state.phone) {                               // turned into the other arrangement: built again
      show(state.view, { pixels: null, meta: {} });
      return;
    }
    placeCode(surfaces.chapter, state.view.code, false);
    if (state.apartOpen && state.view.apart) placeCode(surfaces.apart, state.view.apart.code, true);
    settle();
  });
})();
