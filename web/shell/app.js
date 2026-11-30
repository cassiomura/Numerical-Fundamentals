/*
 * Numerical Fundamentals, the web version: the page's core. It starts the laboratory in Python (worker.js runs
 * web/bridge.py in Pyodide), shows the loading screen with the worker's real share, keeps the one queue of requests,
 * hands every answer to the screen it belongs to, draws the chapter bar, and owns what every screen shares: the
 * tooltip, the error dialog, the busy note, the live region, the layers' Esc and the phone or desktop arrangement.
 * It computes nothing of the course: every number and every picture comes from the bridge.
 *
 * One global, window.NF, the interface between this file and the screens (cover.js, lab.js, code.js; web/README.md,
 * "The shell", says it in full):
 *   el(tag, attrs, ...children)   an element (attrs: class, id, text, html, dataset, on, any attribute; never style)
 *   icon(name)                    a span.icon showing icons/<name>.svg in currentColor
 *   tip(element, text, options)   the page's tooltip (options.html: the text is HTML of the bridge's own)
 *   ask(request, options)         a request queued for the worker; options.replace = kind: the latest of a kind wins
 *   size                          null, or a function giving the figure's box {width, height, ratio} (lab.js sets it)
 *   view, texts, geometry         the latest view, its texts and its geometry
 *   screens                       {cover: {show(view), hide()}, chapter: {show(view, picture), hide()}}
 *   phone(), onLayout(fn)         the arrangement (body[data-layout] "phone" | "desktop"), and a call after it changes
 *   reducedMotion(), busy(on), announce(text), layers ([{close()}]: Esc closes the top one)
 *   rove(group)                   the roving tab stop of a group of [role="radio"] (the arrows move and choose)
 *   timings                       how long each answer took, for whoever measures (the last 200)
 * Every request goes to the worker one at a time, in order; the answer is the whole view, drawn by the screens.
 * No framework, no build step; texts only through textContent, but for the fields web/README.md marks HTML.
 */
"use strict";
(() => {
  const BUILD = document.body.dataset.build || "";
  const STORE = "numerical-fundamentals";           // localStorage: the bridge's `persist` (the language)
  const BUSY_AFTER = 400;                           // milliseconds a request may take before the bar says it computes
  const TIP_DELAY = 600;                            // milliseconds the mouse rests before a tooltip shows
  const TIP_AGAIN = 400;                            // a tooltip closed this recently: the next one shows at once
  const TIP_GRACE = 300;                            // milliseconds the tooltip shown waits for the pointer crossing to it
  const TIP_WIDTH = 320;                            // pixels: the widest a tooltip grows
  const LONG_PRESS = 500;                           // milliseconds a finger rests before the tooltip of what it presses
  const SETTLE_MS = 100;                            // the viewport resized: onLayout's calls wait for it to settle
  const PHONE_WIDTH = 720, COARSE_WIDTH = 1000;     // the phone arrangement: narrower, or a coarse pointer and narrower
  const PHONE_TAB = 44;                             // pixels: a phone's chapter tab, wide and tall (style.css)
  const byId = (id) => document.getElementById(id);
  const motionQuery = window.matchMedia ? matchMedia("(prefers-reduced-motion: reduce)") : null;
  const coarseQuery = window.matchMedia ? matchMedia("(pointer: coarse)") : null;

  const NF = window.NF = {
    el, icon, tip: setTip, ask, size: null, view: null, texts: {}, geometry: {}, screens: {},
    phone: () => document.body.dataset.layout === "phone",
    onLayout: (fn) => { if (typeof fn === "function") layoutListeners.push(fn); },
    reducedMotion: () => !!(motionQuery && motionQuery.matches),
    busy, announce, layers: [], rove, timings: [],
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
  let ready = false;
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
      if (NF.view) showError(message.error || "");
      else failed(message.error || "");                            // the boot itself failed: the loading screen says so
    } else {
      let view = null, meta = {};
      try {
        view = JSON.parse(message.text);
        meta = JSON.parse(message.meta || "{}") || {};
      } catch (error) {
        showError(trace(error));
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
  function show(view, picture) {
    NF.view = view;
    NF.texts = view.texts || {};
    NF.geometry = view.geometry || {};
    if (view.persist && typeof view.persist === "object") save(view.persist);
    document.documentElement.lang = view.language === "pt_BR" ? "pt-BR" : "en";
    const heading = view.surface !== "cover" && view.chapter && view.chapter.title;
    if (view.app) document.title = heading ? heading + " · " + view.app : view.app;
    const loading = byId("loading");
    const first = !loading.hidden;
    if (first) {
      cancelAnimationFrame(meter.frame);
      loading.hidden = true;
      byId("app").hidden = false;
      console.info("Numerical Fundamentals: first view", Math.round(performance.now()), "ms after the page began");
    }
    drawBar(view);
    const cover = view.surface === "cover";
    byId("cover").hidden = !cover;
    byId("chapter").hidden = cover;
    call(cover ? "chapter" : "cover", "hide");
    if (cover) call("cover", "show", view);
    else call("chapter", "show", view, picture);
    if (view.error) showError(view.error);
    if (first) linked(view);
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
  // closes that layer instead and pushes the place again, so the chapter stays. A reload keeps the hash: the entry
  // this page pushed stays where it is, its chapter opened again after boot.
  const ENTRY = "numerical-fundamentals";                         // history.state of the entries this page writes
  let known = location.href;                                         // the address last seen or written
  let asked = "";                                                    // the chapter's label the address asked for at the start

  function placeOfHash(hash) {                                       // "#/3" -> "3"; no hash, or another one, -> ""
    const found = /^#\/(\w+)$/.exec(hash || "");
    return found ? found[1] : "";
  }

  function placeOf(view) {                                           // the view's place: "" the cover, else its chapter's label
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

  function startAddress() {
    asked = placeOfHash(location.hash);
    const entry = history.state;
    const ours = !!(entry && typeof entry === "object" && entry.page === ENTRY && !entry.base);
    if (!ours) write("", false, true);                               // a reload of a pushed entry keeps it (the base is under it)
  }

  function linked(view) {                                            // the first view: the chapter the address asked for
    const chapter = chapterOf(asked, view);
    if (chapter) queue({ op: "open", chapter: chapter.number, size: null }, null, placeOfHash(location.hash) === asked);
    else if (location.hash) write("", false);
  }

  function follow(done) {                                            // an answer moved the page: its address
    if (!NF.view || (flight && flight.navigation) || pending.some((item) => item.navigation)) return;
    const place = placeOf(NF.view);
    if (place === placeOfHash(location.hash) && (place || !location.hash)) return;
    write(place, !(done && done.navigation));
  }

  function navigated() {                                             // popstate, and hashchange (a hash typed by hand)
    if (location.href === known) return;                             // the hashchange of a popstate, or an address written here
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
      write(placeOf(NF.view), true);
      return;
    }
    const chapter = chapterOf(placeOfHash(location.hash), NF.view);
    if ((chapter ? String(chapter.label) : "") === placeOf(NF.view)) {
      follow({ navigation: true });                                  // already there: an address that names nothing is the cover's
      return;
    }
    queue(chapter ? { op: "open", chapter: chapter.number, size: null } : { op: "home" }, null, true);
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

  // ---------------------------------------------------------------- the chapter bar
  // As the window's (gui/main_window.build_toolbar, fit_chapter_bar): Home with the application's icon (its word from
  // geometry.bar.home_words_from px), the six chapters, each in the first of its full name, its short name and its
  // number with which the row holds them all (measured), the current one underlined in the accent, the language box at
  // the right end. On a phone one row of 44 px: Home's icon, the chapters by number (the current one by its short
  // name), a compact language box.
  let barSignature = "";
  function drawBar(view, refit) {
    const bar = byId("bar");
    const phone = NF.phone();
    const words = !phone && window.innerWidth >= view.geometry.bar.home_words_from;
    const signature = JSON.stringify([view.bar, view.texts.chapters, view.texts.busy, phone, words]);
    if (signature !== barSignature || !bar.childElementCount) {
      barSignature = signature;
      buildBar(bar, view, phone, words);
      refit = true;
    }
    if (refit) fitBar(bar, phone);
  }

  function buildBar(bar, view, phone, words) {
    const focused = document.activeElement;
    const focusKey = focused && bar.contains(focused) ? (focused.dataset.chapter || focused.dataset.part || "") : null;
    const home = view.bar.home;
    const homeButton = el("button", { class: "home bar-button" + (words ? " words" : "") + (home.current ? " current" : ""), type: "button",
                                      dataset: { part: "home" },
                                      "aria-current": home.current ? "page" : null, "aria-label": words ? null : home.label,
                                      on: { click: () => { if (!NF.view || NF.view.top !== "cover") ask({ op: "home" }); } } },
                          el("img", { class: "home-mark", src: `icons/app.svg?v=${BUILD}`, alt: "", width: 24, height: 24 }),
                          words ? el("span", { class: "home-word", text: home.label }) : null);
    setTip(homeButton, home.tip);
    const nav = el("nav", { class: "chapters", "aria-label": view.texts.chapters || null });
    for (const chapter of view.bar.chapters) {
      const tab = el("button", { class: "tab bar-button" + (chapter.current ? " current" : ""), type: "button",
                                 dataset: { chapter: String(chapter.number), full: chapter.full, short: chapter.short,
                                            label: chapter.label },
                                 "aria-current": chapter.current ? "page" : null,
                                 on: { click: () => { if (!chapter.current) ask({ op: "open", chapter: chapter.number, size: null }); } } },
                     el("span", { class: "tab-text", text: chapter.full }));
      setTip(tab, chapter.tip);
      nav.append(tab);
    }
    const language = view.bar.language;
    const select = el("select", { class: "language-select", "aria-label": language.label, dataset: { part: "language" },
                                  on: { change: (event) => ask({ op: "language", language: event.target.value }) } },
                      language.options.map((option) => el("option", { value: option.code, text: option.name,
                                                                        lang: option.code === "pt_BR" ? "pt-BR" : "en",
                                                                        selected: option.code === language.current })));
    select.value = language.current;
    const chosen = language.options.find((option) => option.code === language.current)
      || { code: language.current, name: language.current };
    const names = phone ? [el("span", { class: "shown", text: shortCode(chosen.code) })]          // the box as wide as its widest
                        : language.options.map((option) => el("span", { class: option.code === chosen.code ? "shown" : null,
                                                                         text: option.name }));
    const box = el("span", { class: "language" }, el("span", { class: "language-names", "aria-hidden": "true" }, names),
                   el("span", { class: "caret", "aria-hidden": "true" }), select);
    setTip(select, language.label);
    const note = el("span", { class: "busy-note", id: "busy", "aria-hidden": "true", text: view.texts.busy || "" });
    if (document.body.classList.contains("busy")) note.classList.add("shown");
    bar.replaceChildren(homeButton, nav, el("span", { class: "bar-spring" }), note, box);
    if (focusKey !== null) {
      const again = bar.querySelector(focusKey ? `[data-chapter="${focusKey}"], [data-part="${focusKey}"]` : "button");
      if (again) again.focus({ preventScroll: true });
    }
  }

  function shortCode(code) {                                        // "pt_BR" -> "PT": a language's code, not a word
    return String(code).split("_")[0].toUpperCase();
  }

  // The names the row holds: the first form of full, short, number with which every chapter fits (one form for all, as
  // the window's), measured on the row as it is laid out; a phone shows numbers and the current one's short name.
  function fitBar(bar, phone) {
    const nav = bar.querySelector(".chapters");
    if (!nav) return;
    const tabs = [...nav.querySelectorAll(".tab")];
    const name = (tab, form) => {                                   // a number alone is named by the chapter's full name
      const text = tab.dataset[form] || tab.dataset.label;
      const span = tab.firstElementChild;
      if (span.textContent !== text) span.textContent = text;
      if (form === "label") tab.setAttribute("aria-label", tab.dataset.full);
      else tab.removeAttribute("aria-label");
    };
    const put = (form) => { for (const tab of tabs) name(tab, form); };
    if (phone) {                                                    // the current one by its short name only where it fits whole
      put("label");
      const current = tabs.find((tab) => tab.classList.contains("current"));
      if (!current) return;
      const room = nav.clientWidth - (tabs.length - 1) * PHONE_TAB;
      name(current, "short");
      current.classList.add("named");
      if (current.getBoundingClientRect().width > room + 0.5) {
        current.classList.remove("named");
        name(current, "label");
      }
      return;
    }
    for (const form of ["full", "short", "label"]) {
      put(form);
      if (nav.scrollWidth <= nav.clientWidth + 0.5) return;
    }
  }

  // The arrows move along Home and the chapters (Tab reaches each too); Home and End go to the row's ends.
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
    if (event.altKey && !event.ctrlKey && !event.metaKey && event.key === "Home" && NF.view) {
      event.preventDefault();
      ask({ op: "home" });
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
  let boot = {};                                                     // texts.json: the words before Python runs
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
  const meter = { value: 0, frame: 0, step: 0 };
  const share = (value) => Math.min(Math.max(Number(value) || 0, 0), 1);

  function draw(value) {                                             // never backwards
    meter.value = Math.max(meter.value, share(value));
    byId("loading-fill").style.setProperty("transform", `scaleX(${meter.value.toFixed(4)})`);
    const percent = Math.round(100 * meter.value) + " %";
    const node = byId("loading-percent");
    if (node.textContent !== percent) node.textContent = percent;
  }

  function progress(message) {
    cancelAnimationFrame(meter.frame);
    const fraction = share(message.fraction);
    draw(fraction);
    const step = Number(message.step) || 0, steps = Number(message.steps) || 0;
    if (step && steps && step !== meter.step) {
      meter.step = step;
      byId("loading-step").textContent = bootText("web.loading_step").replace("{n}", String(step)).replace("{total}", String(steps));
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

  function failed(error) {
    cancelAnimationFrame(meter.frame);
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
    byId("loading-title").textContent = bootText("web.loading");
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
        console.info("Numerical Fundamentals: Python ready", message.timing);
        ready = true;
        pending.unshift({ request: { op: "boot", saved: load(), language: navigator.language || "en", motion: !NF.reducedMotion() },
                          replace: null, navigation: false });
        pump();
      }
    };
    worker.onerror = (event) => {
      const said = (event && event.message) || "worker";
      if (NF.view) showError(said);
      else failed(said);
    };
    worker.postMessage({ type: "start", build: BUILD });
  }

  startAddress();
  const language = firstLanguage();
  document.documentElement.lang = language === "pt_BR" ? "pt-BR" : "en";
  fetch("texts.json?v=" + encodeURIComponent(BUILD))
    .then((response) => response.json())
    .then((data) => { boot = (data && data[language]) || {}; }, () => { boot = {}; })
    .then(start);
})();
