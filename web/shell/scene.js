/*
 * Numerical Fundamentals, the web version: the "How it works" player. A scene is plain data the build computed with the
 * course's own cores (web/scenes/model.py, whose docstring is the model; web/build.py writes scenes/<language>/<key>.json):
 * this file fetches it once, evaluates its tracks exactly as model.py does (linear, smooth, step; an item alive for
 * start <= t < end) and paints it on a <canvas> at the device's pixel ratio, in Selawik with the "Lab Symbols" face. It
 * computes nothing of the course.
 *
 *   NF.scene.open({key, name, chapter, over, from})   the scene `key` ("gauss_legendre"), named `name` (the method, for
 *                                    the card's title before its data comes), of chapter `chapter` (the overline's
 *                                    number); `over` the element the desktop's card stands over (the bench's main
 *                                    column; the screen by default), `from` the element the focus goes back to on close
 *                                    (the pill that opened it; by default the element focused at the call)
 *   NF.scene.offers(key)             whether the build wrote that scene (a key no scene module registers is not offered)
 *   NF.scene.close()                 closed, the focus back where it came from
 *   NF.scene.keys                    the keys the build wrote, in order
 *
 * The card: an overline "How it works · Chapter n", the scene's title, its example under it, a close mark; the canvas
 * (3:2, the scene's 480 x 320 layout px scaled); the caption line (the stage's number in the accent, then its caption,
 * a live region two lines high); the transport: play or pause ("Play again" at the end), the previous and the next
 * stage, the progress bar cut at the stages (a press goes to that stage: its start while playing, its end while
 * paused), "Stage n of N". No clock, no stage list, no number of its own. It plays once and rests on the last frame;
 * with reduced motion it opens paused on stage 1's end, and the stages are shown at their ends. Desktop: a dialog card
 * over the main column, a scrim over that column only, the rest of the page readable and inert. Phone: a bottom sheet,
 * the canvas fitted to its width (no text under LEAST_TEXT CSS px), the page inert. Esc, the close mark and Back close
 * it (NF.layers); Tab stays inside it; Space plays or pauses, Left and Right change the stage.
 */
"use strict";
(() => {
  const NF = window.NF;
  const BUILD = document.body.dataset.build || "";
  const KEYS = "{{SCENES}}".split(" ").filter((key) => /^\w+$/.test(key));   // stamped by web/build.py: the keys, spaced
  const SIZE = [480, 320];                 // model.STAGE: layout px
  const CARD_MOST = 760, CARD_INSET = 20;  // px: the desktop card's widest, its distance to the main column's edges
  const PAD = 20, PHONE_PAD = 12;          // px: the card's padding (scene.css), a phone's sheet's
  const LEAST_TEXT = 11;                   // CSS px: a phone's least text of a scene
  const REST_END = 0.01;                   // model.REST_END: before a stage's end, where a paused player rests
  const OPACITY_LEAST = 0.004;             // model.OPACITY_LEAST
  const STEP_MOST = 0.1;                   // seconds: the longest step of a frame (a tab that slept does not jump)
  const HALO = 4, GROUND_RADIUS = 8;       // layout px: a tag's halo, the canvas's rounded corners
  const files = new Map();                 // "language|key" -> the promise of its data, fetched once
  let s = null;                            // the scene open: {key, data, t, playing, raf, last, nodes, ...}
  let nodes = null;                        // the card, built once

  NF.scene = { open, close, offers: (key) => KEYS.includes(key), keys: KEYS };

  const text = (name, values) => {
    let said = String((NF.texts && NF.texts[name]) || "");
    for (const [key, value] of Object.entries(values || {})) said = said.split("{" + key + "}").join(String(value));
    return said;
  };

  // ---------------------------------------------------------------- the card
  function build() {
    const el = NF.el;
    const n = {};
    n.scrim = el("div", { class: "scene-scrim", hidden: true, on: { pointerdown: (event) => { event.preventDefault(); close(); } } });
    n.overline = el("span", { class: "scene-overline" });
    n.title = el("h2", { class: "scene-title", id: "scene-title" });
    n.example = el("p", { class: "scene-example" });
    n.close = el("button", { class: "scene-button scene-close", type: "button", on: { click: () => close() } },
                 el("span", { class: "scene-glyph close", "aria-hidden": "true" }));
    n.canvas = el("canvas", { class: "scene-canvas", role: "img" });
    n.stage = el("div", { class: "scene-stage" }, n.canvas);
    n.number = el("span", { class: "scene-number", "aria-hidden": "true" });
    n.words = el("span", { class: "scene-words" });
    n.caption = el("p", { class: "scene-caption", "aria-live": "polite" }, n.number, n.words);
    n.play = el("button", { class: "scene-button scene-play", type: "button", on: { click: () => togglePlay() } },
                el("span", { class: "scene-glyph play", "aria-hidden": "true" }));
    n.previous = el("button", { class: "scene-button scene-step", type: "button", on: { click: () => step(-1) } },
                    el("span", { class: "scene-glyph previous", "aria-hidden": "true" }));
    n.next = el("button", { class: "scene-button scene-step", type: "button", on: { click: () => step(1) } },
                el("span", { class: "scene-glyph next", "aria-hidden": "true" }));
    n.bar = el("div", { class: "scene-bar", role: "group" });
    n.count = el("span", { class: "scene-count" });
    n.card = el("section", { class: "scene-card", role: "dialog", "aria-modal": "true", "aria-labelledby": "scene-title",
                             tabindex: "-1", hidden: true, on: { keydown: keyed } },
                el("span", { class: "scene-grabber", "aria-hidden": "true" }),
                el("header", { class: "scene-head" },
                   el("div", { class: "scene-named" }, n.overline, n.title, n.example), n.close),
                n.stage, n.caption,
                el("footer", { class: "scene-transport" }, n.play, n.previous, n.next, n.bar, n.count));
    document.body.append(n.scrim, n.card);
    window.addEventListener("resize", () => { if (s) place(); });
    NF.onLayout(() => { if (s) place(); });
    document.addEventListener("visibilitychange", () => { if (s) run(); });
    return n;
  }

  // Opened on the scene `key`: fetched, then playing (paused on stage 1's end with reduced motion).
  function open(options) {
    const key = options && options.key;
    if (!key || !offers(key)) return;
    const from = (options && options.from) || document.activeElement;
    if (s) close(true);
    nodes = nodes || build();
    const n = nodes;
    const language = (NF.view && NF.view.language) || "en";
    s = { key, language, data: null, t: 0, playing: !NF.reducedMotion(), raf: 0, last: 0, painted: -1, stage: -1,
          over: (options && options.over) || null, from, inert: [], fonts: null, layer: { close: () => close() } };
    const name = String((options && options.name) || "");
    n.overline.textContent = text("scene_overline", { n: (options && options.chapter) || "" });
    n.title.textContent = name;
    n.example.textContent = "";
    n.words.textContent = "";
    n.number.textContent = "";
    n.bar.replaceChildren();
    n.count.textContent = "";
    n.close.setAttribute("aria-label", text("scene_close"));
    NF.tip(n.close, text("scene_close"));
    n.previous.setAttribute("aria-label", text("scene_previous"));
    NF.tip(n.previous, text("scene_previous"));
    n.next.setAttribute("aria-label", text("scene_next"));
    NF.tip(n.next, text("scene_next"));
    n.bar.setAttribute("aria-label", text("scene_stages"));
    n.canvas.setAttribute("aria-label", name);
    n.card.setAttribute("aria-busy", "true");
    n.card.hidden = false;
    n.scrim.hidden = false;
    for (const child of document.body.children) {                    // the page behind: readable, never reached
      if (child === n.card || child === n.scrim || child.id === "tip" || child.tagName === "DIALOG" || child.tagName === "SCRIPT") continue;
      if (!child.inert) {
        child.inert = true;
        s.inert.push(child);
      }
    }
    NF.layers.push(s.layer);
    showPlay();
    place();
    n.play.focus({ preventScroll: true });
    const opened = s;
    fetched(language, key).then((data) => {
      if (s !== opened) return;
      s.data = data;
      if (!s.playing) s.t = stageEnd(data, 0);
      n.title.textContent = data.title;
      n.example.textContent = data.example;
      n.canvas.setAttribute("aria-label", data.title);
      n.card.removeAttribute("aria-busy");
      buildBar(data);
      place();
      show(true);
      run();
      if (document.fonts && document.fonts.load) {                    // a canvas loads no face: asked for, then drawn again
        const glyphs = glyphsOf(data);
        Promise.all(Object.values(fonts(data)).map((font) => document.fonts.load(font, glyphs).catch(() => null))).then(() => {
          if (s !== opened) return;
          fitCaption();
          show(true);
        });
      }
    }, (error) => {
      if (s !== opened) return;
      close();
      if (NF.error) NF.error(String(error && error.message ? error.message : error));
    });
  }

  function offers(key) {
    return KEYS.includes(key);
  }

  function fetched(language, key) {
    const name = language + "|" + key;
    if (!files.has(name)) {
      const asked = fetch("scenes/" + language + "/" + key + ".json?v=" + encodeURIComponent(BUILD)).then((response) => {
        if (!response.ok) throw new Error(response.status + " " + response.url);
        return response.json();
      });
      asked.catch(() => files.delete(name));
      files.set(name, asked);
    }
    return files.get(name);
  }

  // Closed: hidden, its frames stopped, the page reachable again and the focus back (`quiet`: another scene opens).
  function close(quiet) {
    if (!s) return;
    const closing = s;
    s = null;
    if (closing.raf) cancelAnimationFrame(closing.raf);
    const at = NF.layers.indexOf(closing.layer);                       // Esc or Back took it off already, or it is there
    if (at >= 0) NF.layers.splice(at, 1);
    for (const child of closing.inert) child.inert = false;
    nodes.card.hidden = true;
    nodes.scrim.hidden = true;
    if (!quiet && closing.from && closing.from.isConnected) closing.from.focus({ preventScroll: true });
  }

  // Where the card stands and how large its canvas is: over the main column on a desktop, a bottom sheet on a phone.
  function place() {
    const n = nodes, card = n.card, phone = NF.phone();
    card.classList.toggle("sheet", phone);
    n.scrim.classList.toggle("sheet", phone);
    const room = { width: window.innerWidth, height: window.innerHeight };
    let width;
    if (phone) {
      for (const name of ["left", "top", "width"]) card.style.removeProperty(name);
      for (const name of ["left", "top", "width", "height"]) n.scrim.style.removeProperty(name);
      const least = Math.ceil(SIZE[0] * LEAST_TEXT / leastRole());
      width = Math.max(room.width - 2 * PHONE_PAD, Math.min(room.width - 8, least));
      setCanvas(width);
      const chrome = card.offsetHeight - n.stage.offsetHeight;
      const tall = room.height * 0.94 - chrome;                       // a short screen: the canvas fitted to the height too
      if (width / 1.5 > tall) setCanvas(Math.max(160, tall * 1.5));
    } else {
      const over = s && s.over && s.over.isConnected ? s.over.getBoundingClientRect()
        : (document.getElementById("screen") || document.body).getBoundingClientRect();
      n.scrim.style.setProperty("left", over.left + "px");
      n.scrim.style.setProperty("top", over.top + "px");
      n.scrim.style.setProperty("width", over.width + "px");
      n.scrim.style.setProperty("height", over.height + "px");
      const wide = Math.max(280, Math.min(CARD_MOST, over.width - 2 * CARD_INSET));
      card.style.setProperty("width", wide + "px");
      width = wide - 2 * PAD;
      setCanvas(width);
      const chrome = card.offsetHeight - n.stage.offsetHeight;
      const tall = Math.min(over.height, room.height - over.top) - 2 * CARD_INSET - chrome;
      if (width / 1.5 > tall) setCanvas(Math.max(160, tall * 1.5));
      const left = over.left + Math.max(CARD_INSET, (over.width - wide) / 2);
      const top = over.top + Math.max(CARD_INSET, (Math.min(over.height, room.height - over.top) - card.offsetHeight) / 2);
      card.style.setProperty("left", Math.round(left) + "px");
      card.style.setProperty("top", Math.round(top) + "px");
    }
    fitCaption();
    if (s && s.data) show(true);
  }

  function leastRole() {
    const roles = s && s.data ? Object.values(s.data.roles).map((role) => role.size) : [15];
    return Math.min(...roles);
  }

  function setCanvas(width) {
    const n = nodes, ratio = window.devicePixelRatio || 1;
    const css = [Math.floor(width), Math.floor(width * SIZE[1] / SIZE[0])];
    const backing = [Math.max(1, Math.round(css[0] * ratio)), Math.max(1, Math.round(css[1] * ratio))];
    if (n.canvas.width !== backing[0]) n.canvas.width = backing[0];
    if (n.canvas.height !== backing[1]) n.canvas.height = backing[1];
    n.canvas.style.setProperty("width", css[0] + "px");
    n.canvas.style.setProperty("height", css[1] + "px");
    n.stage.style.setProperty("width", css[0] + "px");
    if (NF.phone()) n.caption.style.removeProperty("max-width");
    else n.caption.style.setProperty("max-width", css[0] + "px");
    if (s) s.painted = -1;
  }

  // The caption as tall as the longest caption needs at its width, so that nothing under it moves.
  function fitCaption() {
    const n = nodes;
    if (!s || !s.data) return;
    n.caption.style.removeProperty("min-height");
    const kept = [n.number.textContent, n.words.textContent];
    let most = 0;
    s.data.stages.forEach((stage, at) => {
      n.number.textContent = String(at + 1);
      n.words.textContent = stage[1];
      most = Math.max(most, n.caption.offsetHeight);
    });
    [n.number.textContent, n.words.textContent] = kept;
    n.caption.style.setProperty("min-height", most + "px");
  }

  // The progress bar: a segment per stage as long as its stage (a press goes to it), filled to the time on screen.
  function buildBar(data) {
    const n = nodes, count = data.stages.length;
    const ends = data.stages.slice(1).map((stage) => stage[0]).concat([data.duration]);
    n.segments = data.stages.map((stage, at) => {
      const fill = NF.el("span", { class: "scene-fill" });
      const segment = NF.el("button", { class: "scene-segment", type: "button",
                                        "aria-label": text("scene_stage", { n: at + 1, total: count }),
                                        on: { click: () => goStage(at) } }, NF.el("span", { class: "scene-track" }, fill));
      segment.style.setProperty("flex-grow", String(ends[at] - stage[0]));
      return { segment, fill, start: stage[0], end: ends[at] };
    });
    n.bar.replaceChildren(...n.segments.map((each) => each.segment));
  }

  // ---------------------------------------------------------------- playing
  function run() {
    if (!s) return;
    const go = s.playing && !!s.data && !document.hidden;
    if (go && !s.raf) {
      s.last = performance.now();
      s.raf = requestAnimationFrame(tick);
    } else if (!go && s.raf) {
      cancelAnimationFrame(s.raf);
      s.raf = 0;
    }
    showPlay();
  }

  function tick(now) {
    if (!s || !s.raf) return;
    s.raf = 0;
    const dt = Math.min(Math.max(now - s.last, 0) / 1000, STEP_MOST);
    s.last = now;
    s.t = Math.min(s.data.duration, s.t + dt);
    if (s.t >= s.data.duration) s.playing = false;                   // played once: it rests on the last frame
    show(false);
    run();
  }

  function togglePlay() {
    if (!s || !s.data) return;
    if (!s.playing && s.t >= s.data.duration) s.t = 0;               // played out: again from the start
    s.playing = !s.playing;
    run();
    show(false);
  }

  // The stage `index`: from its start while playing, resting on its end while paused (its construction whole).
  function goStage(index) {
    if (!s || !s.data) return;
    const data = s.data;
    index = Math.max(0, Math.min(index, data.stages.length - 1));
    s.t = s.playing ? data.stages[index][0] : stageEnd(data, index);
    s.last = performance.now();
    show(false);
  }

  function step(by) {
    if (!s || !s.data) return;
    const index = stageAt(s.data, s.t);
    if (by > 0 && index === s.data.stages.length - 1) {              // after the last stage: its end, paused
      s.t = s.data.duration;
      s.playing = false;
      run();
      show(false);
      return;
    }
    goStage(index + by);
  }

  function showPlay() {
    const n = nodes;
    if (!s) return;
    const ended = !!s.data && !s.playing && s.t >= s.data.duration;
    const state = s.playing ? "pause" : ended ? "again" : "play";
    if (n.play.dataset.state === state) return;
    n.play.dataset.state = state;
    n.play.firstChild.className = "scene-glyph " + state;
    n.play.setAttribute("aria-label", text("scene_" + state));
    NF.tip(n.play, text("scene_" + state) + " · " + text("scene_keys"));
  }

  // What the time on screen shows: the drawing (when the time moved, or `again`), the bar, the caption, the count.
  function show(again) {
    const n = nodes, data = s && s.data;
    if (!data) return;
    if (again || s.painted !== s.t) {
      paint();
      s.painted = s.t;
    }
    const stage = stageAt(data, s.t);
    for (const [at, each] of n.segments.entries()) {
      const share = Math.max(0, Math.min(1, (s.t - each.start) / (each.end - each.start)));
      each.fill.style.setProperty("width", share * 100 + "%");
      if (at === stage) each.segment.setAttribute("aria-current", "step");
      else each.segment.removeAttribute("aria-current");
    }
    if (s.stage !== stage) {
      s.stage = stage;
      n.number.textContent = String(stage + 1);
      n.words.textContent = data.stages[stage][1];
      n.count.textContent = text("scene_stage", { n: stage + 1, total: data.stages.length });
    }
    showPlay();
  }

  function keyed(event) {
    if (!s || event.ctrlKey || event.metaKey || event.altKey) return;
    const n = nodes;
    if (event.key === "Tab") {                                       // the card's own chain: Tab never leaves it
      const chain = [...n.card.querySelectorAll("button")].filter((node) => !node.disabled && node.offsetParent);
      if (!chain.length) return;
      const at = chain.indexOf(document.activeElement);
      event.preventDefault();
      const from = at >= 0 ? at : event.shiftKey ? 0 : -1;
      chain[(from + (event.shiftKey ? -1 : 1) + chain.length) % chain.length].focus({ preventScroll: true });
    } else if (event.key === " " && !(event.target instanceof HTMLButtonElement)) {
      event.preventDefault();
      if (!event.repeat) togglePlay();
    } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      step(event.key === "ArrowLeft" ? -1 : 1);
    }
  }

  // ---------------------------------------------------------------- the model: model.py's Track.at, frame
  function isTrack(value) {
    return value !== null && typeof value === "object" && !Array.isArray(value) && "track" in value;
  }

  function blend(a, b, t) {
    if (Array.isArray(a)) return a.map((x, at) => blend(x, b[at], t));
    return a + (b - a) * t;
  }

  function valueAt(track, t) {
    const times = track.track, values = track.values, last = times.length - 1;
    if (t <= times[0]) return values[0];
    if (t >= times[last]) return values[last];
    let low = 0, high = times.length;                               // bisect_right(times, t)
    while (low < high) {
      const middle = (low + high) >> 1;
      if (t < times[middle]) high = middle;
      else low = middle + 1;
    }
    const i = low - 1;
    if (track.mode === "step") return values[i];
    let share = (t - times[i]) / (times[i + 1] - times[i]);
    if (track.mode === "smooth") share = share * share * (3 - 2 * share);
    return blend(values[i], values[i + 1], share);
  }

  function resolve(item, t) {
    const during = item.during;
    if (during && !(during[0] <= t && (during[1] === null || t < during[1]))) return null;
    const shape = {};
    for (const name in item) if (name !== "during") shape[name] = isTrack(item[name]) ? valueAt(item[name], t) : item[name];
    return shape.opacity <= OPACITY_LEAST ? null : shape;
  }

  function stageAt(data, t) {
    let found = 0;
    data.stages.forEach((stage, at) => { if (stage[0] <= t) found = at; });
    return found;
  }

  function stageEnd(data, index) {
    return index + 1 < data.stages.length ? Math.max(data.stages[index][0], data.stages[index + 1][0] - REST_END) : data.duration;
  }

  // ---------------------------------------------------------------- the painter
  function fonts(data) {
    const face = getComputedStyle(document.documentElement).getPropertyValue("--face").trim() || "sans-serif";
    const made = {};
    for (const [role, kind] of Object.entries(data.roles)) made[role] = `${kind.weight} ${kind.size}px ${face}`;
    return made;
  }

  function glyphsOf(data) {
    const seen = new Set();
    const add = (value) => {
      if (isTrack(value)) value.values.forEach(add);
      else if (typeof value === "string") for (const glyph of value) seen.add(glyph);
    };
    for (const item of data.items) if (item.kind === "text") add(item.string);
    return [...seen].join("") || "x";
  }

  function ink(name, alpha) {
    const hex = s.data.colors[name] || s.data.colors.WHITE;
    const a = alpha === undefined || alpha === null ? 1 : Math.max(0, Math.min(1, alpha));
    if (a >= 1) return hex;
    const value = parseInt(hex.slice(1), 16);
    return `rgba(${(value >> 16) & 255}, ${(value >> 8) & 255}, ${value & 255}, ${a})`;
  }

  function pen(ctx, name, width, dash) {
    ctx.strokeStyle = ink(name, 1);
    ctx.lineWidth = width;
    ctx.lineJoin = "round";
    ctx.lineCap = dash && dash.length ? "butt" : "round";
    ctx.setLineDash(dash && dash.length ? dash : []);
  }

  function rounded(ctx, x, y, w, h, r) {
    r = Math.max(0, Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2));
    if (!r) { ctx.rect(x, y, w, h); return; }
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function trace(ctx, points) {
    points.forEach((p, at) => (at ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])));
  }

  function filled(ctx, shape) {
    if (shape.fill) {
      ctx.fillStyle = ink(shape.fill, shape.fill_opacity);
      ctx.fill();
    }
    if (shape.stroke) {
      pen(ctx, shape.stroke, shape.width, []);
      ctx.stroke();
    }
  }

  const KINDS = {
    line(ctx, shape) {
      pen(ctx, shape.color, shape.width, shape.dash);
      ctx.beginPath();
      ctx.moveTo(shape.a[0], shape.a[1]);
      ctx.lineTo(shape.b[0], shape.b[1]);
      ctx.stroke();
    },
    polyline(ctx, shape) {
      pen(ctx, shape.color, shape.width, shape.dash);
      ctx.beginPath();
      trace(ctx, shape.points);
      if (shape.closed) ctx.closePath();
      ctx.stroke();
    },
    polygon(ctx, shape) {
      ctx.beginPath();
      trace(ctx, shape.points);
      ctx.closePath();
      filled(ctx, shape);
    },
    circle(ctx, shape) {
      ctx.beginPath();
      ctx.arc(shape.centre[0], shape.centre[1], Math.max(0, shape.radius), 0, 2 * Math.PI);
      filled(ctx, shape);
    },
    rect(ctx, shape) {
      const [x, y] = shape.corner, [w, h] = shape.size;
      if (shape.fill) {
        ctx.beginPath();
        rounded(ctx, x, y, w, h, shape.radius);
        ctx.fillStyle = ink(shape.fill, shape.fill_opacity);
        ctx.fill();
      }
      if (shape.stroke && w > 0 && h > 0) {
        const inset = Math.min(shape.width / 2, w / 2, h / 2);
        pen(ctx, shape.stroke, shape.width, []);
        ctx.beginPath();
        rounded(ctx, x + inset, y + inset, w - 2 * inset, h - 2 * inset, shape.radius);
        ctx.stroke();
      }
    },
    mark(ctx, shape) {
      const [x, y] = shape.centre, size = shape.size, angle = shape.angle;
      ctx.beginPath();
      if (shape.shape === "diamond") {
        trace(ctx, [[x, y - size], [x + size, y], [x, y + size], [x - size, y]]);
        ctx.closePath();
      } else if (shape.shape === "square") {
        ctx.rect(x - size, y - size, 2 * size, 2 * size);
      } else if (shape.shape === "cross") {
        ctx.moveTo(x - size, y - size);
        ctx.lineTo(x + size, y + size);
        ctx.moveTo(x - size, y + size);
        ctx.lineTo(x + size, y - size);
        pen(ctx, shape.stroke || shape.fill || "WHITE", shape.width, []);
        ctx.stroke();
        return;
      } else {                                                      // a triangle pointing along `angle`
        const back = angle + Math.PI;
        trace(ctx, [[x + size * Math.cos(angle), y + size * Math.sin(angle)],
                    [x + size * Math.cos(back + 0.6), y + size * Math.sin(back + 0.6)],
                    [x + size * Math.cos(back - 0.6), y + size * Math.sin(back - 0.6)]]);
        ctx.closePath();
      }
      if (shape.fill) {
        ctx.fillStyle = ink(shape.fill, 1);
        ctx.fill();
      }
      if (shape.stroke) {
        pen(ctx, shape.stroke, shape.width, []);
        ctx.stroke();
      }
    },
    text(ctx, shape, made) {
      const string = String(shape.string);
      ctx.font = made[shape.role];
      let [x, y] = shape.at;
      const metrics = ctx.measureText(string);
      if (shape.align === "center") x -= metrics.width / 2;
      else if (shape.align === "right") x -= metrics.width;
      const probe = ctx.measureText("Hg");                          // y is the middle of the line
      const ascent = probe.fontBoundingBoxAscent || probe.actualBoundingBoxAscent || 0;
      const descent = probe.fontBoundingBoxDescent || probe.actualBoundingBoxDescent || 0;
      const baseline = y + (ascent - descent) / 2;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      if (shape.halo) {
        ctx.lineWidth = HALO;
        ctx.lineJoin = "round";
        ctx.setLineDash([]);
        ctx.strokeStyle = ink("BACKGROUND", 1);
        ctx.strokeText(string, x, baseline);
      }
      ctx.fillStyle = ink(shape.color, 1);
      ctx.fillText(string, x, baseline);
    },
  };

  function paint() {
    const canvas = nodes.canvas, ctx = canvas.getContext("2d"), data = s.data;
    const scale = canvas.width / SIZE[0];
    s.fonts = s.fonts || fonts(data);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.fillStyle = ink("BACKGROUND", 1);
    ctx.beginPath();
    rounded(ctx, 0, 0, SIZE[0], SIZE[1], GROUND_RADIUS);
    ctx.fill();
    for (const item of data.items) {
      const shape = resolve(item, s.t);
      if (!shape) continue;
      ctx.save();
      if (shape.clip) {
        ctx.beginPath();
        ctx.rect(shape.clip[0], shape.clip[1], shape.clip[2], shape.clip[3]);
        ctx.clip();
      }
      ctx.globalAlpha = Math.max(0, Math.min(1, shape.opacity));
      KINDS[shape.kind](ctx, shape, s.fonts);
      ctx.restore();
    }
  }
})();
