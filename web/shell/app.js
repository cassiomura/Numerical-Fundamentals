/*
 * Numerical Fundamentals, the web version: the page's core. It shows the cover at once from the build's cover.json (the
 * bridge's own cover view, written at the build), starts the laboratory in Python behind it (worker.js runs
 * web/bridge.py in Pyodide), shows "Preparing the laboratory" with the worker's real share when a chapter is opened
 * before Python is ready, keeps the one queue of requests, hands every answer to the screen it belongs to, draws the
 * bar, keeps the reader's visit (the chapters opened, the last one), and owns what every screen shares: the tooltip,
 * the error dialog, the busy note, the live region, the layers' Esc and the phone or desktop arrangement.
 * It computes nothing of the course: every number and every picture comes from the bridge or the build.
 *
 * One global, window.NF, the interface between this file and the screens (cover.js, lab.js, code.js; web/README.md,
 * "The shell", says it in full):
 *   el(tag, attrs, ...children)   an element (attrs: class, id, text, html, dataset, on, any attribute; never style)
 *   icon(name)                    a span.icon showing icons/<name>.svg in currentColor
 *   tip(element, text, options)   the page's tooltip (options.html: the text is HTML of the bridge's own)
 *   ask(request, options)         a request queued for the worker; options.replace = kind: the latest of a kind wins
 *   settled()                     no request waits or is in flight (the answer being shown answers the last one asked)
 *   size                          null, or a function giving the figure's box {width, height, ratio} (lab.js sets it)
 *   view, texts, geometry         the latest view, its texts and its geometry
 *   screens                       {cover: {show(view), hide()}, chapter: {show(view, picture), hide()}}
 *   phone(), onLayout(fn)         the arrangement (body[data-layout] "phone" | "desktop"), and a call after it changes
 *   reducedMotion(), busy(on), announce(text), layers ([{close()}]: Esc and Back close the top one; a push on the
 *                                 base entry of the history first pushes an entry, so Back does not leave the site)
 *   error(details)                the error dialog, for a screen whose own work failed (a scene's data)
 *   rove(group)                   the roving tab stop of a group of [role="radio"] (the arrows move and choose)
 *   timings                       how long each answer took, for whoever measures (the last 200)
 *   open(number), home(), language(code)   go to a chapter, the cover, a language (before Python is ready too)
 *   visits()                      the reader's visit: {visited: [labels of the chapters opened], last: label}
 * Every request goes to the worker one at a time, in order; the answer is the whole view, drawn by the screens.
 * No framework, no build step; texts only through textContent, but for the fields web/README.md marks HTML.
 */
"use strict";
(() => {
  const BUILD = document.body.dataset.build || "";
  const STORE = "numerical-fundamentals";           // localStorage: the bridge's `persist` (the language)
  const VISITS = "numerical-fundamentals-visits";   // localStorage: the page's own, {visited: [labels], last: label}
  const BUSY_AFTER = 400;                           // milliseconds a request may take before the bar says it computes
  const TIP_DELAY = 600;                            // milliseconds the mouse rests before a tooltip shows
  const TIP_AGAIN = 400;                            // a tooltip closed this recently: the next one shows at once
  const TIP_GRACE = 300;                            // milliseconds the tooltip shown waits for the pointer crossing to it
  const TIP_WIDTH = 320;                            // pixels: the widest a tooltip grows
  const LONG_PRESS = 500;                           // milliseconds a finger rests before the tooltip of what it presses
  const SETTLE_MS = 100;                            // the viewport resized: onLayout's calls wait for it to settle
  const PHONE_WIDTH = 720, COARSE_WIDTH = 1000;     // the phone arrangement: narrower, or a coarse pointer and narrower
  const byId = (id) => document.getElementById(id);
  const motionQuery = window.matchMedia ? matchMedia("(prefers-reduced-motion: reduce)") : null;
  const coarseQuery = window.matchMedia ? matchMedia("(pointer: coarse)") : null;

  const NF = window.NF = {
    el, icon, tip: setTip, ask, settled: () => !flight && !pending.length, size: null, view: null, texts: {}, geometry: {}, screens: {},
    phone: () => document.body.dataset.layout === "phone",
    onLayout: (fn) => { if (typeof fn === "function") layoutListeners.push(fn); },
    reducedMotion: () => !!(motionQuery && motionQuery.matches),
    busy, announce, layers: [], rove, timings: [],
    open: openChapter, home: goHome, language: setLanguage, visits: () => ({ visited: visits.visited.slice(), last: visits.last }),
    error: (details) => showError(details),
  };
  NF.layers.push = function (...entries) {                           // every layer opened: Back must close it (guardBack)
    const length = Array.prototype.push.apply(this, entries);
    guardBack();
    return length;
  };
  const layoutListeners = [];

  // ---------------------------------------------------------------- DOM
  function el(tag, attrs, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(attrs || {})) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "style") throw new Error("NF.el: no style attribute (the Content-Security-Policy forbids it): use style.setProperty");
      if (key === "class") node.className = value;
      else if (key === "text") node.textContent = value;
      else if (key === "html") node.innerHTML = value;              // only a field web/README.md marks HTML (the bridge's own)
      else if (key === "dataset") Object.assign(node.dataset, value);
      else if (key === "on") for (const [event, handler] of Object.entries(value)) node.addEventListener(event, handler);
      else node.setAttribute(key, value === true ? "" : String(value));
    }
    for (const child of children.flat(Infinity)) {
      if (child === null || child === undefined || child === false) continue;
      node.append(child.nodeType ? child : document.createTextNode(String(child)));
    }
    return node;
  }

  function icon(name) {                                              // an SVG of gui/assets/icons as a mask: currentColor
    const node = el("span", { class: "icon", "aria-hidden": "true" });
    node.style.setProperty("--icon", `url("icons/${name}.svg?v=${BUILD}")`);
    return node;
  }

  // ---------------------------------------------------------------- what is kept between visits
  function load() {                                                  // only a plain object: anything else reads as nothing
    try {
      const kept = JSON.parse(localStorage.getItem(STORE) || "{}");
      return kept && typeof kept === "object" && !Array.isArray(kept) ? kept : {};
    } catch (error) {
      return {};
    }
  }

  function save(values) {
    try {
      localStorage.setItem(STORE, JSON.stringify(values));
    } catch (error) {
      /* a private window: nothing kept, everything works */
    }
  }

  // The reader's visit, the page's own (the bridge keeps no place between visits): the chapters opened, by their label
  // ("1" to "6"), and the last one. Only shown by colour and by "Continue" on the cover: nothing is ever locked.
  const visits = readVisits();
  function readVisits() {
    try {
      const kept = JSON.parse(localStorage.getItem(VISITS) || "{}") || {};
      const visited = Array.isArray(kept.visited) ? kept.visited.filter((label) => typeof label === "string") : [];
      return { visited, last: typeof kept.last === "string" ? kept.last : "" };
    } catch (error) {
      return { visited: [], last: "" };
    }
  }

  function visit(label) {
    if (!label || (visits.last === label && visits.visited.includes(label))) return;   // written only when it changes
    if (!visits.visited.includes(label)) visits.visited.push(label);
    visits.last = label;
    try {
      localStorage.setItem(VISITS, JSON.stringify(visits));
    } catch (error) {
      /* a private window: the visit is kept for this page only */
    }
  }

  // ---------------------------------------------------------------- the arrangement: phone or desktop
  function arrangement() {
    const width = window.innerWidth;
    return width < PHONE_WIDTH || (coarseQuery && coarseQuery.matches && width < COARSE_WIDTH) ? "phone" : "desktop";
  }

  let settleTimer = 0, layoutFrame = 0, lastSize = "";
  function relayout() {
    const layout = arrangement();
    const changed = document.body.dataset.layout !== layout;
    if (changed) document.body.dataset.layout = layout;
    cancelAnimationFrame(layoutFrame);
    layoutFrame = requestAnimationFrame(() => { if (NF.view) drawBar(NF.view, true); });
    const size = window.innerWidth + "x" + window.innerHeight + layout;
    if (!changed && size === lastSize) return;
    lastSize = size;
    clearTimeout(settleTimer);
    settleTimer = setTimeout(() => {
      for (const fn of layoutListeners) {
        try {
          fn(layout);
        } catch (error) {
          showError(trace(error));
        }
      }
    }, SETTLE_MS);
  }
  document.body.dataset.layout = arrangement();
  lastSize = window.innerWidth + "x" + window.innerHeight + document.body.dataset.layout;
  window.addEventListener("resize", relayout);
  if (window.ResizeObserver) {                                       // the bar's room, once laid out (a resize may come first)
    new ResizeObserver(() => {
      cancelAnimationFrame(layoutFrame);
      layoutFrame = requestAnimationFrame(() => { if (NF.view) drawBar(NF.view, true); });
    }).observe(byId("bar"));
  }
  if (coarseQuery && coarseQuery.addEventListener) coarseQuery.addEventListener("change", relayout);

  // ---------------------------------------------------------------- the worker and its queue
  let worker = null;
  let ready = false;                                                 // Python is ready: the requests go
  let booted = false;                                                // the bridge answered boot: its views are on screen
  let waiting = null;                                                // the bar's chapter asked for before boot answered
  let localViews = null;                                             // cover.json: the cover's view per language
  let localLanguage = "en";                                          // the language of the page before boot answered
  let pending = [];                                                  // [{request, replace, navigation}] in order
  let flight = null;                                                 // {id, op, at, navigation}
  let nextId = 1;

  function ask(request, options) {
    queue(request, (options && options.replace) || null, false);
  }

  // navigation: the request answers the address (Back, Forward, a hash typed, a chapter linked to): its answer pushes
  // no address of its own (see "the address" below)
  function queue(request, replace, navigation) {
    if (!request || typeof request !== "object" || typeof request.op !== "string") return;
    if (replace) pending = pending.filter((item) => item.replace !== replace);   // the latest of its kind wins
    pending.push({ request: Object.assign({}, request), replace, navigation: !!navigation });
    pump();
  }

  function pump() {
    if (flight || !ready || !pending.length) return;
    const { request, navigation } = pending.shift();
    if (request.size === undefined && typeof NF.size === "function") {
      let size = null;
      try {
        size = NF.size();
      } catch (error) {
        showError(trace(error));
      }
      if (size) request.size = size;
    }
    flight = { id: nextId++, op: request.op, at: performance.now(), navigation };
    busy(true);
    worker.postMessage({ type: "ask", id: flight.id, request });
  }

  function received(message) {
    if (!flight || message.id !== flight.id) return;                 // only the answer to the request in flight
    busy(false);
    const done = flight;
    flight = null;
    const pixels = message.pixels instanceof ArrayBuffer ? message.pixels : null;
    NF.timings.push({ op: done.op, ms: Math.round(performance.now() - done.at), worker: message.timing, pixels: !!pixels });
    if (NF.timings.length > 200) NF.timings.shift();
    if (typeof message.text !== "string") {
      if (booted) showError(message.error || "");
      else failed(message.error || "");                            // the boot itself failed: the loading screen says so
    } else {
      let view = null, meta = {};
      try {
        view = JSON.parse(message.text);
        meta = JSON.parse(message.meta || "{}") || {};
      } catch (error) {
        showError(trace(error));
      }
      if (view && typeof view === "object" && done.op === "boot" && !booted) {
        booted = true;
        cancelAnimationFrame(meter.frame);
        if (waiting || (localViews && view.language !== localLanguage)) {          // a chapter or another language is on its way: not the cover
          adopt(view);
          view = null;
        }
      }
      if (view && typeof view === "object") {
        try {
          show(view, { pixels, meta });
          follow(done);
        } catch (error) {                                            // a view the page cannot show: said, and the queue goes on
          showError(view.error || trace(error));
        }
      }
    }
    pump();
  }

  // ---------------------------------------------------------------- an answer: the view to the screens
  // local: a view of cover.json (before boot answered), never kept as the bridge's persist
  function show(view, picture, local) {
    const before = NF.view ? placeOf(NF.view) + "/" + NF.view.surface : null;
    adopt(view, local);
    if (before !== null && before !== placeOf(view) + "/" + view.surface && NF.scene) NF.scene.close(true);  // another screen
    if (!local) waiting = null;
    const heading = view.surface !== "cover" && view.chapter && view.chapter.title;
    if (view.app) document.title = heading ? heading + " · " + view.app : view.app;
    reveal();
    if (view.surface !== "cover" && view.chapter) visit(String(view.chapter.label));
    drawBar(view);
    const cover = view.surface === "cover";
    byId("cover").hidden = !cover;
    byId("chapter").hidden = cover;
    call(cover ? "chapter" : "cover", "hide");
    if (cover) call("cover", "show", view);
    else call("chapter", "show", view, picture);
    if (view.error) showError(view.error);
    if (!linkedOnce) {
      linkedOnce = true;
      linked();
    }
  }

  function adopt(view, local) {                                      // the latest view, its words and numbers
    NF.view = view;
    NF.texts = view.texts || {};
    NF.geometry = view.geometry || {};
    if (!local && view.persist && typeof view.persist === "object") save(view.persist);
    document.documentElement.lang = view.language === "pt_BR" ? "pt-BR" : "en";
  }

  let linkedOnce = false, revealed = false;
  function reveal() {                                                // the page instead of the loading screen
    const loading = byId("loading");
    loading.hidden = true;
    loading.classList.remove("preparing");
    document.body.classList.remove("preparing");
    byId("app").hidden = false;
    if (!revealed) {
      revealed = true;
      console.info("Numerical Fundamentals: first view", Math.round(performance.now()), "ms after the page began");
    }
  }

  // ---------------------------------------------------------------- going somewhere: before and after Python is ready
  // After boot every move is a request. Before it the cover is cover.json's: a chapter asked for shows "Preparing the
  // laboratory" (the loading screen under the bar, with the chapter's name) and its request waits in the queue, sent
  // right after boot (whose cover is then not shown); the cover or another language are the page's own until then.
  function openChapter(number, options) {
    const navigation = !!(options && options.navigation);
    const chapter = NF.view && NF.view.bar && NF.view.bar.chapters.find((item) => item.number === number);
    if (!chapter) return;
    if (booted) {
      queue({ op: "open", chapter: number, size: null }, null, navigation);
      return;
    }
    waiting = chapter;
    pending = pending.filter((item) => item.request.op !== "open" && item.request.op !== "home");
    queue({ op: "open", chapter: number, size: null }, null, true);
    if (!navigation) write(String(chapter.label), true);
    prepare();
  }

  function goHome(options) {
    const navigation = !!(options && options.navigation);
    if (booted) {
      queue({ op: "home" }, null, navigation);
      return;
    }
    if (!waiting) return;
    waiting = null;
    pending = pending.filter((item) => item.request.op !== "open" && item.request.op !== "home");
    if (localViews) show(localViews[localLanguage], null, true);
    if (!navigation) write("", true);
  }

  function setLanguage(code) {
    if (booted) {
      ask({ op: "language", language: code });
      return;
    }
    const local = localViews && localViews[code];
    if (!local || code === localLanguage) return;
    localLanguage = code;
    save(Object.assign(load(), { language: code }));             // boot reads it, if it is not sent yet
    boot = bootTexts[code] || {};
    if (ready) {                                                     // boot went in the old language: this follows it at once
      pending = pending.filter((item) => item.replace !== "language");
      pending.unshift({ request: { op: "language", language: code }, replace: "language", navigation: false });
    }
    if (waiting) {
      adopt(local, true);
      waiting = local.bar.chapters.find((item) => item.number === waiting.number) || waiting;
      prepare();
    } else {
      show(local, null, true);
    }
  }

  function prepare() {                                               // "Preparing the laboratory", under the bar
    call("cover", "hide");
    call("chapter", "hide");
    byId("cover").hidden = true;
    byId("chapter").hidden = true;
    byId("app").hidden = false;
    if (NF.view && NF.view.app) document.title = waiting.title + " · " + NF.view.app;
    drawBar(NF.view);
    const loading = byId("loading");
    loading.classList.add("preparing");
    loading.classList.remove("waiting");
    document.body.classList.add("preparing");
    const kicker = byId("loading-kicker");
    kicker.textContent = waiting.label + " · " + waiting.title;
    kicker.hidden = false;
    byId("loading-title").textContent = bootText("web.preparing");
    byId("loading-stage").textContent = bootText("web.loading_python");
    const step = byId("loading-step");
    if (meter.step && meter.steps) step.textContent = stepText(meter.step, meter.steps);
    loading.hidden = false;
  }

  function call(name, method, ...args) {                             // a screen that throws never stops the page
    const screen = NF.screens[name];
    if (!screen || typeof screen[method] !== "function") return;
    try {
      screen[method](...args);
    } catch (error) {
      showError(trace(error));
    }
  }

  function trace(error) {
    return String(error && error.stack ? error.stack : error);
  }

  // ---------------------------------------------------------------- the address: Back, a reload, a link to a chapter
  // The cover is the page's own address (no hash), a chapter is #/<n>, n its label in the bar ("1" to "6"). The entry
  // the page opened on becomes the cover's (the base, under which Back leaves the site); a chapter the address asked
  // for is opened after boot and pushed over it, so Back from a chapter linked to lands on the cover. Every answer that
  // puts the page in another place pushes that place's address, but for the answers to the address itself (Back,
  // Forward, a hash typed by hand). Back with a layer open (the About sheet, the layer apart, a code sheet, a note)
  // closes that layer instead and pushes the place again, so the chapter stays; a layer opened on the base entry pushes an
  // entry of its own first (guardBack), so Back closes it there too instead of leaving the site. A reload keeps the hash: the entry
  // this page pushed stays where it is, its chapter opened again after boot.
  const ENTRY = "numerical-fundamentals";                         // history.state of the entries this page writes
  let known = location.href;                                         // the address last seen or written
  let asked = "";                                                    // the chapter's label the address asked for at the start

  function placeOfHash(hash) {                                       // "#/3" -> "3"; no hash, or another one, -> ""
    const found = /^#\/(\w+)$/.exec(hash || "");
    return found ? found[1] : "";
  }

  function placeOf(view) {                                           // the view's place: "" the cover, else its chapter's label
    if (waiting) return String(waiting.label);
    if (!view || view.surface === "cover") return "";
    const current = view.bar && view.bar.chapters.find((chapter) => chapter.current);
    return String((view.chapter && view.chapter.label) || (current && current.label) || "");
  }

  function chapterOf(label, view) {                                  // the bar's chapter of that label, or null
    return (label && view && view.bar && view.bar.chapters.find((chapter) => String(chapter.label) === label)) || null;
  }

  function write(place, push, base) {
    const address = location.pathname + location.search + (place ? "#/" + place : "");
    const state = { page: ENTRY, place, base: !!base };
    try {
      if (push) history.pushState(state, "", address);
      else history.replaceState(state, "", address);
    } catch (error) {
      /* a page that may not write its history (a sandbox): Back leaves it, everything else works */
    }
    known = location.href;
  }

  function guardBack() {                                            // NF.layers.push: on the base, an entry to come back to
    const entry = history.state;
    if (entry && typeof entry === "object" && entry.page === ENTRY && entry.base) write(placeOf(NF.view), true);
  }

  function startAddress() {
    asked = placeOfHash(location.hash);
    const entry = history.state;
    const ours = !!(entry && typeof entry === "object" && entry.page === ENTRY && !entry.base);
    if (!ours) write("", false, true);                               // a reload of a pushed entry keeps it (the base is under it)
  }

  function linked() {                                                // the first view: the chapter the address asked for
    const chapter = chapterOf(asked, NF.view);
    if (chapter) openChapter(chapter.number, { navigation: placeOfHash(location.hash) === asked });
    else if (location.hash) write("", false);
  }

  function follow(done) {                                            // an answer moved the page: its address
    if (!NF.view || (flight && flight.navigation) || pending.some((item) => item.navigation)) return;
    const place = placeOf(NF.view);
    if (place === placeOfHash(location.hash) && (place || !location.hash)) return;
    write(place, !(done && done.navigation));
  }

  function navigated(event) {                                        // popstate, and hashchange (a hash typed by hand)
    if (location.href === known && (!NF.layers.length || event.type === "hashchange")) return;  // a popstate's hashchange, an address written here
    const same = location.href === known;                            // Back from the entry a layer gave itself (guardBack)
    known = location.href;
    if (!NF.view) {
      asked = placeOfHash(location.hash);
      return;
    }
    hideTip();
    const top = NF.layers.pop();
    if (top) {
      try {
        top.close();
      } catch (error) {
        showError(trace(error));
      }
      if (!same) write(placeOf(NF.view), true);
      return;
    }
    const chapter = chapterOf(placeOfHash(location.hash), NF.view);
    if ((chapter ? String(chapter.label) : "") === placeOf(NF.view)) {
      follow({ navigation: true });                                  // already there: an address that names nothing is the cover's
      return;
    }
    if (chapter) openChapter(chapter.number, { navigation: true });
    else goHome({ navigation: true });
  }
  window.addEventListener("popstate", navigated);
  window.addEventListener("hashchange", navigated);

  // ---------------------------------------------------------------- the busy note, the live region
  // On a desktop the note sits in the bar; a phone draws a sweeping line instead, outside the page (#app is a stacking
  // context of its own) so that it shows over the layers too: under the bar, or at the top edge while a layer is open.
  const busyLine = el("div", { class: "busy-line", "aria-hidden": "true" });
  document.body.append(busyLine);
  let busyTimer = 0;
  function busy(on) {
    clearTimeout(busyTimer);
    const note = byId("busy");
    if (on) {
      busyTimer = setTimeout(() => {
        document.body.classList.add("busy");
        byId("screen").setAttribute("aria-busy", "true");
        if (note) note.classList.add("shown");
        busyLine.classList.toggle("over", NF.layers.length > 0);
        if (!byId("app").hidden) busyLine.classList.add("shown");           // not over the loading screen
      }, BUSY_AFTER);
    } else {
      document.body.classList.remove("busy");
      byId("screen").removeAttribute("aria-busy");
      if (note) note.classList.remove("shown");
      busyLine.classList.remove("shown");
    }
  }

  const live = el("div", { class: "visually-hidden", id: "announce", "aria-live": "polite", "aria-atomic": "true" });
  document.body.append(live);
  function announce(text) {                                          // the same words twice are said twice
    live.textContent = "";
    requestAnimationFrame(() => { live.textContent = String(text || ""); });
  }

  // ---------------------------------------------------------------- the bar
  // 48 px: the application's mark and name (the cover), the six chapters as pills in a chapter (each its number and
  // short name, a small square marking the visited ones, the current one tinted with its whole title), the busy note
  // and the language, a group of two options (PT | EN). The names the row holds are measured (fitBar). On the cover
  // only the mark, the name and the language. On a phone in a chapter: the mark, the chapters by number (the current
  // one by its short name where it fits), the language as a compact native box; on a phone's cover the name and the
  // two options.
  let barSignature = "";
  function drawBar(view, refit) {
    if (!view || !view.bar) return;
    const bar = byId("bar");
    const phone = NF.phone();
    const model = barModel(view);
    const signature = JSON.stringify([model, view.app, view.texts && view.texts.chapters, view.texts && view.texts.busy, phone,
                                      visits.visited]);
    if (signature !== barSignature || !bar.childElementCount) {
      barSignature = signature;
      buildBar(bar, view, model, phone);
      refit = true;
    }
    if (refit) fitBar(bar, phone);
  }

  function barModel(view) {                                          // the view's bar, or the chapter being prepared
    const cover = !waiting && view.surface === "cover";
    const chapters = view.bar.chapters.map((chapter) => Object.assign({}, chapter,
      { current: waiting ? chapter.number === waiting.number : !cover && chapter.current }));
    return { cover, home: view.bar.home, chapters, language: view.bar.language };
  }

  function buildBar(bar, view, model, phone) {
    const focused = document.activeElement;
    const focusKey = focused && bar.contains(focused) ? (focused.dataset.chapter || focused.dataset.part || "") : null;
    if (phone && !model.cover) {
      phoneChapterBar(bar, view, model);
      if (focusKey !== null) {
        const again = bar.querySelector(focusKey ? `[data-part="${focusKey}"]` : "button");
        if (again) again.focus({ preventScroll: true });
      }
      return;
    }
    const brand = el("button", { class: "brand bar-button", type: "button", dataset: { part: "home" },
                                 "aria-current": model.cover ? "page" : null,
                                 on: { click: () => { if (!model.cover) goHome(); } } },
                     el("img", { class: "brand-mark", src: `icons/mark.svg?v=${BUILD}`, alt: "", width: 22, height: 22 }),
                     el("span", { class: "brand-name", text: view.app || "" }));
    setTip(brand, model.home.tip);
    const parts = [brand];
    if (!model.cover) {
      const nav = el("nav", { class: "chapters", "aria-label": (view.texts && view.texts.chapters) || null });
      for (const chapter of model.chapters) {
        const seen = visits.visited.includes(String(chapter.label));
        const pill = el("button", { class: "pill bar-button" + (chapter.current ? " current" : "") + (seen ? " visited" : ""), type: "button",
                                    dataset: { chapter: String(chapter.number), title: chapter.title, brief: chapter.brief,
                                               heading: chapter.tip },
                                    "aria-current": chapter.current ? "page" : null,
                                    on: { click: () => { if (!chapter.current) openChapter(chapter.number); } } },
                         el("span", { class: "pill-dot", "aria-hidden": "true" }),
                         el("span", { class: "pill-number", text: String(chapter.label) }),
                         el("span", { class: "pill-name", text: chapter.brief }));
        setTip(pill, chapter.tip);
        nav.append(pill);
      }
      parts.push(nav);
    }
    const note = el("span", { class: "busy-note", id: "busy", "aria-hidden": "true", text: (view.texts && view.texts.busy) || "" });
    if (document.body.classList.contains("busy")) note.classList.add("shown");
    parts.push(el("span", { class: "bar-spring" }), note,
               phone && !model.cover ? languageBox(model.language) : languageGroup(model.language));
    bar.replaceChildren(...parts);
    bar.classList.toggle("on-cover", model.cover);
    bar.classList.remove("on-chapter");
    if (focusKey !== null) {
      const again = bar.querySelector(focusKey ? `[data-chapter="${focusKey}"], [data-part="${focusKey}"]` : "button");
      if (again) again.focus({ preventScroll: true });
    }
  }

  // A phone's chapter (the approved bench of 2.0): back to the cover, the chapter's number and title, then the slot
  // where lab.js puts its two icons ("How it works", View code). The chapters and the language are the cover's.
  function phoneChapterBar(bar, view, model) {
    const current = model.chapters.find((chapter) => chapter.current) || {};
    const back = el("button", { class: "bar-back bar-button", type: "button", dataset: { part: "home" }, "aria-label": model.home.label,
                                on: { click: () => goHome() } }, icon("back"));
    setTip(back, model.home.tip);
    const title = el("p", { class: "bar-chapter" }, el("span", { class: "bar-chapter-number", text: String(current.label || "") }),
                     el("span", { class: "bar-chapter-name", text: current.title || "" }));
    const slot = el("span", { class: "bar-lab", hidden: true });
    bar.replaceChildren(back, title, slot);
    bar.classList.remove("on-cover");
    bar.classList.add("on-chapter");
  }

  function languageGroup(language) {                                 // PT | EN: a radiogroup (NF.rove gives its keys)
    const options = [...language.options].sort((a, b) => (b.code === "pt_BR") - (a.code === "pt_BR"));   // the course's own first
    const group = el("div", { class: "languages", role: "radiogroup", "aria-label": language.label },
                     options.map((option) => el("button", {
                       class: "language-option", type: "button", role: "radio", dataset: { part: "language-" + option.code },
                       "aria-checked": option.code === language.current ? "true" : "false", "aria-label": option.name,
                       lang: option.code === "pt_BR" ? "pt-BR" : "en",
                       on: { click: () => { if (option.code !== language.current) setLanguage(option.code); } } },
                     shortCode(option.code))));
    rove(group);
    return group;
  }

  function languageBox(language) {                                   // a phone's chapter: the system's own list, by its code
    const select = el("select", { class: "language-select", "aria-label": language.label, dataset: { part: "language" },
                                  on: { change: (event) => setLanguage(event.target.value) } },
                      language.options.map((option) => el("option", { value: option.code, text: option.name,
                                                                        lang: option.code === "pt_BR" ? "pt-BR" : "en",
                                                                        selected: option.code === language.current })));
    select.value = language.current;
    setTip(select, language.label);
    return el("span", { class: "language" },
              el("span", { class: "language-names", "aria-hidden": "true" }, el("span", { class: "shown", text: shortCode(language.current) })),
              el("span", { class: "caret", "aria-hidden": "true" }), select);
  }

  function shortCode(code) {                                        // "pt_BR" -> "PT": a language's code, not a word
    return String(code).split("_")[0].toUpperCase();
  }

  // What the row holds, in this order of preference (the first that fits, measured on the row as laid out): the name
  // beside the mark, the current chapter's whole title, the others' short names; then shorter forms down to numbers
  // alone (a number alone is named by the chapter's heading). A phone: the chapters by number, the current one by its
  // short name where it fits; the name beside the mark only on the cover.
  const FORMS = [[true, "title", "brief"], [true, "brief", "brief"], [false, "title", "brief"], [false, "brief", "brief"],
                 [false, "brief", ""], [false, "", ""]];
  const PHONE_FORMS = [[false, "brief", ""], [false, "", ""]];
  const COVER_FORMS = [[true, "", ""], [false, "", ""]];

  function fitBar(bar, phone) {
    const brand = bar.querySelector(".brand");
    if (!brand) return;
    const pills = [...bar.querySelectorAll(".pill")];
    const nav = bar.querySelector(".chapters");                      // a phone's row shrinks it: its own overflow counts
    const name = (pill, form) => {
      const text = form ? pill.dataset[form] : "";
      const span = pill.querySelector(".pill-name");
      if (span.textContent !== text) span.textContent = text;
      if (text) pill.removeAttribute("aria-label");
      else pill.setAttribute("aria-label", pill.dataset.heading);
    };
    const forms = bar.classList.contains("on-cover") ? COVER_FORMS : phone ? PHONE_FORMS : FORMS;
    for (const [words, current, others] of forms) {
      brand.classList.toggle("bare", !words);
      if (words) brand.removeAttribute("aria-label");
      else brand.setAttribute("aria-label", brand.textContent);
      for (const pill of pills) name(pill, pill.classList.contains("current") ? current : others);
      if (bar.scrollWidth <= bar.clientWidth + 0.5 && (!nav || nav.scrollWidth <= nav.clientWidth + 0.5)) return;
    }
  }

  // The arrows move along the mark and the chapters (Tab reaches each too); Home and End go to the row's ends.
  document.addEventListener("keydown", (event) => {
    const bar = byId("bar");
    const button = event.target.closest && event.target.closest(".bar-button");
    if (!button || !bar.contains(button) || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const buttons = [...bar.querySelectorAll(".bar-button")];
    const at = buttons.indexOf(button);
    const to = { ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: buttons.length - 1 }[event.key];
    if (to === undefined) return;
    event.preventDefault();
    buttons[(to + buttons.length) % buttons.length].focus();
  });

  // ---------------------------------------------------------------- a group of options: one tab stop, the arrows choose
  // For whoever draws a [role="radiogroup"] of [role="radio"] buttons: rove(group) gives the chosen option the group's
  // one tab stop; the arrows (and Home, End) move along the group and click what they reach, unless the group's own
  // handler already took the key (event.defaultPrevented).
  const OPTION = '[role="radio"]', GROUP = '[role="radiogroup"]';
  function optionsOf(group) {
    return [...group.querySelectorAll(OPTION)].filter((option) => !option.hidden && option.closest(GROUP) === group);
  }

  function rove(group) {
    if (!group) return;
    const options = optionsOf(group);
    const chosen = options.find((option) => option.getAttribute("aria-checked") === "true");
    for (const option of options) option.tabIndex = option === (chosen || options[0]) ? 0 : -1;
  }

  document.addEventListener("keydown", (event) => {
    if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const option = event.target.closest && event.target.closest(OPTION);
    const group = option && option.closest(GROUP);
    if (!group) return;
    const options = optionsOf(group);
    const at = options.indexOf(option);
    const to = { ArrowRight: at + 1, ArrowDown: at + 1, ArrowLeft: at - 1, ArrowUp: at - 1, Home: 0, End: options.length - 1 }[event.key];
    if (to === undefined || at < 0) return;
    event.preventDefault();
    const next = options[(to + options.length) % options.length];
    if (next === option) return;
    next.focus({ preventScroll: true });
    if (next.getAttribute("aria-disabled") !== "true") next.click();
  });

  // ---------------------------------------------------------------- tooltips
  // The window's tooltips: the mouse rests TIP_DELAY (none to wait along a row once one was shown), the keyboard's focus
  // shows it at once, a finger's long press shows it (touch has no hover). WCAG 1.4.13: it stays while the pointer is on
  // it or crosses to it, and Esc hides it. The same words are the element's accessible description, unless they are
  // already its name or its text.
  const tip = byId("tip");
  let tipTimer = 0, tipOwner = null, pointerAt = null, touchedAt = -Infinity, leaveTimer = 0, tipClosedAt = -Infinity;
  let press = null;
  const NO_PRESS = "canvas, input, select, textarea";

  function setTip(node, text, options) {
    if (!node) return;
    const html = !!(options && options.html);
    if (!text) {
      delete node.dataset.tip;
      delete node.dataset.tipHtml;
      node.removeAttribute("aria-description");
      return;
    }
    node.dataset.tip = text;
    if (html) node.dataset.tipHtml = "true";
    else delete node.dataset.tipHtml;
    const words = html ? new DOMParser().parseFromString(String(text), "text/html").body.textContent : String(text);
    const said = words && words !== node.getAttribute("aria-label") && words !== node.textContent.trim();
    if (said) node.setAttribute("aria-description", words);
    else node.removeAttribute("aria-description");
    if (tipOwner === node && !tip.hidden) showTipOf(node, true, true);
  }

  function showTipOf(node, keyboard, instant) {
    const words = node && node.dataset.tip;
    if (!words || !node.isConnected) return;
    clearTimeout(leaveTimer);
    tipOwner = node;
    if (node.dataset.tipHtml === "true") tip.innerHTML = words;      // NF.tip(..., {html: true}): a field marked HTML
    else tip.textContent = words;
    tip.classList.toggle("instant", !!instant);
    tip.style.setProperty("max-width", Math.min(TIP_WIDTH, window.innerWidth - 16) + "px");
    tip.style.setProperty("left", "0px");
    tip.style.setProperty("top", "0px");
    tip.hidden = false;
    let box = node.getBoundingClientRect();
    if (box.height > 120 && pointerAt && !keyboard) {
      box = { left: pointerAt.x - 1, top: pointerAt.y - 12, bottom: pointerAt.y + 14, width: 2, height: 26 };
    }
    const room = tip.getBoundingClientRect();
    const left = Math.min(Math.max(8, box.left + box.width / 2 - room.width / 2), window.innerWidth - room.width - 8);
    let top = box.bottom + 8;
    if (top + room.height > window.innerHeight - 8) top = Math.max(8, box.top - room.height - 8);
    tip.style.setProperty("left", Math.round(left) + "px");
    tip.style.setProperty("top", Math.round(top) + "px");
  }

  function hideTip() {
    clearTimeout(tipTimer);
    clearTimeout(leaveTimer);
    if (!tip.hidden) tipClosedAt = performance.now();
    tip.hidden = true;
    tipOwner = null;
  }

  function endPress() {
    if (press) clearTimeout(press.timer);
    press = null;
  }

  document.addEventListener("pointermove", (event) => {
    pointerAt = { x: event.clientX, y: event.clientY };
    if (press && Math.hypot(event.clientX - press.x, event.clientY - press.y) > 10) {
      const shown = press.shown;
      endPress();
      if (shown) hideTip();
    }
  }, { passive: true, capture: true });

  document.addEventListener("pointerover", (event) => {
    if (event.pointerType !== "mouse") return;
    clearTimeout(tipTimer);
    if (tip.contains(event.target)) { clearTimeout(leaveTimer); return; }
    const node = event.target.closest && event.target.closest("[data-tip]");
    if (node && node === tipOwner) { clearTimeout(leaveTimer); return; }
    const shown = !tip.hidden;
    if (shown && (!node || node.contains(tipOwner))) {
      clearTimeout(leaveTimer);
      leaveTimer = setTimeout(() => { hideTip(); if (node && node.isConnected) showTipOf(node, false, true); }, TIP_GRACE);
      return;
    }
    if (!node) return;
    if (shown || performance.now() - tipClosedAt < TIP_AGAIN) { showTipOf(node, false, true); return; }
    tipTimer = setTimeout(() => showTipOf(node), TIP_DELAY);
  });

  document.addEventListener("pointerdown", (event) => {
    if (event.pointerType !== "mouse") touchedAt = performance.now();
    if (!tip.contains(event.target)) hideTip();
    endPress();
    if (event.pointerType === "mouse" || !event.target.closest || event.target.closest(NO_PRESS)) return;
    const node = event.target.closest("[data-tip]");
    if (!node) return;
    const at = { node, x: event.clientX, y: event.clientY, shown: false };
    at.timer = setTimeout(() => {
      if (press !== at || !node.isConnected) return;
      pointerAt = { x: at.x, y: at.y };
      showTipOf(node);
      at.shown = true;
    }, LONG_PRESS);
    press = at;
  }, true);

  function released() {                                              // a long press's tooltip goes, and its click does nothing
    const at = press;
    endPress();
    if (!at || !at.shown) return;
    hideTip();
    const swallow = (click) => { click.preventDefault(); click.stopPropagation(); };
    document.addEventListener("click", swallow, { capture: true, once: true });
    setTimeout(() => document.removeEventListener("click", swallow, { capture: true }), 400);
  }
  document.addEventListener("pointerup", released, true);
  document.addEventListener("pointercancel", released, true);
  document.addEventListener("contextmenu", (event) => { if (press) event.preventDefault(); }, true);

  document.addEventListener("focusin", (event) => {
    const node = event.target.closest && event.target.closest("[data-tip]");
    const keyboard = event.target.matches && event.target.matches(":focus-visible");
    if (node && keyboard && performance.now() - touchedAt > 800) showTipOf(node, true);
    else hideTip();
  });
  document.addEventListener("focusout", (event) => { if (event.target === tipOwner) hideTip(); });
  document.addEventListener("scroll", () => { hideTip(); endPress(); }, true);

  // ---------------------------------------------------------------- the keys of the page
  // Esc: the tooltip, then the top layer (the About sheet, the layer apart, a phone's code sheet: whoever opened it
  // pushed {close()} on NF.layers). Alt+Home: the cover (the window's shortcut). The laboratories' keys are lab.js's.
  document.addEventListener("keydown", (event) => {
    if (dialog.open) return;                                        // the error dialog closes itself on Esc
    if (event.key === "Escape") {
      hideTip();
      const top = NF.layers.pop();
      if (top) {
        event.preventDefault();
        try {
          top.close();
        } catch (error) {
          showError(trace(error));
        }
      }
      return;
    }
    if (event.altKey && !event.ctrlKey && !event.metaKey && event.key === "Home" && NF.view && !NF.layers.length) {
      event.preventDefault();
      goHome();
    }
  });

  // ---------------------------------------------------------------- errors
  // The window's log is the page's dialog: what went wrong in a sentence, the technical text behind "Details" (its
  // text only, never markup), a button that closes it; the page goes on.
  const dialog = byId("dialog");
  function showError(details) {
    console.error(details);
    const texts = NF.texts || {};
    const close = el("button", { class: "quiet-button", type: "button", on: { click: () => dialog.close() } }, texts.close || "×");
    const parts = [el("p", { class: "dialog-text", id: "dialog-text", text: texts.error || bootText("web.loading_failed") })];
    if (details) parts.push(el("details", { class: "dialog-details" }, el("summary", { text: texts.error_details || "…" }),
                               el("pre", { text: String(details) })));
    parts.push(el("div", { class: "dialog-row" }, close));
    dialog.setAttribute("aria-labelledby", "dialog-text");
    dialog.replaceChildren(...parts);
    if (!dialog.open) {
      try {
        dialog.showModal();
      } catch (error) {
        dialog.setAttribute("open", "");
      }
    }
    close.focus();
  }

  // ---------------------------------------------------------------- the loading screen
  let bootTexts = {};                                                // texts.json: the words before Python runs, per language
  let boot = {};                                                     // ... in the language on screen
  function bootText(key) {
    return boot[key] || "";
  }

  function firstLanguage() {                                         // the language kept, else the browser's (as boot does)
    const kept = load().language;
    if (kept === "en" || kept === "pt_BR") return kept;
    return String(navigator.language || "").toLowerCase().startsWith("pt") ? "pt_BR" : "en";
  }

  // The worker says where each stage of the start begins (fraction), where the next one begins (next) and how long it
  // usually takes (expected, ms). Within a stage the fill creeps toward the next stage's share, slower and slower, and
  // never reaches it (a stage longer than usual still moves); with reduced motion it jumps from stage to stage. "Step n
  // of N" changes once per stage (a live region: the stages are said, not the percentages).
  const CREEP_SHARE = 0.9;                                           // of the way to the next stage: the most a stage creeps
  // A stage with no word from the worker for STALL ms has stalled (a download that never answers, or a slow one): the
  // loading screen says so and offers to try again, and goes on waiting: a later stage, or ready, takes the words away.
  const STALL = 120000;
  const meter = { value: 0, frame: 0, step: 0, steps: 0, stall: 0, stalled: false, failed: false };
  const share = (value) => Math.min(Math.max(Number(value) || 0, 0), 1);

  function draw(value) {                                             // never backwards
    meter.value = Math.max(meter.value, share(value));
    byId("loading-fill").style.setProperty("transform", `scaleX(${meter.value.toFixed(4)})`);
    const percent = Math.round(100 * meter.value) + " %";
    const node = byId("loading-percent");
    if (node.textContent !== percent) node.textContent = percent;
  }

  function progress(message) {
    if (meter.failed) return;
    cancelAnimationFrame(meter.frame);
    clearTimeout(meter.stall);
    stalled(false);
    meter.stall = setTimeout(() => stalled(true), STALL);
    const fraction = share(message.fraction);
    draw(fraction);
    const step = Number(message.step) || 0, steps = Number(message.steps) || 0;
    if (step && steps && step !== meter.step) {
      meter.step = step;
      meter.steps = steps;
      byId("loading-step").textContent = stepText(step, steps);
    }
    const next = share(message.next);
    if (NF.reducedMotion() || !(next > fraction)) return;
    const from = meter.value, cap = fraction + CREEP_SHARE * (next - fraction);
    const lasts = Math.max(Number(message.expected) || 2000, 200) / 2, begun = performance.now();
    if (cap <= from) return;
    const creep = (now) => {
      draw(from + (cap - from) * (1 - Math.exp(-(now - begun) / lasts)));    // an ease-out that slows toward the cap
      meter.frame = cap - meter.value > 0.0005 ? requestAnimationFrame(creep) : 0;
    };
    meter.frame = requestAnimationFrame(creep);
  }

  function stepText(step, steps) {                                   // "Step 2 of 5"
    return bootText("web.loading_step").replace("{n}", String(step)).replace("{total}", String(steps));
  }

  function stalled(on) {                                            // no word for STALL ms: said, the download goes on
    if (meter.failed || on === meter.stalled) return;
    meter.stalled = on;
    const box = byId("loading-error"), retry = byId("loading-retry");
    box.textContent = on ? bootText("web.loading_stalled").replace("{seconds}", String(STALL / 1000)) : "";
    box.hidden = !on;
    retry.textContent = bootText("web.retry");
    retry.hidden = !on;
    retry.onclick = on ? () => location.reload() : null;
  }

  function failed(error) {
    if (meter.failed) return;                                        // said once (the worker may fail after the stall)
    meter.failed = true;
    cancelAnimationFrame(meter.frame);
    clearTimeout(meter.stall);
    const box = byId("loading-error");
    box.textContent = bootText("web.loading_failed") + (error ? "\n" + error : "");
    box.hidden = false;
    const retry = byId("loading-retry");
    retry.textContent = bootText("web.retry");
    retry.hidden = false;
    retry.addEventListener("click", () => location.reload(), { once: true });
    byId("loading").classList.add("failed");
  }

  function start() {
    if (!waiting) byId("loading-title").textContent = bootText("web.loading");
    if (typeof WebAssembly !== "object" || typeof Worker !== "function") {
      const box = byId("loading-error");
      box.textContent = bootText("web.unsupported");
      box.hidden = false;
      byId("loading").classList.add("failed");
      return;
    }
    byId("loading-stage").textContent = bootText("web.loading_python");
    progress({ fraction: 0.01 });
    worker = new Worker("worker.js?v=" + encodeURIComponent(BUILD));
    worker.onmessage = (event) => {
      const message = event.data || {};
      if (message.type === "progress") progress(message);
      else if (message.type === "failed") failed(message.error);
      else if (message.type === "reply") received(message);
      else if (message.type === "ready") {
        progress({ fraction: 0.97 });
        clearTimeout(meter.stall);
        stalled(false);
        console.info("Numerical Fundamentals: Python ready", message.timing);
        ready = true;
        pending.unshift({ request: { op: "boot", saved: Object.assign(load(), { language: localLanguage }),   // the language on screen, kept or not
                                      language: navigator.language || "en", motion: !NF.reducedMotion() },
                          replace: null, navigation: false });
        pump();
      }
    };
    worker.onerror = (event) => {
      const said = (event && event.message) || "worker";
      if (flight) {
        flight = null;
        busy(false);
      }
      if (booted) {
        showError(said);
        pump();                                                      // the requests waiting behind the lost one
      }
      else failed(said);
    };
    worker.postMessage({ type: "start", build: BUILD });
  }

  // The start: the words of the loading screen and the cover's views come together; the cover shows at once (and the
  // chapter the address asks for, preparing), then Python starts behind it. Without cover.json the loading screen
  // stays until boot answers, as before. The loading card shows only when the page takes a moment (WAIT_CARD).
  const WAIT_CARD = 400;
  function data(name) {
    return fetch(name + "?v=" + encodeURIComponent(BUILD))
      .then((response) => (response.ok ? response.json() : null))
      .catch(() => null);
  }

  startAddress();
  localLanguage = firstLanguage();
  document.documentElement.lang = localLanguage === "pt_BR" ? "pt-BR" : "en";
  setTimeout(() => byId("loading").classList.remove("waiting"), WAIT_CARD);
  Promise.all([data("texts.json"), data("cover.json")]).then(([texts, covers]) => {
    bootTexts = texts && typeof texts === "object" ? texts : {};
    boot = bootTexts[localLanguage] || {};
    if (covers && covers[localLanguage] && covers[localLanguage].cover) {
      localViews = covers;
      try {
        show(localViews[localLanguage], null, true);
      } catch (error) {
        showError(trace(error));
      }
    }
    start();
  });
})();
