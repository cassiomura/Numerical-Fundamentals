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
 * The phone (body[data-layout="phone"]): a page that scrolls with the document, as the window's own page does: the
 * header smaller; the controls full width (segmented groups wrap; every target at least 44 px tall); the lead; the
 * figure at the screen's full width, its height the lab's least for that width (size.height null; never drawn
 * narrower than PHONE_LEAST, the box then scrolls sideways); the main command full width, the other commands; the
 * metrics in two columns, the lamp and "Measures"; the table scrolling sideways in its own box; the caption. A lab that
 * drags (lab.draggable) keeps a finger on its figure (touch-action: none; the page scrolls from anywhere else), else
 * the page scrolls over the figure (pan-y) and a tap still reaches the lab. The code panel is a full-screen sheet
 * (code.js), the layer apart a full-screen page of its own.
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
  const PHONE_LEAST = 360;               // CSS pixels: a phone's figure is never drawn narrower (its box scrolls)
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
    const canvas = el("canvas", { class: "lab-canvas", tabindex: "0", role: "img", width: 1, height: 1 });
    const alert = el("div", { class: "lab-alert", hidden: true });
    const box = el("div", { class: "lab-figure" }, canvas, alert);
    const s = { name, canvas, box, alert, lab: null, labKey: "", signature: "", nodes: null, meta: null, painted: false,
                timer: 0, fitTimer: 0, asked: "", caption: false, down: false, root: null, column: null, card: null,
                code: null, split: null, note: null, alertSaid: "" };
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
    if (NF.phone()) return { width: Math.max(Math.floor(width), PHONE_LEAST), height: null, ratio };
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

  function wireFigure(s) {
    const canvas = s.canvas;
    const touch = (event) => event.pointerType !== "mouse";
    const send = (kind, event, options) => {
      const at = point(s, event);
      if (!at) return false;
      NF.ask({ op: "pointer", kind, x: round(at.x), y: round(at.y), touch: touch(event) }, options);
      return true;
    };
    canvas.addEventListener("pointerdown", (event) => {
      if (event.button !== 0 || s !== topSurface() || !s.painted) return;
      if (!send("press", event)) return;
      s.down = true;
      if (!touch(event)) canvas.focus({ preventScroll: true });     // the desktop: a press gives the figure the keys
      try {
        canvas.setPointerCapture(event.pointerId);
      } catch (error) {
        /* the pointer is gone already */
      }
    });
    canvas.addEventListener("pointermove", (event) => {
      if (s !== topSurface() || !s.painted || (touch(event) && !s.down)) return;
      send("move", event, { replace: "pointer" });
    });
    const up = (event) => {
      if (!s.down) return;
      s.down = false;
      if (!send("release", event)) NF.ask({ op: "pointer", kind: "release", x: 0, y: 0, touch: touch(event) });
    };
    canvas.addEventListener("pointerup", up);
    canvas.addEventListener("pointercancel", up);
    canvas.addEventListener("lostpointercapture", up);
    canvas.addEventListener("pointerleave", (event) => {
      if (touch(event) || s.down || s !== topSurface() || !s.meta) return;
      NF.ask({ op: "pointer", kind: "leave", x: 0, y: 0, touch: false }, { replace: "pointer" });
    });
    canvas.addEventListener("keydown", (event) => {
      const key = KEYS[event.key];
      if (!key || event.altKey || event.ctrlKey || event.metaKey || s !== topSurface()) return;
      event.preventDefault();
      NF.ask({ op: "key", key });
    });
    canvas.addEventListener("contextmenu", (event) => { if (s.down) event.preventDefault(); });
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
                                    } } }, name);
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
  function control(c) {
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
      sliderParts(c, parts);
    }
    return parts;
  }

  // A slider: its label, the shortcut buttons and a 64 px quiet slider (a `quiet` one), or the slider at its least width
  // between its two `ends`; then the value it shows. The native range runs over the values' indexes.
  function sliderParts(c, parts) {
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
    if (c.ends && c.ends.length === 2 && !c.quiet) {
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
                                    // A command that opens a layer apart draws nothing at this box: the layer's figure is measured, then asked.
                                    const opensLayer = button.dataset.apart === "true";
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
    tip(button, a.tip);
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
                                  on: { click: () => (s.note ? closeNote(s) : openNote(s)) } }, NF.icon("idea"));
    return button;
  }

  function openNote(s) {
    const n = s.nodes;
    if (!n || !s.lab || !s.lab.note.text) return;
    n.notePop.hidden = false;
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
      s.nodes.notePop.hidden = true;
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
        const td = el("td");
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
    const row = [], below = [];
    for (const c of lab.controls) {
      const parts = control(c);
      n.controls[c.key] = parts;
      if (parts.segments) n.groups.push(parts.segments);
      if (parts.shortcuts) n.groups.push(parts.shortcuts);
      (c.below ? below : row).push(parts.group);
    }
    n.controlsRow = el("div", { class: "lab-controls" }, ...row);
    n.lead = el("div", { class: "lab-lead", hidden: true });
    n.figRow = el("div", { class: "lab-figure-row" }, s.box);
    n.metrics = el("div", { class: "lab-metrics" });
    n.lamp = lampButton(s);
    n.notePop = el("div", { class: "lab-note", role: "note", hidden: true });
    n.measures = el("button", { class: "lab-command lab-quiet lab-measures", type: "button", "aria-pressed": "false",
                                dataset: { focus: "measures" },
                                on: { click: () => { s.caption = !s.caption; showCaption(s); } } },
                    el("span", { class: "lab-command-label" }, lab.caption.label));
    n.lamp.setAttribute("aria-label", lab.note.label);
    n.caption = el("div", { class: "lab-caption", hidden: true });
    n.table = el("div", { class: "lab-table", hidden: true });
    const end = el("div", { class: "lab-strip-end" }, n.lamp, n.measures, n.notePop);
    n.title = title ? el("h2", { class: "lab-title" }, title) : null;
    const parts = [];
    if (phone) {
      if (n.title) parts.push(el("div", { class: "lab-title-row" }, n.title));
      parts.push(n.controlsRow, n.lead, n.figRow);
      if (below.length) parts.push(el("div", { class: "lab-moving" }, ...below));
      const all = [...tools, ...tops];
      const primaries = all.filter((button) => button.dataset.style === "primary");
      const others = [...tops, ...tools].filter((button) => button.dataset.style !== "primary");
      if (primaries.length) parts.push(el("div", { class: "lab-primaries" }, ...primaries));
      if (others.length) parts.push(n.tools = el("div", { class: "lab-tools wrap" }, ...others));
      parts.push(el("div", { class: "lab-strip" }, n.metrics, end), n.table, n.caption);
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
    if (n.tools) n.tools.hidden = ![...n.tools.children].some((child) => !child.hidden);
    const alert = lab.alert;
    s.alert.hidden = !alert;
    if (alert) {
      setText(s.alert, alert.text);
      s.alert.dataset.kind = alert.warning ? "warning" : "info";
      if (alert.text !== s.alertSaid) NF.announce(alert.text);
    }
    s.alertSaid = alert ? alert.text : "";
    const canvas = s.canvas;
    if (lab.cursor) canvas.style.setProperty("cursor", lab.cursor);
    else canvas.style.removeProperty("cursor");
    s.box.classList.toggle("drags", !!lab.draggable);
    s.box.classList.toggle("holding", !!lab.holding);
    tip(canvas, NF.phone() ? "" : lab.tip);
    const label = [plain(name), plain(lab.lead)].filter(Boolean).join(". ");
    if (canvas.getAttribute("aria-label") !== label) canvas.setAttribute("aria-label", label);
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
  function labIn(s, lab, title, name, key, phone) {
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
      updateLab(s, lab, name);
      refocus(s, focused);
    } else {
      updateLab(s, lab, name);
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
      const n = state.page = {};
      n.overline = el("p", { class: "lab-overline" });
      n.title = el("h1", { class: "lab-heading" });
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
    labIn(s, ch.lab, ch.lab_title, ch.lab_title || ch.title, ch.lab_key, phone);
    placeCode(s, view.code, false);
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
    if (opening) n.heading.focus({ preventScroll: true });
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
