/*
 * Numerical Fundamentals, the web version: the cover (NF.screens.cover). Shown at once from the build's cover.json, then
 * from the bridge's own view (the same words: nothing is built again).
 *
 * The site's name and one sentence; at the right the languages (NF.languages) and About (the sheet of the author, the
 * book and the version); then six panels, one per chapter, and the author's rights. The cover has no bar: the name takes
 * its place. A panel holds its number, its chapter's name and a drawing computed in the page (drawings.js), and opens the
 * chapter: three columns, two under 1200 px, on a phone one column of rows with the drawing at the right.
 *
 * One panel is the next step and has the filled arrow: the first on a first visit, then the chapter left last ("Where
 * you left off"). The other chapters visited have a check. Nothing is ever locked, and a first visit speaks of no progress.
 *
 * Under a mouse a drawing is held: the white point goes with the pointer and the rest is computed again at each move; when
 * the pointer leaves, the drawing is as it was. A finger holds nothing. The first time the cover is seen its cyan lines
 * are revealed once, unless the reader asked for reduced motion.
 *
 * A panel is a button: a click, Enter or Space, or its digit (1 to 6) open the chapter; the arrow keys go from panel to
 * panel along the grid, starting from the next step. The About sheet slides from the right edge; Esc, its close button or
 * a press outside put it away (NF.layers), the focus back on its button. A desktop's chapter opens the same sheet from
 * its bar (NF.about), over the chapter, which stays as it was.
 */
"use strict";
(() => {
  const NF = window.NF;
  const { el } = NF;
  const root = document.getElementById("cover");
  const REVEAL_MS = 1000;                            // the cyan lines' reveal (style.css, nf-reveal)
  let parts = null;                                  // the cover's nodes, built once
  let sheet = null;                                  // the About sheet's nodes, built once: over the page, whatever the screen
  let panels = [];                                   // one per chapter: its nodes and its card of the view
  let held = null;                                   // the panel whose drawing the mouse holds
  let shown = false;                                 // on screen now
  let entered = false;                               // seen once: the lines are revealed only the first time
  let lastIndex = 0;                                 // the panel the arrow keys start from
  let signature = "";                                // the words on screen (a view with the same ones draws nothing)

  // ---------------------------------------------------------------- building
  function build() {
    const first = el("span", { class: "cover-name-first" });
    const rest = el("span", { class: "cover-name-rest" });
    const title = el("h1", { class: "cover-name" }, first, " ", rest);
    const purpose = el("p", { class: "cover-purpose" });
    const languages = el("div", { class: "cover-languages" });
    const aboutLink = el("button", { class: "cover-about", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false",
                                     on: { click: () => present(aboutLink) } }, NF.icon("about"));
    const head = el("header", { class: "cover-head" }, title, el("div", { class: "cover-tools" }, languages, aboutLink), purpose);
    const list = el("ol", { class: "panels" });
    list.addEventListener("pointermove", hold);
    list.addEventListener("pointerleave", release);
    const chapters = el("section", { class: "cover-chapters" }, list);
    const rights = el("p", { class: "cover-rights" });
    const scroll = el("div", { class: "cover-scroll" },
                      el("div", { class: "cover-body" }, head, chapters, el("footer", { class: "cover-foot" }, rights)));
    root.replaceChildren(scroll);
    parts = { first, rest, purpose, languages, aboutLink, list, chapters, rights };
  }

  function buildPanels(views) {
    held = null;
    panels = views.map((card, index) => {
      const number = el("span", { class: "panel-number" });
      const name = el("span", { class: "panel-name" });
      const state = el("span", { class: "panel-state", id: `panel-${card.chapter}-state` });
      const mark = el("span", { class: "panel-mark" });
      const drawing = NF.drawings.sheet();
      NF.drawings.draw(drawing, index, null);
      const button = el("button", { class: "panel", type: "button", dataset: { chapter: String(card.chapter) },
                                    on: { click: () => NF.open(panels[index].card.chapter),
                                          focus: () => { lastIndex = index; } } },
                        el("span", { class: "panel-words" }, el("span", { class: "panel-title" }, number, " ", name), state),
                        el("span", { class: "panel-drawing" }, drawing), mark);
      return { card, item: el("li", { class: "panel-item" }, button), button, number, name, state, mark, drawing };
    });
    parts.list.replaceChildren(...panels.map((panel) => panel.item));
  }

  // ---------------------------------------------------------------- words, the visit
  function fill(view) {
    const cover = view.cover;
    const [first, ...rest] = String(cover.title).split(" ");         // the name in two weights
    parts.first.textContent = first;
    parts.rest.textContent = rest.join(" ");
    parts.purpose.textContent = cover.purpose;
    parts.rights.textContent = cover.rights;
    parts.chapters.setAttribute("aria-label", cover.chapters_label);
    parts.aboutLink.setAttribute("aria-label", view.bar.about.label);
    NF.tip(parts.aboutLink, view.bar.about.tip);
    const chose = parts.languages.contains(document.activeElement);  // the language just chosen keeps the focus
    parts.languages.replaceChildren(NF.languages(view.bar.language));
    if (chose) parts.languages.querySelector('[aria-checked="true"]').focus({ preventScroll: true });
    if (panels.map((panel) => panel.card.chapter).join(",") !== cover.cards.map((card) => card.chapter).join(",")) buildPanels(cover.cards);
    cover.cards.forEach((card, index) => {
      const panel = panels[index];
      panel.card = card;
      panel.number.textContent = card.label;
      panel.name.textContent = card.title;
      panel.button.setAttribute("aria-label", card.name);
    });
  }

  function mark(cover) {                                             // the visit: the page's own (NF.visits); the next step's index
    const seen = NF.visits();
    const labels = panels.map((panel) => String(panel.card.label));
    const next = Math.max(labels.indexOf(seen.last), 0);
    panels.forEach((panel, index) => {
      const state = labels[index] === seen.last ? "current" : seen.visited.includes(labels[index]) ? "visited" : "";
      panel.button.dataset.state = state;
      panel.button.classList.toggle("next", index === next);
      panel.state.textContent = state ? cover.states[state] : "";
      panel.state.classList.toggle("visually-hidden", state !== "current");
      if (state) panel.button.setAttribute("aria-describedby", panel.state.id);
      else panel.button.removeAttribute("aria-describedby");
      panel.mark.replaceChildren(state === "visited" ? NF.icon("check") : NF.icon("arrow"));
    });
    return next;
  }

  // ---------------------------------------------------------------- the hand: a mouse holds the drawing under it
  function hold(event) {
    const button = event.pointerType === "mouse" && event.target.closest(".panel");
    const panel = button && panels.find((one) => one.button === button);
    if (panel !== held) release();
    if (!panel) return;
    const matrix = panel.drawing.getScreenCTM();
    if (!matrix) return;
    held = panel;
    parts.list.classList.remove("entering");
    const at = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    const box = button.getBoundingClientRect();
    NF.drawings.draw(panel.drawing, panels.indexOf(panel), { x: at.x, y: at.y, across: (event.clientX - box.left) / box.width });
  }

  function release() {
    if (!held) return;
    NF.drawings.draw(held.drawing, panels.indexOf(held), null);
    held = null;
  }

  // ---------------------------------------------------------------- the sheet of the author and the literature
  function buildAbout() {
    const title = el("h2", { class: "about-title", id: "about-title" });
    const close = el("button", { class: "about-close", type: "button", on: { click: () => dismiss(true) } }, NF.icon("close"));
    const authorLabel = el("p", { class: "about-kicker" });
    const authorName = el("p", { class: "about-name" });
    const authorNote = el("p", { class: "about-muted about-note" });
    const link = el("a", { class: "about-link", target: "_blank", rel: "noopener noreferrer" });
    const literatureLabel = el("p", { class: "about-kicker" });
    const bookTitle = el("p", { class: "about-book" });
    const bookAuthors = el("p", { class: "about-text" });
    const bookEdition = el("p", { class: "about-muted" });
    const bookNote = el("p", { class: "about-muted about-book-note" });
    const bookCited = el("p", { class: "about-muted about-cited" });
    const version = el("p", { class: "about-faint" });
    const panel = el("aside", { class: "about-panel", role: "dialog", "aria-modal": "true", "aria-labelledby": "about-title",
                                tabindex: "-1" },
                     el("div", { class: "about-head" }, title, close),
                     el("div", { class: "about-author" }, authorLabel, authorName, authorNote, link),
                     el("hr", { class: "about-rule" }),
                     el("div", { class: "about-literature" }, literatureLabel, bookTitle, bookAuthors, bookEdition, bookNote, bookCited),
                     el("div", { class: "about-spring" }), version);
    const scrim = el("div", { class: "about-scrim" });
    scrim.addEventListener("pointerdown", (event) => { event.preventDefault(); dismiss(true); });
    const layer = el("div", { class: "about", hidden: true }, scrim, panel);
    panel.addEventListener("keydown", (event) => {                   // Tab stays in the sheet
      if (event.key !== "Tab") return;
      const stops = [...panel.querySelectorAll("button, a[href]")].filter((node) => node.offsetParent !== null);
      if (!stops.length) return;
      const first = stops[0], last = stops[stops.length - 1];
      const at = document.activeElement;
      if (event.shiftKey && (at === first || at === panel)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && at === last) {
        event.preventDefault();
        first.focus();
      }
    });
    panel.addEventListener("transitionend", (event) => {
      if (event.target === panel && !layer.classList.contains("open")) layer.hidden = true;
    });
    return { layer, panel, title, close, authorLabel, authorName, authorNote, link, literatureLabel, bookTitle, bookAuthors, bookEdition,
             bookNote, bookCited, version, entry: null, timer: 0, from: null };
  }

  function fillAbout(about) {
    const a = sheet;
    a.title.textContent = about.about_title;
    a.close.setAttribute("aria-label", about.about_close);
    NF.tip(a.close, about.about_close);
    a.authorLabel.textContent = about.author_label;
    a.authorName.textContent = about.author_name;
    a.authorNote.textContent = about.author_note;
    a.link.textContent = about.author_link;
    a.link.setAttribute("href", about.author_url);
    a.literatureLabel.textContent = about.literature_label;
    a.bookTitle.textContent = about.book_title;
    a.bookTitle.setAttribute("lang", "pt-BR");                     // the book's title is Portuguese in both languages
    a.bookAuthors.textContent = about.book_authors;
    a.bookEdition.textContent = about.book_edition;
    a.bookNote.textContent = about.book_note;
    a.bookCited.textContent = about.book_cited;
    a.version.textContent = about.version;
  }

  function aboutOpen() {
    return !!(sheet && sheet.layer.classList.contains("open"));
  }

  function present(from) {                                           // from: the button pressed, the cover's or the bar's
    if (aboutOpen()) return;
    if (!sheet) {
      sheet = buildAbout();
      document.body.append(sheet.layer);
    }
    const a = sheet;
    fillAbout(NF.view.bar.about.sheet);
    a.from = from;
    clearTimeout(a.timer);
    a.layer.hidden = false;
    a.layer.getBoundingClientRect();                                 // the closed place first: the sheet slides from it
    a.layer.classList.add("open");
    from.setAttribute("aria-expanded", "true");
    a.entry = { close: () => dismiss(true) };
    NF.layers.push(a.entry);
    a.close.focus({ preventScroll: true });
  }

  function dismiss(back, atOnce) {                                   // back to the edge it came from; the focus to the button
    const a = sheet;
    if (!a) return;
    const at = NF.layers.indexOf(a.entry);
    if (at >= 0) NF.layers.splice(at, 1);
    a.entry = null;
    if (!a.layer.classList.contains("open") && a.layer.hidden) return;
    a.layer.classList.remove("open");
    if (a.from) a.from.setAttribute("aria-expanded", "false");
    clearTimeout(a.timer);
    const durations = getComputedStyle(a.panel).transitionDuration.split(",");
    const lasts = Math.max(0, ...durations.map((d) => parseFloat(d) * (d.includes("ms") ? 1 : 1000)));
    if (atOnce || NF.reducedMotion() || !lasts) a.layer.hidden = true;
    else a.timer = setTimeout(() => { if (!a.layer.classList.contains("open")) a.layer.hidden = true; }, lasts + 80);   // or transitionend
    const button = a.from && a.from.isConnected ? a.from
      : document.querySelector("#bar .bar-about") || document.querySelector("#bar button");    // the bar drawn again meanwhile
    a.from = null;
    if (back && button) button.focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- the keys of the cover
  function columns() {                                               // the grid's columns as laid out (1 on a phone's list)
    const template = getComputedStyle(parts.list).gridTemplateColumns || "";
    return Math.max(template.split(" ").filter(Boolean).length, 1);
  }

  document.addEventListener("keydown", (event) => {
    if (!shown || root.hidden || event.defaultPrevented || NF.layers.length) return;
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const target = event.target;
    if (target && target.closest && target.closest("input, select, textarea, dialog, #apart, [role='radiogroup']")) return;
    const digit = panels.find((panel) => String(panel.card.label) === event.key);
    if (digit) {
      event.preventDefault();
      NF.open(digit.card.chapter);
      return;
    }
    if (event.shiftKey) return;
    const across = columns();
    const move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -across, ArrowDown: across }[event.key];
    if (!move) return;
    const focused = panels.findIndex((panel) => panel.button === document.activeElement);
    const to = focused < 0 ? lastIndex : focused + move;
    if (to < 0 || to >= panels.length) return;
    event.preventDefault();
    lastIndex = to;
    panels[to].button.focus();
    panels[to].button.scrollIntoView({ block: "nearest" });
  });

  // ---------------------------------------------------------------- the screen
  function show(view) {
    const cover = view.cover;
    if (!cover) return;
    if (!parts) build();
    const arriving = !shown;
    shown = true;
    root.hidden = false;
    const said = JSON.stringify([view.language, cover]);
    if (said !== signature) {
      signature = said;
      fill(view);
    }
    const next = mark(cover);
    if (!arriving) return;
    lastIndex = next;
    if (!entered) {
      enter();
      return;
    }
    const at = document.activeElement;                               // back from a chapter: its bar is gone, the focus on its panel
    if (!at || at === document.body || at.closest("[hidden]")) panels[next].button.focus({ preventScroll: true });
  }

  function enter() {                                                 // the first time: the cyan lines revealed once
    entered = true;
    if (NF.reducedMotion()) return;
    parts.list.classList.add("entering");
    setTimeout(() => parts.list.classList.remove("entering"), REVEAL_MS + 200);
  }

  function hide() {
    if (!shown) return;
    shown = false;
    release();
    dismiss(false, true);
    root.hidden = true;
  }

  NF.screens.cover = { show, hide };
  NF.about = { open: present, refresh: () => { if (aboutOpen()) fillAbout(NF.view.bar.about.sheet); } };
})();
