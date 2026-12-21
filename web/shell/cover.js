/*
 * Numerical Fundamentals, the web version: the cover (NF.screens.cover). Shown at once from the build's cover.json, then
 * from the bridge's own view (the same words and pictures: nothing is built again).
 *
 * The desktop: a column at the left (the version, the title, the purpose and the lead; "Your visit": six segments, one
 * per chapter, visited, where the reader left off, or not seen yet, how many were opened, "none is ever locked", and the
 * one filled command, "Continue: n · chapter" or, on a first visit, "Start: 1 · Linear systems"; at its foot the book,
 * "About the project" (the sheet of the author and the book) and the project's code on GitHub), and at the right the
 * six chapters as cards in a grid of three columns (two under 1200 px): the chapter's laboratory in a picture (drawn by
 * the build), its number in a badge coloured by its state, its title, its role, the methods it shows and its state; the
 * chapter left last is outlined. Every chapter is always open: a visit is shown by colour and by "Continue", nothing
 * else. A phone: the visit card, then the six chapters as a list (a smaller picture at the left), then the foot.
 *
 * A card is a button (named by the chapter's heading, described by its role, methods and state): a click, Enter or
 * Space, or its digit (1 to 6) open the chapter; the arrow keys go from card to card along the grid, starting from the
 * chapter left last. The cards arrive one after another the first time the cover is seen on a desktop; nothing moves
 * when the reader asked for reduced motion. The About sheet slides from the right edge; Esc, its close button or a
 * press outside put it away (NF.layers), the focus back on "About the project".
 */
"use strict";
(() => {
  const NF = window.NF;
  const { el } = NF;
  const root = document.getElementById("cover");
  const BUILD = document.body.dataset.build || "";
  const STAGGER_MS = 60;                             // the cards' arrival, one after the other
  let parts = null;                                  // the cover's nodes, built once
  let cards = [];                                    // one per chapter: its nodes and its card of the view
  let shown = false;                                 // on screen now
  let entered = false;                               // seen once: the cards arrive only the first time
  let lastIndex = 0;                                 // the card the arrow keys start from
  let signature = "";                                // the words and pictures on screen (a view with the same ones draws nothing)

  // ---------------------------------------------------------------- building
  function build() {
    const version = el("span", { class: "version-pill" });
    const title = el("h1", { class: "cover-title" });
    const purpose = el("p", { class: "cover-purpose" });
    const lead = el("p", { class: "cover-lead" });
    const visitHeading = el("h2", { class: "overline", id: "visit-heading" });
    const track = el("div", { class: "visit-track", "aria-hidden": "true" });
    const count = el("p", { class: "visit-count" });
    const goText = el("span", { class: "visit-go-text" });
    const go = el("button", { class: "primary visit-go", type: "button", on: { click: () => resume() } }, goText, NF.icon("arrow"));
    const visit = el("section", { class: "visit", "aria-labelledby": "visit-heading" }, visitHeading, track, count, go);
    const reference = el("p", { class: "cover-reference" });
    const aboutLink = el("button", { class: "text-link", type: "button", "aria-haspopup": "dialog", "aria-expanded": "false",
                                     on: { click: () => (aboutOpen() ? dismiss(true) : present()) } });
    const sourceLink = el("a", { class: "text-link", target: "_blank", rel: "noopener noreferrer" });
    const foot = el("footer", { class: "cover-foot" }, reference,
                    el("p", { class: "cover-links" }, aboutLink, el("span", { class: "dot-sep", "aria-hidden": "true" }, "·"), sourceLink));
    const intro = el("div", { class: "cover-intro" }, version, el("div", { class: "cover-heading" }, title, purpose, lead), visit, foot);
    const list = el("ol", { class: "cards" });
    const chapters = el("section", { class: "cover-chapters" }, list);
    const body = el("div", { class: "cover-body" }, intro, chapters);
    const scroll = el("div", { class: "cover-scroll" }, body);
    const about = buildAbout();
    root.replaceChildren(scroll, about.layer);
    parts = { version, title, purpose, lead, visitHeading, track, count, go, goText, reference, aboutLink, sourceLink, list, chapters,
              scroll, about };
  }

  function buildCards(views) {
    cards = views.map((card, index) => {
      const id = "card-" + card.chapter;
      const picture = el("img", { class: "card-picture-image", alt: "", width: 640, height: 320, decoding: "async" });
      const badge = el("span", { class: "card-badge", "aria-hidden": "true" });
      const title = el("span", { class: "card-title" });
      const role = el("span", { class: "card-role", id: id + "-role" });
      const methods = el("span", { class: "card-methods", id: id + "-methods" });
      const state = el("span", { class: "card-state", id: id + "-state" });
      const button = el("button", { class: "chapter-card", type: "button", dataset: { chapter: String(card.chapter) },
                                    "aria-describedby": `${role.id} ${methods.id} ${state.id}`,
                                    on: { click: () => NF.open(cards[index].card.chapter),
                                          focus: () => { lastIndex = index; } } },
                        el("span", { class: "card-picture" }, picture),
                        el("span", { class: "card-head" }, badge, title), role,
                        el("span", { class: "card-foot" }, methods, state));
      const item = el("li", { class: "card-item" }, button);
      return { card, item, button, picture, badge, title, role, methods, state };
    });
    parts.list.replaceChildren(...cards.map((entry) => entry.item));
  }

  // ---------------------------------------------------------------- words, pictures, the visit
  function fill(cover) {
    parts.version.textContent = cover.version;
    parts.title.textContent = cover.title;
    parts.purpose.textContent = cover.purpose;
    parts.lead.textContent = cover.lead;
    parts.visitHeading.textContent = cover.visit.visit;
    parts.chapters.setAttribute("aria-label", cover.chapters_label);
    const [before, after] = String(cover.reference).split("{title}");
    parts.reference.replaceChildren(before || "", el("i", { lang: "pt-BR", text: cover.about.book_title }), after || "");
    parts.aboutLink.textContent = cover.about_label;
    parts.sourceLink.textContent = cover.source.label;
    parts.sourceLink.setAttribute("href", cover.source.url);
    NF.tip(parts.sourceLink, cover.source.tip);
    if (cards.map((entry) => entry.card.chapter).join(",") !== cover.cards.map((card) => card.chapter).join(",")) buildCards(cover.cards);
    cover.cards.forEach((card, index) => {
      const entry = cards[index];
      entry.card = card;
      const address = `${card.picture}?v=${BUILD}`;
      if (entry.picture.getAttribute("src") !== address) entry.picture.setAttribute("src", address);
      entry.badge.textContent = card.label;
      entry.title.textContent = card.title;
      entry.role.textContent = card.role;
      entry.methods.textContent = card.methods;
      entry.button.setAttribute("aria-label", card.name);
    });
    fillAbout(cover.about);
  }

  function stateOf(label, seen) {                                    // "current" (left last), "visited" or "unseen"
    if (label === seen.last) return "current";
    return seen.visited.includes(label) ? "visited" : "unseen";
  }

  function mark(cover) {                                             // the visit: the page's own (NF.visits)
    const seen = NF.visits();
    const labels = cover.cards.map((card) => String(card.label));
    seen.visited = seen.visited.filter((label) => labels.includes(label));
    if (!labels.includes(seen.last)) seen.last = "";
    const segments = cover.cards.map((card) => el("span", { class: "visit-segment", dataset: { state: stateOf(String(card.label), seen) } }));
    parts.track.replaceChildren(...segments);
    const total = String(cover.cards.length);
    const opened = seen.visited.length;
    parts.count.replaceChildren((opened ? cover.visit.visited_count.replace("{n}", String(opened)).replace("{total}", total)
                                        : cover.visit.visited_none) + " · ",
                                el("span", { class: "visit-unlocked", text: cover.visit.unlocked }));
    const next = cover.cards.find((card) => String(card.label) === seen.last) || cover.cards[0];
    const words = (seen.last ? cover.visit.resume : cover.visit.begin).replace("{chapter}", `${next.label} · ${next.title}`);
    parts.goText.textContent = words;
    parts.go.dataset.chapter = String(next.chapter);
    for (const entry of cards) {
      const state = stateOf(String(entry.card.label), seen);
      entry.button.dataset.state = state;
      entry.state.textContent = cover.visit.states[state];
    }
    const at = cards.findIndex((entry) => entry.button.dataset.state === "current");
    return at >= 0 ? at : 0;
  }

  function resume() {
    const chapter = Number(parts.go.dataset.chapter);
    if (chapter) NF.open(chapter);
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
             bookNote, bookCited, version, entry: null, timer: 0 };
  }

  function fillAbout(about) {
    const a = parts.about;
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
    return !!(parts && parts.about.layer.classList.contains("open"));
  }

  function present() {
    const a = parts.about;
    clearTimeout(a.timer);
    a.layer.hidden = false;
    a.layer.getBoundingClientRect();                                 // the closed place first: the sheet slides from it
    a.layer.classList.add("open");
    parts.aboutLink.setAttribute("aria-expanded", "true");
    a.entry = { close: () => dismiss(true) };
    NF.layers.push(a.entry);
    a.close.focus({ preventScroll: true });
  }

  function dismiss(back, atOnce) {                                   // back to the edge it came from; the focus to the link
    const a = parts.about;
    const at = NF.layers.indexOf(a.entry);
    if (at >= 0) NF.layers.splice(at, 1);
    a.entry = null;
    if (!a.layer.classList.contains("open") && a.layer.hidden) return;
    a.layer.classList.remove("open");
    parts.aboutLink.setAttribute("aria-expanded", "false");
    clearTimeout(a.timer);
    const durations = getComputedStyle(a.panel).transitionDuration.split(",");
    const lasts = Math.max(0, ...durations.map((d) => parseFloat(d) * (d.includes("ms") ? 1 : 1000)));
    if (atOnce || NF.reducedMotion() || !lasts) a.layer.hidden = true;
    else a.timer = setTimeout(() => { if (!a.layer.classList.contains("open")) a.layer.hidden = true; }, lasts + 80);   // or transitionend
    if (back) parts.aboutLink.focus({ preventScroll: true });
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
    const digit = cards.find((entry) => String(entry.card.label) === event.key);
    if (digit) {
      event.preventDefault();
      NF.open(digit.card.chapter);
      return;
    }
    if (event.shiftKey) return;
    const across = columns();
    const move = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -across, ArrowDown: across }[event.key];
    if (!move) return;
    const focused = cards.findIndex((entry) => entry.button === document.activeElement);
    if (focused < 0 && target && target.closest && target.closest("#bar")) return;      // the bar's own arrows
    const to = focused < 0 ? lastIndex : focused + move;
    if (to < 0 || to >= cards.length) return;
    event.preventDefault();
    lastIndex = to;
    cards[to].button.focus();
    cards[to].button.scrollIntoView({ block: "nearest" });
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
      fill(cover);
    }
    const current = mark(cover);
    if (arriving) {
      lastIndex = current;
      if (!entered) enter();
    }
  }

  function enter() {                                                 // the first time: the cards one after the other
    entered = true;
    if (NF.reducedMotion() || NF.phone()) return;
    parts.list.classList.add("entering");
    cards.forEach((entry, index) => entry.item.style.setProperty("--delay", STAGGER_MS * index + "ms"));
    const done = () => parts.list.classList.remove("entering");
    cards[cards.length - 1].item.addEventListener("animationend", done, { once: true });
    setTimeout(done, STAGGER_MS * cards.length + 1000);
  }

  function hide() {
    if (!shown) return;
    shown = false;
    if (parts) dismiss(false, true);
    root.hidden = true;
  }

  NF.screens.cover = { show, hide };
})();
